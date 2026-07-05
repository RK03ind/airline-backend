from datetime import date, time
from passlib.context import CryptContext
from database import SessionLocal
import models

# Set up password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_password_hash(password):
    return pwd_context.hash(password)


def seed_database():
    db = SessionLocal()

    # Guard check: don't double-seed if data already exists
    if db.query(models.Airline).first() is not None:
        print("Database already seeded! Skipping script.")
        db.close()
        return

    print("🚀 Starting database seeding with Indian aviation data...")

    # ---------------------------------------------------------
    # 1. SEED AIRLINES
    # ---------------------------------------------------------
    airlines = [
        models.Airline(name="IndiGo", email="corporate@goindigo.in",
                       contact="+91 124 6173838", address="Gurugram, Haryana", based_in="DEL"),
        models.Airline(name="Air India", email="support@airindia.in",
                       contact="1860 233 1407", address="New Delhi", based_in="DEL"),
        models.Airline(name="Akasa Air", email="info@akasaair.com",
                       contact="+91 22 66451234", address="Mumbai, Maharashtra", based_in="BOM"),
        models.Airline(name="SpiceJet", email="custrelations@spicejet.com",
                       contact="+91 124 3938211", address="Gurugram, Haryana", based_in="DEL")
    ]
    db.add_all(airlines)
    db.commit()

    # ---------------------------------------------------------
    # 2. SEED CUSTOMERS
    # ---------------------------------------------------------
    hashed_pw = get_password_hash("password123")

    customers = [
        models.Customer(username="sourav_m", password=hashed_pw, name="Sourav Mukhopadhyay", email="sourav.m@gmail.com",
                        phone="+91 9830012345", dob=date(2002, 5, 14), address="Kolkata, West Bengal"),
        models.Customer(username="ananya_s", password=hashed_pw, name="Ananya Sen", email="ananya.sen@yahoo.com",
                        phone="+91 9831122334", dob=date(2003, 11, 22), address="Salt Lake, Kolkata"),
        models.Customer(username="aarav_sh", password=hashed_pw, name="Aarav Sharma",
                        email="aarav.sharma@outlook.com", phone="+91 9810098765", dob=date(1995, 8, 3), address="New Delhi"),
        models.Customer(username="priya_p", password=hashed_pw, name="Priya Patel", email="priya.patel@gmail.com",
                        phone="+91 9925012345", dob=date(1998, 2, 28), address="Ahmedabad, Gujarat")
    ]
    db.add_all(customers)
    db.commit()

    # ---------------------------------------------------------
    # 3. SEED FLIGHTS
    # ---------------------------------------------------------
    flights = [
        # Sector: Kolkata (CCU) <-> Delhi (DEL)
        models.Flight(airline_id=airlines[0].airline_id, source="CCU", destination="DEL", date=date(
            2026, 7, 15), time=time(6, 45), available_seats=58, ticket_price=5500.00, status="Scheduled"),
        models.Flight(airline_id=airlines[1].airline_id, source="DEL", destination="CCU", date=date(
            2026, 7, 15), time=time(16, 30), available_seats=60, ticket_price=4800.00, status="Scheduled"),

        # Sector: Mumbai (BOM) <-> Bengaluru (BLR)
        models.Flight(airline_id=airlines[2].airline_id, source="BOM", destination="BLR", date=date(
            2026, 7, 16), time=time(8, 0), available_seats=57, ticket_price=3200.00, status="Delayed"),

        # Sector: Kolkata (CCU) <-> Mumbai (BOM)
        models.Flight(airline_id=airlines[1].airline_id, source="CCU", destination="BOM", date=date(
            2026, 7, 17), time=time(10, 0), available_seats=59, ticket_price=7500.00, status="Scheduled")
    ]
    db.add_all(flights)
    db.commit()

    # ---------------------------------------------------------
    # 4. SEED RESERVATIONS & PASSENGERS
    # ---------------------------------------------------------
    # Reservation 1: Sourav books 2 tickets for CCU -> DEL
    res_1_passengers = [
        models.Passenger(full_name="Sourav Mukhopadhyay",
                         age=24, gender="Male"),
        models.Passenger(full_name="Riya Mukhopadhyay",
                         age=22, gender="Female")
    ]
    res_1 = models.Reservation(
        customer_id=customers[0].customer_id,
        flight_id=flights[0].flight_id,
        date=date.today(),
        status="Confirmed",
        payment_status="Paid",
        payment_id="pay_A1B2C3D4",
        total_amount=flights[0].ticket_price * len(res_1_passengers),
        passengers=res_1_passengers  # Appending the passengers array directly
    )

    # Reservation 2: Aarav books 3 tickets for BOM -> BLR
    res_2_passengers = [
        models.Passenger(full_name="Aarav Sharma", age=30, gender="Male"),
        models.Passenger(full_name="Neha Sharma", age=28, gender="Female"),
        models.Passenger(full_name="Rohan Sharma", age=6, gender="Male")
    ]
    res_2 = models.Reservation(
        customer_id=customers[2].customer_id,
        flight_id=flights[2].flight_id,
        date=date.today(),
        status="Confirmed",
        payment_status="Paid",
        payment_id="pay_E5F6G7H8",
        total_amount=flights[2].ticket_price * len(res_2_passengers),
        passengers=res_2_passengers
    )

    # Reservation 3: Priya books 1 ticket for CCU -> BOM (Payment Pending)
    res_3_passengers = [
        models.Passenger(full_name="Priya Patel", age=27, gender="Female")
    ]
    res_3 = models.Reservation(
        customer_id=customers[3].customer_id,
        flight_id=flights[3].flight_id,
        date=date.today(),
        status="Confirmed",
        payment_status="Pending",
        payment_id=None,
        total_amount=flights[3].ticket_price * len(res_3_passengers),
        passengers=res_3_passengers
    )

    db.add_all([res_1, res_2, res_3])
    db.commit()

    print("🎉 Database successfully populated with Airlines, Customers, Flights, Reservations, and Multiple Passengers!")
    db.close()


if __name__ == "__main__":
    seed_database()
