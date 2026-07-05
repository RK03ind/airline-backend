from pydantic import BaseModel
from typing import List, Optional
from datetime import date, time

# --- AUTHENTICATION SCHEMAS ---


class Token(BaseModel):
    access_token: str
    token_type: str

# --- PASSENGER SCHEMAS ---


class PassengerBase(BaseModel):
    full_name: str
    age: int
    gender: str


class PassengerOut(PassengerBase):
    passenger_id: int
    model_config = {"from_attributes": True}

# --- FLIGHT SCHEMAS ---


class AirlineOut(BaseModel):
    name: str

    class Config:
        from_attributes = True


class FlightOut(BaseModel):
    flight_id: int
    source: str
    destination: str
    date: date
    time: time
    available_seats: int
    ticket_price: float
    status: str
    model_config = {"from_attributes": True}
    airline: Optional[AirlineOut] = None


# --- BOOKING/RESERVATION SCHEMAS ---


class BookingCreate(BaseModel):
    flight_id: int
    passengers: List[PassengerBase]


class BookingOut(BaseModel):
    reservation_id: int
    flight_id: int
    date: date
    status: str
    payment_status: str
    total_amount: float
    passengers: List[PassengerOut]
    model_config = {"from_attributes": True}


# --- CUSTOMER SCHEMAS ---
class CustomerCreate(BaseModel):
    username: str
    password: str
    name: str
    email: str
    phone: Optional[str] = None
    dob: Optional[date] = None
    address: Optional[str] = None


class CustomerOut(BaseModel):
    customer_id: int
    username: str
    name: str
    email: str
    phone: Optional[str]
    dob: Optional[date]
    address: Optional[str]
    model_config = {"from_attributes": True}


class PaymentUpdate(BaseModel):
    payment_id: str
