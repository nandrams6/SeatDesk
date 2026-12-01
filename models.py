from sqlalchemy import Integer, String, ForeignKey, CheckConstraint
from sqlalchemy.orm import mapped_column, relationship
from db import Base

class User(Base):
    __tablename__ = 'users'
    id = mapped_column(Integer, primary_key=True)
    email = mapped_column(String(255), unique=True, nullable=False)
    password_hash = mapped_column(String(255), nullable=False)
    full_name = mapped_column(String(100), nullable=False)
    role = mapped_column(String(20), nullable=False, default='passenger', server_default='passenger')
    __table_args__ = (CheckConstraint("role IN ('passenger','operator','conductor')"),)

class Route(Base):
    __tablename__ = 'routes'
    id = mapped_column(Integer, primary_key=True)
    origin = mapped_column(String(50), nullable=False)
    destination = mapped_column(String(50), nullable=False)
    distance_km = mapped_column(Integer, nullable=False)

class Trip(Base):
    __tablename__ = 'trips'
    id = mapped_column(Integer, primary_key=True)
    route_id = mapped_column(ForeignKey('routes.id'), nullable=False)
    operator = mapped_column(String(50), nullable=False)
    departure_at = mapped_column(String(19), nullable=False)
    bus_type = mapped_column(String(20), nullable=False)
    fare_inr = mapped_column(Integer, nullable=False)
    total_seats = mapped_column(Integer, nullable=False)
    route = relationship(Route)

class Booking(Base):
    __tablename__ = 'bookings'
    id = mapped_column(Integer, primary_key=True)
    trip_id = mapped_column(ForeignKey('trips.id'), nullable=False)
    passenger_id = mapped_column(ForeignKey('users.id'), nullable=False)
    seats = mapped_column(Integer, nullable=False)
    amount_inr = mapped_column(Integer, nullable=False)
    status = mapped_column(String(20), nullable=False, default='held', server_default='held')
    created_at = mapped_column(String(19), nullable=False)
    trip = relationship(Trip)
    __table_args__ = (CheckConstraint("status IN ('held','confirmed','boarded','completed','cancelled')"),)

class Ledger(Base):
    __tablename__ = 'ledger'
    id = mapped_column(Integer, primary_key=True)
    booking_id = mapped_column(ForeignKey('bookings.id'), nullable=False)
    entry_type = mapped_column(String(10), nullable=False)
    amount_inr = mapped_column(Integer, nullable=False)
    __table_args__ = (CheckConstraint("entry_type IN ('charge','refund')"),)
