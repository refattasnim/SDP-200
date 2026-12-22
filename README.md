# ✈️ Travel Agency Booking System

A web-based Travel Agency Booking System built with **Python (Flask)** and **MySQL**. Users can book transport and hotel rooms, check live availability, get a receipt and printable voucher, and look up old bookings by a unique Booking ID. It also runs as a desktop app.

> **SDP 200 Project**
> Department of Computer Science and Engineering, Bangladesh University of Business and Technology (BUBT)

| | |
|---|---|
| **Presented by** | Refat Tasnim (ID: 20255103075), Sadika Tabassum (ID: 20255103068), Sayem All Imam (ID: 20255103051), Md. Adnan Sami (ID: 20255103068), Md. Jahid Hasan (ID: 20255103049) |
| **Submitted to** | Nusrat Sultana, Lecturer, Department of CSE, BUBT |

---

## 📌 Project Overview

1. **Book Travel:** enter customer details, choose trip details, confirm, and get a receipt.
2. **View Booking:** find a booking by its Booking ID and print the voucher again.

## ✨ Features

- Dashboard with the number of destinations, partner hotels and bookings
- Five destinations, each with five hotels (25 hotels)
- Three transport options (Bus, Train, Plane) and three room types (Single, Double, Family)
- 3-step booking form: Customer → Trip → Confirmation
- Mobile number, email and date validation
- Live seat and room availability and live price estimate
- Overbooking prevention: availability is checked again inside the transaction
- 10% transport discount for 7 or more seats
- Unique Booking ID (`BK` + 5 digits)
- On-screen receipt and printable voucher
- Parameterized SQL queries and escaped HTML output

## 🛠️ Technologies Used

- Python 3, Flask, PyMySQL
- MySQL (Aiven cloud or local XAMPP)
- HTML, CSS and JavaScript
- pywebview (desktop window) and PyInstaller (`.exe` build)
- Git and GitHub

## 📍 Available Destinations

Cox Bazar · Sundarban · Saint Martin · Sajek · Sylhet

## 💰 Pricing

| Transport | Price per Seat |
|-----------|---------------:|
| Bus       | 500 BDT |
| Train     | 800 BDT |
| Plane     | 3000 BDT |

| Room Type | Price per Room |
|-----------|---------------:|
| Single    | 2000 BDT |
| Double    | 3500 BDT |
| Family    | 5000 BDT |

**Total Price = Room Cost + Transport Cost − Discount**

**Example:** 10 train seats + 1 Double room + 2 Family rooms

```
Train x 10 @ 800             8000 BDT
Transport discount (10%)    - 800 BDT
Double room x 1 @ 3500       3500 BDT
Family room x 2 @ 5000      10000 BDT
TOTAL                       20700 BDT
```

## 📂 Project Structure

```
travelagency/
├── refat/
│   ├── app.py                   # starts the app and shows the correct step
│   ├── config.py                # database settings and connection
│   ├── setup_db.py              # creates tables and hotel data (run once)
│   ├── desktop.py               # desktop window version
│   └── TravelAgency.spec        # .exe build settings
├── sadika/
│   ├── functions.py             # prices, validation, availability, calculations
│   ├── schema.sql               # database + tables + hotels (local MySQL)
│   └── schema_for_hosting.sql   # tables + hotels (used by setup_db.py)
├── sayem/
│   ├── layout.py                # header, footer, icons
│   ├── receipt.py               # receipt and printable voucher
│   └── static/style.css         # design
├── adnan/
│   └── steps.py                 # form handling and saving bookings
├── jahid/
│   └── views.py                 # pages the user sees
├── requirements.txt
└── README.md
```

## 🚀 How to Run

```bash
# 1. Clone the repository
git clone <repository-url>
cd <repository-folder>

# 2. Create a virtual environment and install packages
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**Database**

- **Local (XAMPP):** start MySQL. No `.env` file is needed.
- **Online (Aiven):** put `ca.pem` in the project folder and create a `.env` file there:

```
DB_HOST=your-host.aivencloud.com
DB_PORT=your-port
DB_USER=your-user
DB_PASS=your-password
DB_NAME=travel_agency
DB_SSL_CA=ca.pem
```

Then run:

```bash
python refat/setup_db.py   # first time only
python refat/app.py        # open http://localhost:5000
python refat/desktop.py    # or: desktop window
```

> Never upload `.env` to GitHub. It holds the database password.

**Troubleshooting**
- *Database error* → check that MySQL is running, `.env` is correct and `setup_db.py` has been run.
- *No module named flask* → activate `.venv` and run `pip install -r requirements.txt`.

## 🖥️ Application Screens

1. **Dashboard:** counts of destinations, partner hotels and bookings, plus **Book Travel**, **View Booking** and **Exit** options.
2. **Book Travel:** the 3-step booking form with a step indicator.
3. **Receipt:** the final receipt with the Booking ID and a print button.
4. **View Booking:** type a Booking ID to see the receipt again. A wrong ID shows `Booking ID not found!`.

## 📸 Application Workflow

1. Enter customer information (name, mobile, email, address).
2. Select destination and travel date.
3. Choose transport and number of seats.
4. Select a hotel and room types.
5. Review the booking summary, then choose:
   - **Confirm booking** to save
   - **Edit** customer details
   - **Edit** trip details
   - **Cancel and return to dashboard**
6. Receive a Booking ID and receipt.
7. Print the voucher.

To see an old booking, open **View Booking** and type the ID.

## ✅ Input Validation

| Field | Rule |
|-------|------|
| Name / Address | Cannot be empty |
| Mobile | Bangladesh format with `+880` label, 10 digits, operator code 013 to 019 |
| Email | Small letters and numbers only, ending with `@gmail.com` |
| Date | Past dates cannot be chosen |
| Seats / Rooms | Limited to what is available on the selected date |

## 🗂️ Database

| Table | Purpose |
|-------|---------|
| `hotels` | Room and seat capacity of each hotel |
| `bookings` | Booking ID, travel date, customer details, destination, vehicle, seats, hotel, total price |
| `booking_rooms` | Room type and quantity for each booking |

- **Rooms left** = hotel capacity − rooms booked on that date
- **Seats left** = destination capacity − seats booked on that date
- A booking is saved in one transaction with row locking: all of it is saved, or nothing.

### Relationships and constraints

| Rule | Where | What it does |
|------|-------|--------------|
| 1 hotel → many bookings | `bookings.hotel_id` (FOREIGN KEY) | Only a real hotel can be booked |
| 1 booking → many room rows | `booking_rooms.booking_id` (FOREIGN KEY, `ON DELETE CASCADE`) | Deleting a booking deletes its rooms |
| `UNIQUE (destination, hotel)` | `hotels` | No duplicate hotel in a destination |
| `ENUM` | `vehicle`, `room_type` | Only the allowed values can be saved |
| `INDEX` | `bookings.created_at` | Faster searching by booking time |

### Availability query

```sql
SELECT r.room_type, SUM(r.qty) AS total
FROM booking_rooms r
JOIN bookings b ON b.booking_id = r.booking_id
WHERE b.booking_date = %s AND b.hotel_id = %s
GROUP BY r.room_type;
```

### Saving a booking (transaction)

```python
db.begin()                                      # START
# lock the hotels of this destination so two users cannot take the same seat
query(db, "SELECT id FROM hotels WHERE destination = %s FOR UPDATE", ...)
# check availability again, then create a unique Booking ID
# INSERT INTO bookings ... and INSERT INTO booking_rooms ...
db.commit()                                     # everything worked
db.rollback()                                   # on error: undo everything
```

## 🧠 How the Code Works

| Area | Files | What they do |
|------|-------|--------------|
| Start | `app.py` | Starts Flask and shows the correct step |
| Connection | `config.py` | Reads `.env` and connects to MySQL with PyMySQL |
| Prices and checks | `functions.py` | Price tables, `calc_cost`, validation, availability counts |
| Booking logic | `steps.py` | `submit_customer`, `submit_trip`, `submit_confirm`, `save_booking` |
| Pages | `views.py` | Dashboard, booking steps and view-booking pages |
| Receipt | `receipt.py` | Receipt and printable voucher |
| Layout and design | `layout.py`, `style.css` | Same header, footer and icons on every page |
| Database | `schema.sql`, `schema_for_hosting.sql` | Tables, constraints and 25 hotels |

The page address stays the same: the current step is remembered in the Flask **session**.

**Concepts practiced:** database design, primary / foreign / unique keys, SQL joins and `GROUP BY`, transactions with row locking, parameterized queries, input validation, sessions, cloud database.

## 🧾 Sample Output

```
================================================
    TRAVEL AGENCY  -  Booking Confirmation
             BOOKING ID : BK89714
================================================
  CUSTOMER
  Name        : Refat Tasnim
  Mobile      : 01401609554
  Email       : refat@gmail.com
  Address     : Mirpur, Dhaka
------------------------------------------------
  TRIP DETAILS
  Travel date : 29-12-2026
  Destination : Cox Bazar
  Vehicle     : Train (2 seats)
  Hotel       : Sea Pearl Beach Resort & Spa
  Rooms       : Double x 1
------------------------------------------------
  PAYMENT
  Train x 2 @ 800                      1600 BDT
  Double room x 1 @ 3500               3500 BDT
------------------------------------------------
  TOTAL                                5100 BDT
================================================
  Please keep this voucher and show your Booking ID at check-in.
================================================
```

## 👥 Team Contribution

| Member | Area | Responsibilities | Main Files |
|--------|------|------------------|------------|
| **Refat Tasnim** | Setup and Connection | Flask app startup and routing, database connection, database setup script, desktop version | `app.py`, `config.py`, `setup_db.py`, `desktop.py` |
| **Sadika Tabassum** | Database and Logic | Tables, keys, constraints, hotel data, prices, validation, availability queries, price calculation | `schema.sql`, `functions.py` |
| **Sayem** | Design | Header, footer, icons, colour theme, receipt and printable voucher | `layout.py`, `style.css`, `receipt.py` |
| **Adnan** | Booking Logic | Button handling, saving bookings with a transaction, unique Booking ID | `steps.py` |
| **Jahid** | Booking Flow Pages | Dashboard, customer, trip, confirmation and view-booking pages | `views.py` |

## 🔮 Possible Future Improvements

- Cancel or edit a saved booking
- Search bookings by name or mobile number
- Admin login to manage hotels and prices
- Online payment

## 📚 Academic Information

- **Project Title:** Travel Agency Booking System
- **Project Type:** SDP 200 Project
- **Department:** Computer Science and Engineering
- **Institution:** Bangladesh University of Business and Technology (BUBT)

## 👨‍💻 Authors

Refat Tasnim · Sadika Tabassum · Sayem All Imam · Md. Adnan Sami · Md. Jahid Hasan
Department of Computer Science and Engineering, BUBT

GitHub: [@refattasnim](https://github.com/refattasnim)

⭐ If you find this project useful, feel free to explore the source code.
