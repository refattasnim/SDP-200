# functions.py - prices, date helpers, validation, availability,
# price calculation, session and text helpers
import re
from datetime import date, datetime, timedelta, timezone

from flask import abort, redirect, session

from config import query

# ---------- Prices (change them here) ----------
VEHICLE_PRICE = {'Bus': 500, 'Train': 800, 'Plane': 3000}          # BDT per seat
ROOM_PRICE = {'Single': 2000, 'Double': 3500, 'Family': 5000}      # BDT per room
VEHICLE_COLUMN = {'Bus': 'bus_seats', 'Train': 'train_seats', 'Plane': 'plane_seats'}
ROOM_COLUMN = {'Single': 'single_rooms', 'Double': 'double_rooms', 'Family': 'family_rooms'}
VEHICLES = ['Bus', 'Train', 'Plane']
ROOM_TYPES = ['Single', 'Double', 'Family']


# ---------- Date helpers ----------
def today_bd():
    """Today's date in Bangladesh time (UTC+6), like 2026-12-06."""
    return datetime.now(timezone(timedelta(hours=6))).strftime('%Y-%m-%d')


def dmy(value):
    """2026-12-06 -> 06-12-2026"""
    return date.fromisoformat(str(value)).strftime('%d-%m-%Y')


def parse_date(text):
    """Accepts yyyy-mm-dd or dd-mm-yyyy. Returns 'yyyy-mm-dd' or None."""
    if m := re.fullmatch(r'([0-9]{4})-([0-9]{2})-([0-9]{2})', text):
        year, month, day = map(int, m.groups())
    elif m := re.fullmatch(r'([0-9]{2})-([0-9]{2})-([0-9]{4})', text):
        day, month, year = map(int, m.groups())
    else:
        return None
    try:
        return date(year, month, day).isoformat()   # rejects 31-02-2026
    except ValueError:
        return None


# ---------- Input validation ----------
def clean_mobile(raw):
    """+8801712345678, 01712345678 and 1712-345678 all become 1712345678."""
    s = re.sub(r'[^0-9]', '', raw)
    if s.startswith('880') and (len(s) > 10 or raw.strip().startswith('+')):
        s = s[3:]
    if s.startswith('0'):
        s = s[1:]
    return s[:10]


def mobile_problem(digits):
    """Returns a message, or None when the number is fine."""
    if digits == '':
        return 'Enter your mobile number'
    if digits[0] != '1':
        return 'A Bangladesh mobile number starts with 01'
    if len(digits) >= 2 and not '3' <= digits[1] <= '9':
        return 'Operator code must be 013 - 019 (for example 017, 018, 019)'
    missing = 10 - len(digits)
    if missing > 0:
        return f"{missing} more digit{'' if missing == 1 else 's'} needed"
    return None


def full_mobile(digits):
    """Add the leading 0 to the 10 stored digits."""
    return '0' + digits


def valid_gmail(email):
    """True if the email is a valid @gmail.com address."""
    return re.fullmatch(r'[a-z0-9]+@gmail\.com', email) is not None


# ---------- Questions to the database ----------
def get_destinations(db):
    """List of destination names."""
    rows = query(db, "SELECT destination FROM hotels GROUP BY destination ORDER BY MIN(id)")
    return [r['destination'] for r in rows]


def get_hotels(db, destination):
    """All hotels of one destination."""
    return query(db, "SELECT * FROM hotels WHERE destination = %s ORDER BY id", (destination,))


def get_hotel_map(db):
    """Hotels grouped by destination."""
    hotel_map = {}
    for row in query(db, "SELECT id, destination, hotel FROM hotels ORDER BY id"):
        hotel_map.setdefault(row['destination'], []).append({'id': row['id'], 'name': row['hotel']})
    return hotel_map


def availability(db, travel_date, destination, hotel_id):
    """{'seats': [bus, train, plane], 'rooms': [single, double, family]}, never negative."""
    seats = [0, 0, 0]
    rooms = [0, 0, 0]
    hotels = get_hotels(db, destination)

    # 1: total seats of all hotels in this destination
    for hotel in hotels:
        for i, vehicle in enumerate(VEHICLES):
            seats[i] += int(hotel[VEHICLE_COLUMN[vehicle]])

    # 2: subtract the seats already booked on this date
    rows = query(db, """SELECT vehicle, SUM(seats) AS total FROM bookings
                        WHERE booking_date = %s AND destination = %s GROUP BY vehicle""",
                 (travel_date, destination))
    for row in rows:
        if row['vehicle'] in VEHICLES:
            seats[VEHICLES.index(row['vehicle'])] -= int(row['total'])

    # 3: rooms of the chosen hotel, minus the rooms already booked
    if hotel_id > 0:
        for hotel in hotels:
            if hotel['id'] == hotel_id:
                rooms = [int(hotel[ROOM_COLUMN[t]]) for t in ROOM_TYPES]
        rows = query(db, """SELECT r.room_type, SUM(r.qty) AS total
                            FROM booking_rooms r
                            JOIN bookings b ON b.booking_id = r.booking_id
                            WHERE b.booking_date = %s AND b.hotel_id = %s GROUP BY r.room_type""",
                     (travel_date, hotel_id))
        for row in rows:
            if row['room_type'] in ROOM_TYPES:
                rooms[ROOM_TYPES.index(row['room_type'])] -= int(row['total'])

    return {'seats': [max(0, n) for n in seats], 'rooms': [max(0, n) for n in rooms]}


# ---------- Price calculation ----------
def calc_cost(seats, vehicle, rooms):
    """(transport, discount, room cost, total). 7+ seats = 10% off transport."""
    transport = seats * VEHICLE_PRICE[vehicle]
    discount = transport * 10 // 100 if seats >= 7 else 0
    room_cost = sum(qty * ROOM_PRICE[t] for t, qty in rooms.items())
    return transport, discount, room_cost, room_cost + transport - discount


# ---------- Session helpers ----------
def flash(message, kind='err', field=''):
    """Save a message for the NEXT page. field = box to put the cursor in."""
    session['flash'] = [kind, message]
    session.pop('focus', None)
    if field:
        session['focus'] = field


def go(step):
    """Post/Redirect/Get: change step, redirect and stop."""
    session['step'] = step
    abort(redirect('/'))


# ---------- Text helpers ----------
def rooms_text(rooms):
    """Rooms as readable text, like "Single x 2"."""
    return ', '.join(f'{t} x {q}' for t, q in rooms.items()) or 'none'
