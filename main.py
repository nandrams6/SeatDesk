import logging
from time import perf_counter
from datetime import datetime, timedelta
from threading import Lock
from fastapi import FastAPI, Depends, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func
from db import get_db
from models import User, Route, Trip, Booking, Ledger
from schemas import (Login, Register, UserOut, TripOut, BookingIn, BookingOut, StatusIn, Page, SearchIn, SearchOut, TimetableOut, CancelOut)
from security import current_user, roles, hash_password, check_password, token_for
from seed_data import DESK_NOW, FMT
from algo import merge_sorted, cosine_similarity
from llm_client import extract_trip_query
from mock_llm import mock_embed
from advisories import ADVISORIES

app = FastAPI(title='SeatDesk')
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5500'], allow_methods=['*'], allow_headers=['*'])
write_lock = Lock()

@app.middleware('http')
async def timing(request, call_next):
    start = perf_counter()
    response = await call_next(request)
    elapsed = perf_counter()-start
    response.headers['X-Process-Time'] = str(elapsed)
    logging.getLogger('uvicorn.error').info('%s %s %.4fs', request.method, request.url.path, elapsed)
    return response

@app.get('/health')
def health():
    return {'status':'ok'}

@app.post('/auth/register', status_code=201)
def register(body:Register, db=Depends(get_db)):
    with write_lock:
        if db.scalar(select(User).where(User.email==body.email)):
            raise HTTPException(400,'Email already registered')
        user = User(email=body.email, full_name=body.full_name, password_hash=hash_password(body.password), role='passenger')
        db.add(user); db.commit()
        return token_for(user)

@app.post('/auth/login')
def login(body:Login, db=Depends(get_db)):
    user = db.scalar(select(User).where(User.email==body.email))
    if not user or not check_password(body.password,user.password_hash):
        raise HTTPException(401,'Wrong email or password')
    return token_for(user)

@app.get('/auth/me', response_model=UserOut)
def me(user=Depends(current_user)):
    return user

def get_row(db, model, row_id):
    row = db.get(model,row_id)
    if row is None:
        raise HTTPException(404,'Not found')
    return row

def seats_left(db, trip):
    used = db.scalar(select(func.coalesce(func.sum(Booking.seats),0)).where(Booking.trip_id==trip.id, Booking.status!='cancelled'))
    return trip.total_seats-used

def trip_item(db, trip):
    return dict(id=trip.id, origin=trip.route.origin, destination=trip.route.destination, operator=trip.operator, departure_at=trip.departure_at, bus_type=trip.bus_type, fare_inr=trip.fare_inr, seats_left=seats_left(db,trip))

def find_trips(db, origin=None, destination=None, bus_type=None, max_fare=None):
    stmt = select(Trip).join(Route).where(Trip.departure_at>=DESK_NOW)
    for value, column in [(origin,Route.origin),(destination,Route.destination),(bus_type,Trip.bus_type)]:
        if value is not None:
            stmt = stmt.where(func.lower(column)==value.lower())
    if max_fare is not None:
        stmt = stmt.where(Trip.fare_inr<=max_fare)
    return list(db.scalars(stmt.order_by(Trip.id)))

@app.get('/trips', response_model=Page[TripOut])
def trips(origin:str|None=None,destination:str|None=None,bus_type:str|None=None,max_fare:int|None=Query(None,gt=0),page:int=Query(1,ge=1),limit:int=Query(10,ge=1,le=50),db=Depends(get_db)):
    rows = find_trips(db,origin,destination,bus_type,max_fare)
    return dict(items=[trip_item(db,t) for t in rows[(page-1)*limit:page*limit]],total=len(rows),page=page,limit=limit)

@app.get('/trips/{trip_id}', response_model=TripOut)
def one_trip(trip_id:int,db=Depends(get_db)):
    return trip_item(db,get_row(db,Trip,trip_id))

def notify(booking_id):
    with open('notifications.log','a') as file:
        file.write(f'booking {booking_id}: seat held\n')

@app.post('/bookings',status_code=201,response_model=BookingOut)
def book(body:BookingIn,tasks:BackgroundTasks,user=Depends(roles('passenger')),db=Depends(get_db)):
    with write_lock:
        trip = get_row(db,Trip,body.trip_id)
        if trip.departure_at<DESK_NOW:
            raise HTTPException(400,'Trip already departed')
        left = seats_left(db,trip)
        if body.seats>left:
            raise HTTPException(400,f'Only {left} seats are left')
        booking = Booking(trip_id=trip.id,passenger_id=user.id,seats=body.seats,amount_inr=body.seats*trip.fare_inr,status='held',created_at=DESK_NOW)
        db.add(booking); db.commit()
        tasks.add_task(notify,booking.id)
        return booking

@app.get('/bookings',response_model=Page[BookingOut])
def bookings(status:str|None=None,page:int=Query(1,ge=1),limit:int=Query(10,ge=1,le=50),user=Depends(roles('passenger','operator')),db=Depends(get_db)):
    stmt = select(Booking)
    if user.role=='passenger':
        stmt=stmt.where(Booking.passenger_id==user.id)
    if status is not None:
        stmt=stmt.where(Booking.status==status)
    rows=list(db.scalars(stmt.order_by(Booking.id)))
    return dict(items=rows[(page-1)*limit:page*limit],total=len(rows),page=page,limit=limit)

def owned(db,booking_id,user):
    booking=get_row(db,Booking,booking_id)
    if booking.passenger_id!=user.id:
        raise HTTPException(403,'Not your booking')
    return booking

@app.post('/bookings/{booking_id}/pay',response_model=BookingOut)
def pay(booking_id:int,user=Depends(roles('passenger')),db=Depends(get_db)):
    with write_lock:
        booking=owned(db,booking_id,user)
        if booking.status!='held':
            raise HTTPException(400,'Booking is not held')
        booking.status='confirmed'
        db.add(Ledger(booking_id=booking.id,entry_type='charge',amount_inr=booking.amount_inr)); db.commit()
        return booking

@app.patch('/bookings/{booking_id}/status',response_model=BookingOut)
def change_status(booking_id:int,body:StatusIn,user=Depends(roles('operator','conductor')),db=Depends(get_db)):
    with write_lock:
        booking=get_row(db,Booking,booking_id)
        if (booking.status,body.status) not in [('confirmed','boarded'),('boarded','completed')]:
            raise HTTPException(400,'Invalid status change')
        booking.status=body.status; db.commit()
        return booking

def hours_until(departure_at,now):
    return (datetime.strptime(departure_at,FMT)-datetime.strptime(now,FMT)).total_seconds()/3600

@app.post('/bookings/{booking_id}/cancel',response_model=CancelOut)
def cancel(booking_id:int,user=Depends(roles('passenger')),db=Depends(get_db)):
    with write_lock:
        booking=owned(db,booking_id,user)
        if booking.status not in ('held','confirmed'):
            raise HTTPException(400,'Booking cannot be cancelled')
        refund=0
        if booking.status=='confirmed':
            hours=hours_until(booking.trip.departure_at,DESK_NOW)
            pct=90 if hours>=24 else 50 if hours>=12 else 0
            refund=booking.amount_inr*pct//100
            if refund:
                db.add(Ledger(booking_id=booking.id,entry_type='refund',amount_inr=refund))
        booking.status='cancelled'; db.commit()
        return dict(id=booking.id,status=booking.status,refund_inr=refund)

@app.get('/operator/summary')
def summary(user=Depends(roles('operator')),db=Depends(get_db)):
    revenue=sum(row.amount_inr if row.entry_type=='charge' else -row.amount_inr for row in db.scalars(select(Ledger)))
    counts=dict(db.execute(select(Booking.status,func.count(Booking.id)).group_by(Booking.status)).all())
    totals= db.execute(select(Route.id,Route.origin,Route.destination,func.sum(Booking.seats).label('seats')).join(Trip,Trip.route_id==Route.id).join(Booking,Booking.trip_id==Trip.id).where(Booking.status!='cancelled').group_by(Route.id,Route.origin,Route.destination).order_by(func.sum(Booking.seats).desc(),Route.id)).first()
    return dict(revenue_inr=revenue,bookings_by_status=counts,busiest_route=f'{totals.origin} to {totals.destination}' if totals else None,busiest_route_seats=totals.seats if totals else 0)

@app.post('/operator/release-stale-holds')
def release(user=Depends(roles('operator')),db=Depends(get_db)):
    with write_lock:
        cutoff=(datetime.strptime(DESK_NOW,FMT)-timedelta(minutes=15)).strftime(FMT)
        rows=list(db.scalars(select(Booking).where(Booking.status=='held',Booking.created_at<cutoff).order_by(Booking.id)))
        for row in rows:
            row.status='cancelled'
        db.commit()
        return dict(released=len(rows),booking_ids=[row.id for row in rows])

@app.get('/routes/{route_id}/timetable',response_model=list[TimetableOut])
def timetable(route_id:int,operator_a:str,operator_b:str,db=Depends(get_db)):
    get_row(db,Route,route_id)
    def schedule(operator):
        rows=db.scalars(select(Trip).where(Trip.route_id==route_id,Trip.operator==operator,Trip.departure_at>=DESK_NOW).order_by(Trip.departure_at))
        return [dict(trip_id=t.id,operator=t.operator,departure_at=t.departure_at) for t in rows]
    return merge_sorted(schedule(operator_a),schedule(operator_b),key=lambda t:t['departure_at'])

@app.post('/ai/search',response_model=SearchOut)
def ai_search(body:SearchIn,db=Depends(get_db)):
    try:
        parsed=extract_trip_query(body.query)
    except ValueError:
        raise HTTPException(502,'Invalid model reply')
    rows=find_trips(db,parsed.origin,parsed.destination,parsed.bus_type,parsed.max_fare_inr)
    return dict(parsed=parsed,total=len(rows),trips=[trip_item(db,t) for t in rows[:5]])

@app.get('/advisories/search')
def advisory_search(q:str=Query(min_length=3),top_k:int=Query(3,ge=1,le=8)):
    vector=mock_embed(q)
    rows=[dict(id=a['id'],title=a['title'],score=cosine_similarity(vector,mock_embed(a['title']+' '+a['text']))) for a in ADVISORIES]
    rows.sort(key=lambda a:(-a['score'],a['id']))
    return [dict(a,score=round(a['score'],4)) for a in rows[:top_k]]
