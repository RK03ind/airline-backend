from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, date
from jose import JWTError, jwt
from passlib.context import CryptContext
from typing import List
from typing import Optional
from sqlalchemy import func

import models
import schemas
from database import engine, get_db

# Auto-create tables (if they don't exist)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Airline MVP API")

# Allow React to communicate with this API
app.add_middleware(
    CORSMiddleware,
    # In production, change to your React app's URL
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- AUTHENTICATION CONFIGURATION ---
SECRET_KEY = "super_secret_hackathon_key_do_not_use_in_prod"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 240

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# Dependency to get the current logged-in user


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(models.Customer).filter(
        models.Customer.username == username).first()
    if user is None:
        raise credentials_exception
    return user

# --- API ROUTES ---


@app.post("/api/token", response_model=schemas.Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.Customer).filter(
        models.Customer.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/api/flights", response_model=List[schemas.FlightOut])
def get_available_flights(db: Session = Depends(get_db)):
    # Only return flights that are in the future and have available seats
    flights = db.query(models.Flight).filter(
        models.Flight.available_seats > 0).all()
    return flights


@app.post("/api/bookings", response_model=schemas.BookingOut)
def create_booking(booking: schemas.BookingCreate, current_user: models.Customer = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. Find the flight
    flight = db.query(models.Flight).filter(
        models.Flight.flight_id == booking.flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")

    # 2. Check seat availability against the number of passengers
    num_passengers = len(booking.passengers)
    if flight.available_seats < num_passengers:
        raise HTTPException(
            status_code=400, detail=f"Only {flight.available_seats} seats remaining on this flight")

    # 3. Calculate total amount
    total_cost = flight.ticket_price * num_passengers

    # 4. Create the Reservation
    new_reservation = models.Reservation(
        customer_id=current_user.customer_id,
        flight_id=flight.flight_id,
        date=date.today(),
        status="Confirmed",
        payment_status="Pending",
        total_amount=total_cost
    )
    db.add(new_reservation)
    db.flush()  # Flushes to DB to get the reservation_id without committing yet

    # 5. Add Passengers and link to the reservation
    for p in booking.passengers:
        new_passenger = models.Passenger(
            reservation_id=new_reservation.reservation_id,
            full_name=p.full_name,
            age=p.age,
            gender=p.gender
        )
        db.add(new_passenger)

    # 6. Decrement available seats safely
    flight.available_seats -= num_passengers

    # 7. Commit the entire transaction
    db.commit()
    db.refresh(new_reservation)

    return new_reservation


@app.get("/api/my-bookings", response_model=List[schemas.BookingOut])
def get_my_bookings(current_user: models.Customer = Depends(get_current_user), db: Session = Depends(get_db)):
    # Fetch all reservations for the logged-in user
    return db.query(models.Reservation).filter(models.Reservation.customer_id == current_user.customer_id).all()


# --- NEW ROUTES ---

@app.post("/api/register", response_model=schemas.CustomerOut, status_code=status.HTTP_201_CREATED)
def register_user(user: schemas.CustomerCreate, db: Session = Depends(get_db)):
    # Check if username or email already exists
    db_user = db.query(models.Customer).filter(
        (models.Customer.username == user.username) | (
            models.Customer.email == user.email)
    ).first()

    if db_user:
        raise HTTPException(
            status_code=400, detail="Username or email already registered")

    hashed_password = get_password_hash(user.password)

    new_user = models.Customer(
        username=user.username,
        password=hashed_password,
        name=user.name,
        email=user.email,
        phone=user.phone,
        dob=user.dob,
        address=user.address
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.get("/api/users/me", response_model=schemas.CustomerOut)
def read_users_me(current_user: models.Customer = Depends(get_current_user)):
    # Returns the currently authenticated user's profile
    return current_user


@app.patch("/api/bookings/{reservation_id}/pay", response_model=schemas.BookingOut)
def update_payment_status(reservation_id: int, payment_data: schemas.PaymentUpdate, current_user: models.Customer = Depends(get_current_user), db: Session = Depends(get_db)):
    # Find the specific reservation for the logged-in user
    reservation = db.query(models.Reservation).filter(
        models.Reservation.reservation_id == reservation_id,
        models.Reservation.customer_id == current_user.customer_id
    ).first()

    if not reservation:
        raise HTTPException(status_code=404, detail="Reservation not found")

    if reservation.status == "Cancelled":
        raise HTTPException(
            status_code=400, detail="Cannot pay for a cancelled reservation")

    reservation.payment_status = "Paid"
    reservation.payment_id = payment_data.payment_id
    db.commit()
    db.refresh(reservation)

    return reservation


@app.patch("/api/bookings/{reservation_id}/cancel", response_model=schemas.BookingOut)
def cancel_booking(reservation_id: int, current_user: models.Customer = Depends(get_current_user), db: Session = Depends(get_db)):
    # Find the specific reservation for the logged-in user
    reservation = db.query(models.Reservation).filter(
        models.Reservation.reservation_id == reservation_id,
        models.Reservation.customer_id == current_user.customer_id
    ).first()

    if not reservation:
        raise HTTPException(status_code=404, detail="Reservation not found")

    if reservation.status == "Cancelled":
        raise HTTPException(
            status_code=400, detail="Reservation is already cancelled")

    # --- NEW PAYMENT STATUS LOGIC ---
    if reservation.payment_status == "Paid":
        reservation.payment_status = "Refunded"
    elif reservation.payment_status == "Pending":
        reservation.payment_status = "Failed"
    # --------------------------------

    # Update overall reservation status
    reservation.status = "Cancelled"

    # Calculate how many seats to add back
    num_passengers = db.query(models.Passenger).filter(
        models.Passenger.reservation_id == reservation_id).count()

    # Find the flight and restore the seats safely
    flight = db.query(models.Flight).filter(
        models.Flight.flight_id == reservation.flight_id).first()
    if flight:
        flight.available_seats += num_passengers

    db.commit()
    db.refresh(reservation)

    return reservation


@app.get("/api/flights/search", response_model=List[schemas.FlightOut])
def search_flights(
    source: Optional[str] = None,
    destination: Optional[str] = None,
    flight_date: Optional[date] = None,
    max_price: Optional[float] = None,
    db: Session = Depends(get_db)
):
    # Start with all available flights
    query = db.query(models.Flight).filter(models.Flight.available_seats > 0)

    # Apply filters dynamically if provided
    if source:
        query = query.filter(models.Flight.source.ilike(f"%{source}%"))
    if destination:
        query = query.filter(
            models.Flight.destination.ilike(f"%{destination}%"))
    if flight_date:
        # Cast the datetime column to a date for exact day matching
        # Note: Replace 'departure_time' if your models.Flight uses a different column name
        query = query.filter(models.Flight.date == flight_date)

    if max_price:
        query = query.filter(models.Flight.ticket_price <= max_price)

    return query.all()
