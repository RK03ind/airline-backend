from sqlalchemy import Column, Integer, String, Date, Time, ForeignKey, Float
from sqlalchemy.orm import relationship
from database import Base


class Airline(Base):
    __tablename__ = "airlines"

    airline_id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    contact = Column(String)
    address = Column(String)
    based_in = Column(String)

    # 1-to-N Relationship
    flights = relationship("Flight", back_populates="airline")


class Flight(Base):
    __tablename__ = "flights"

    flight_id = Column(Integer, primary_key=True, index=True)
    airline_id = Column(Integer, ForeignKey("airlines.airline_id"))
    source = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    date = Column(Date, nullable=False)
    time = Column(Time, nullable=False)
    available_seats = Column(Integer, default=60)

    # --- NEW ADDITIONS ---
    # Base price per seat (e.g., 4500.00 INR)
    ticket_price = Column(Float, nullable=False)
    # e.g., Scheduled, Delayed, Cancelled
    status = Column(String, default="Scheduled")

    airline = relationship("Airline", back_populates="flights")
    reservations = relationship("Reservation", back_populates="flight")


class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String)
    dob = Column(Date)
    address = Column(String)

    # 1-to-N Relationship
    reservations = relationship("Reservation", back_populates="customer")


class Reservation(Base):
    __tablename__ = "reservations"

    reservation_id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.customer_id"))
    flight_id = Column(Integer, ForeignKey("flights.flight_id"))
    date = Column(Date, nullable=False)
    status = Column(String, default="Confirmed")
    payment_status = Column(String, default="Pending")
    payment_id = Column(String, nullable=True)

    # --- NEW ADDITION ---
    # Total cost (ticket_price * number of passengers)
    total_amount = Column(Float, nullable=False)

    customer = relationship("Customer", back_populates="reservations")
    flight = relationship("Flight", back_populates="reservations")

    # 1-to-N Relationship linking to the new Passenger table
    passengers = relationship(
        "Passenger", back_populates="reservation", cascade="all, delete-orphan")

# --- NEW TABLE FOR MULTIPLE PASSENGERS ---


class Passenger(Base):
    __tablename__ = "passengers"

    passenger_id = Column(Integer, primary_key=True, index=True)
    reservation_id = Column(Integer, ForeignKey("reservations.reservation_id"))
    full_name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String, nullable=False)

    reservation = relationship("Reservation", back_populates="passengers")
