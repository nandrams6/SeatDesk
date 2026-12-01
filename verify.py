"""Run on a fresh demo database. This resets all bookings."""
import json
import sqlite3
from pathlib import Path
from fastapi.testclient import TestClient
from load_seed import load
from main import app
from seed_data import build, DEMO_PASSWORD
from algo import *

load()
with sqlite3.connect('seatdesk.db') as db:
    for i, sql in enumerate(Path('sql/reports.sql').read_text().split(';')[:-1],1):
        print('R'+str(i), db.execute(sql).fetchall())
client=TestClient(app)
def call(label,method,path,code,user=None,body=None):
    headers={}
    if user:
        email=user if '@' in user else user+'@mail.test'
        token=client.post('/auth/login',json={'email':email,'password':DEMO_PASSWORD}).json()['access_token']
        headers={'Authorization':'Bearer '+token}
    r=client.request(method,path,headers=headers,json=body)
    assert r.status_code==code,(label,r.status_code,r.text)
    data=r.json()
    assert 'password_hash' not in r.text
    if isinstance(data,dict) and 'access_token' in data:
        data=dict(data,access_token='[omitted]')
    print(label,method,path,user or '',code,json.dumps(data))
    return r.json()

a='aarav'; o='ops.manager@seatdesk.test'; c='conductor.one@seatdesk.test'
call('W01','GET','/health',200)
call('W02','POST','/auth/login',401,body={'email':'aarav@mail.test','password':'wrong'})
call('W03','GET','/auth/me',200,a)
call('W04','GET','/auth/me',401)
reg={'email':'new.user@mail.test','password':'Passw0rd!','full_name':'New User'}
call('W05','POST','/auth/register',201,body=reg)
call('W06','POST','/auth/register',400,body=reg)
call('W07','POST','/auth/register',422,body=dict(reg,password='short'))
for label,path,total,ids in [('W08','/trips',40,[2,3,4,5,7,8,9,10,12,13]),('W09','/trips?origin=Pune&destination=Goa',4,[42,43,44,45]),('W10','/trips?max_fare=600',12,[5,8,9,10,22,23,24,25,27,28]),('W11','/trips?origin=pune&destination=goa&max_fare=800',2,[42,43]),('W12','/trips?page=2&limit=15',40,[20,22,23,24,25,27,28,29,30,32,33,34,35,37,38])]:
    d=call(label,'GET',path,200); assert d['total']==total and [t['id'] for t in d['items']]==ids
for path in ['/trips?max_fare=0','/trips?limit=51']: call('W13','GET',path,422)
call('W14','GET','/trips/22',200); call('W14','GET','/trips/999',404)
call('W15','GET','/operator/summary',403,a)
assert call('W16','GET','/operator/summary',200,o)['revenue_inr']==182705
assert call('W17','POST','/operator/release-stale-holds',200,o)['released']==12
assert call('W17','POST','/operator/release-stale-holds',200,o)['released']==0
call('W18','GET','/operator/summary',200,o)
assert call('W19','POST','/bookings',201,a,{'trip_id':22,'seats':3})['id']==111
assert 'booking 111:' in Path('notifications.log').read_text()
assert call('W19','GET','/trips/22',200)['seats_left']==32
for trip,seats,user,code in [(22,0,a,422),(22,7,a,422),(999,1,a,404),(1,1,a,400),(22,1,o,403),(22,1,None,401)]: call('W20','POST','/bookings',code,user,{'trip_id':trip,'seats':seats})
for i in range(112,116): assert call('W21','POST','/bookings',201,a,{'trip_id':15,'seats':6})['id']==i
assert call('W21','GET','/trips/15',200)['seats_left']==0
call('W21','POST','/bookings',400,a,{'trip_id':15,'seats':1})
for user,code in [('diya',403),(a,200),(a,400)]: call('W22','POST','/bookings/111/pay',code,user)
assert call('W23','GET','/operator/summary',200,o)['revenue_inr']==183545
for user,status,code in [(a,'boarded',403),(c,'completed',400),(c,'held',422),(c,'boarded',200),(c,'boarded',400),(c,'completed',200)]: call('W24','PATCH','/bookings/111/status',code,user,{'status':status})
call('W24','POST','/bookings/111/cancel',400,a)
for bid,user,code,refund in [(3,'dev',200,740),(18,'ishaan',200,2034),(1,'rohan',200,0),(1,'rohan',400,None),(6,'kabir',200,0),(2,'rohan',403,None)]:
    d=call('W25','POST',f'/bookings/{bid}/cancel',code,user)
    if refund is not None: assert d['refund_inr']==refund
call('W26','GET','/bookings?status=held',200,o)
for user,code in [(a,200),(c,403),(o,200)]: call('W27','GET','/bookings',code,user)
assert call('W28','GET','/operator/summary',200,o)['revenue_inr']==180771
with sqlite3.connect('seatdesk.db') as db: print('Final ledger',db.execute('SELECT entry_type,count(*) FROM ledger GROUP BY entry_type').fetchall())
for origin in ['http://localhost:5500','http://evil.test']:
    r=client.options('/bookings',headers={'Origin':origin,'Access-Control-Request-Method':'POST'}); print('CORS',origin,r.status_code,r.headers.get('access-control-allow-origin'))
token=client.post('/auth/login',json={'email':'aarav@mail.test','password':DEMO_PASSWORD}).json()['access_token']; parts=token.split('.'); parts[2]=('A' if parts[2][0]!='A' else 'B')+parts[2][1:]; r=client.get('/auth/me',headers={'Authorization':'Bearer '+'.'.join(parts)}); assert r.status_code==401; print('Altered token',r.status_code)
load()
data=build(); fares=[t['fare_inr'] for t in data['trips']]
print('C1',merge_sorted([360,540,1320],[375,540,900]),second_highest_fare(fares),duplicate_bookings(data['bookings']))
for budget in [1000,1500]: print('C1 budget',budget,pairs_for_budget_nested(fares,budget),pairs_for_budget_hashed(fares,budget))
for a,b in [('Coastline Express','Highway Kings'),('Highway Kings','Coastline Express'),('Highway Kings','Nobody')]: call('C2','GET',f'/routes/1/timetable?operator_a={a}&operator_b={b}',200)
call('C2','GET','/routes/999/timetable?operator_a=A&operator_b=B',404)
for q,code in [('Pune to Goa under 800',200),('I need an AC sleeper from Mumbai to Goa below INR 1,200',200),('non ac bus Hyderabad to Pune',200),('anything leaving Chennai',200),('cheap bus to Bengaluru within 600 rupees',200),('hello there',502),('Delhi to Jaipur under 500',502)]: call('C3','POST','/ai/search',code,body={'query':q})
for a,b in [([1,0],[1,0]),([1,0],[0,1]),([0,0],[1,1]),([1,2,3],[2,4,6]),([1,1,0],[1,0,1])]: print('C4 cosine',a,b,cosine_similarity(a,b))
for q in ['refund for cancelling a ticket','luggage kg allowance','pay seat hold within minutes','child ticket']: call('C4','GET','/advisories/search?q='+q,200)
call('C4','GET','/advisories/search?q=ab',422)
