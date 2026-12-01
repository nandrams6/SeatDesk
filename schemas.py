from typing import Literal, Generic, TypeVar
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Login(BaseModel):
    email: str
    password: str

class Register(Login):
    full_name: str
    @field_validator('password')
    @classmethod
    def check_password(cls, value):
        if len(value)<8 or len(value.encode())>72:
            raise ValueError('Password must have at least 8 characters and at most 72 bytes')
        return value

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str

class TripOut(BaseModel):
    id: int
    origin: str
    destination: str
    operator: str
    departure_at: str
    bus_type: str
    fare_inr: int
    seats_left: int

class BookingIn(BaseModel):
    trip_id: int
    seats: int = Field(ge=1, le=6)

class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    trip_id: int
    passenger_id: int
    seats: int
    amount_inr: int
    status: str
    created_at: str

class StatusIn(BaseModel):
    status: Literal['boarded','completed']

T = TypeVar('T')
class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    limit: int

class TripQuery(BaseModel):
    origin: str | None = None
    destination: str | None = None
    max_fare_inr: int | None = None
    bus_type: str | None = None

class SearchIn(BaseModel):
    query: str

class SearchOut(BaseModel):
    parsed: TripQuery
    total: int
    trips: list[TripOut]

class TimetableOut(BaseModel):
    trip_id: int
    operator: str
    departure_at: str

class CancelOut(BaseModel):
    id: int
    status: str
    refund_inr: int
