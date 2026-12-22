# steps.py - what happens when the user presses a button
# 1 customer -> 2 trip -> 3 confirm -> done
import re
import secrets

from flask import request, session

from config import query
from functions import (ROOM_TYPES, VEHICLES, availability, calc_cost, clean_mobile, dmy,
                       flash, full_mobile, get_destinations, get_hotels, go,
                       mobile_problem, parse_date, today_bd, valid_gmail)


class SoldOut(Exception):
    pass


def handle_post(db, booking, step):
    """Send the submitted form to the function of the current step."""
    if step == 'customer':
        submit_customer(booking)
    elif step == 'trip':
        submit_trip(db, booking)
    elif step == 'confirm':
        submit_confirm(db, booking)
    elif step == 'view':
        submit_view(db)
    go('menu')   # unknown step


def form(key):
    """Value of one form field."""
    return request.form.get(key, '')


# ---------- Step 1: customer ----------
def submit_customer(booking):
    """Check the customer details and move to the next step."""
    name = form('name').strip()
    digits = clean_mobile(form('mobile'))
    email = form('email').strip().lower()
    address = form('address').strip()

    # keep what was typed, even if it is wrong
    booking.update(name=name, mobile=full_mobile(digits) if digits else '',
                   email=email, address=address)

    problem = mobile_problem(digits)
    if not name:
        flash('Name cannot be empty!', 'err', 'name')
    elif problem:
        flash(f'Please check the mobile number: {problem}.', 'err', 'mobile')
    elif not valid_gmail(email):
        flash('Invalid email! Use only small letters and numbers, and end with @gmail.com.', 'err', 'email')
    elif not address:
        flash('Address cannot be empty!', 'err', 'address')
    else:
        go('confirm' if session.pop('from_summary', False) else 'trip')
    go('customer')


# ---------- Step 2: trip ----------
def post_int(key):
    """Form field as a whole number (0 if invalid)."""
    value = form(key).strip()
    return int(value) if re.fullmatch(r'[0-9]{1,8}', value) else 0


def keep_trip_input(db, booking):
    """Remember what was chosen on the trip page."""
    booking['date'] = parse_date(form('date').strip())
    dest = form('dest')
    booking['dest'] = dest if dest in get_destinations(db) else None
    vehicle = form('vehicle')
    booking['vehicle'] = vehicle if vehicle in VEHICLES else None
    booking['seats'] = post_int('seats')

    booking['rooms'] = {}
    for room_type in ROOM_TYPES:
        qty = post_int('room_' + room_type.lower())
        if qty > 0:
            booking['rooms'][room_type] = qty

    # the hotel must belong to the chosen destination
    booking['hotel_id'] = 0
    booking['hotel'] = None
    if booking['dest'] is not None:
        for hotel in get_hotels(db, booking['dest']):
            if hotel['id'] == post_int('hotel'):
                booking['hotel_id'] = hotel['id']
                booking['hotel'] = hotel['hotel']


def fail(message, field):
    """Show an error and stay on the trip page."""
    flash(message, 'err', field)
    go('trip')


def submit_trip(db, booking):
    """Check the trip details and seat / room availability."""
    keep_trip_input(db, booking)

    if form('act') == 'back':
        go('customer')

    # CHECK 1: is everything chosen?
    if booking['date'] is None:
        fail('Please select a valid travel date.', 'date')
    if booking['date'] < today_bd():
        fail('Past dates are not allowed! Please select today or a future date.', 'date')
    if booking['dest'] is None:
        fail('Please select a destination.', 'dest')
    if booking['vehicle'] is None:
        fail('Please choose a vehicle (Bus, Train or Plane).', 'vtile-first')
    if booking['seats'] < 1:
        fail('Please choose at least 1 seat.', 'seats')
    if booking['hotel_id'] == 0:
        fail('Please select a hotel.', 'hotel')
    if sum(booking['rooms'].values()) < 1:
        fail('Please book at least one room.', 'room-single')

    # CHECK 2: are the seats and rooms still free?
    left = availability(db, booking['date'], booking['dest'], booking['hotel_id'])
    seats_left = left['seats'][VEHICLES.index(booking['vehicle'])]
    if seats_left < 1:
        fail(f"No {booking['vehicle']} seats available on {dmy(booking['date'])}. "
             "Please choose another vehicle or date.", 'vtile-first')
    if booking['seats'] > seats_left:
        fail(f"Only {seats_left} {booking['vehicle']} seats are available.", 'seats')
    for i, room_type in enumerate(ROOM_TYPES):
        if booking['rooms'].get(room_type, 0) > left['rooms'][i]:
            fail(f"Only {left['rooms'][i]} {room_type} rooms are available in {booking['hotel']}.",
                 'room-' + room_type.lower())

    go('confirm')


# ---------- Step 3: confirm ----------
def submit_confirm(db, booking):
    """Confirm the booking or go back to edit it."""
    action = form('act')
    if action == 'edit_customer':
        session['from_summary'] = True
        go('customer')
    if action == 'edit_trip':
        go('trip')

    try:
        booking_id = save_booking(db, booking)
    except Exception as e:          # seats / rooms just taken, or database error
        flash(str(e))
        go('trip')
    session['bid'] = booking_id
    session['b'] = {}
    go('done')


# ---------- View a booking ----------
def submit_view(db):
    """Search a booking by its ID."""
    booking_id = form('v').strip().upper()
    if query(db, "SELECT 1 FROM bookings WHERE booking_id = %s", (booking_id,)):
        session['show'] = booking_id
        go('details')
    flash('Booking ID not found!')
    go('result')


# ---------- Missing answers? go back ----------
def guard_step(booking, step):
    """Stop the user from skipping a step."""
    has_customer = all(booking.get(k) for k in ('name', 'mobile', 'email', 'address'))
    has_trip = all(booking.get(k) for k in ('date', 'dest', 'vehicle', 'seats', 'hotel_id', 'rooms'))

    if step == 'trip' and not booking.get('name'):
        go('customer')
    if step == 'confirm' and not has_customer:
        go('customer')
    if step == 'confirm' and not has_trip:
        go('trip')


# ---------- Save (one transaction) ----------
def save_booking(db, booking):
    """Save the booking and its rooms together; returns the booking ID."""
    total = calc_cost(booking['seats'], booking['vehicle'], booking['rooms'])[3]
    try:
        db.begin()
        # lock this destination's hotels so two people cannot take the same seat
        query(db, "SELECT id FROM hotels WHERE destination = %s FOR UPDATE", (booking['dest'],))

        left = availability(db, booking['date'], booking['dest'], booking['hotel_id'])
        if booking['seats'] > left['seats'][VEHICLES.index(booking['vehicle'])]:
            raise SoldOut('Sorry! The seats were just taken by another booking. Booking cancelled.')
        for i, room_type in enumerate(ROOM_TYPES):
            if booking['rooms'].get(room_type, 0) > left['rooms'][i]:
                raise SoldOut('Sorry! The rooms were just taken by another booking. Booking cancelled.')

        # unique ID like BK12345
        while True:
            booking_id = f'BK{10000 + secrets.randbelow(90000)}'
            if not query(db, "SELECT 1 FROM bookings WHERE booking_id = %s", (booking_id,)):
                break

        query(db, """INSERT INTO bookings
                (booking_id, booking_date, name, mobile, email, address, destination, vehicle, seats, hotel_id, total_price)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
              (booking_id, booking['date'], booking['name'], booking['mobile'], booking['email'],
               booking['address'], booking['dest'], booking['vehicle'], booking['seats'],
               booking['hotel_id'], total))

        for room_type, qty in booking['rooms'].items():
            query(db, "INSERT INTO booking_rooms (booking_id, room_type, qty) VALUES (%s,%s,%s)",
                  (booking_id, room_type, qty))

        db.commit()
        return booking_id
    except Exception:
        db.rollback()   # undo everything
        raise
