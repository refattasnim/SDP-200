# receipt.py - booking confirmation + printable voucher
from config import query
from functions import ROOM_PRICE, VEHICLE_PRICE, dmy
from layout import h


def voucher_field(label, value):
    return f'<div class="vr"><span>{h(label)}</span><b>{h(value)}</b></div>'


def span(label, value, cls=''):
    return f'<div{cls}><span>{label}</span><b>{h(value)}</b></div>'


def show_receipt(db, booking_id):
    """Returns the HTML, or None if the booking ID does not exist."""
    rows = query(db, "SELECT b.*, h.hotel FROM bookings b JOIN hotels h ON h.id = b.hotel_id "
                     "WHERE b.booking_id = %s", (booking_id,))
    if not rows:
        return None
    r = rows[0]
    rooms = query(db, "SELECT room_type, qty FROM booking_rooms WHERE booking_id = %s", (booking_id,))

    price = VEHICLE_PRICE[r['vehicle']]
    transport = r['seats'] * price
    discount = transport * 10 // 100 if r['seats'] >= 7 else 0
    booked_on = r['created_at'].strftime('%d-%m-%Y %I:%M %p')
    travel_date = dmy(r['booking_date'])
    rooms_line = ', '.join(f"{x['room_type']} x {x['qty']}" for x in rooms)
    vehicle = f"{r['vehicle']} ({r['seats']} seats)"
    room_cost = sum(x['qty'] * ROOM_PRICE[x['room_type']] for x in rooms)

    room_rows = ''.join(
        f"<tr><td>{h(x['room_type'])} room x {h(x['qty'])} @ {ROOM_PRICE[x['room_type']]}</td>"
        f"<td>{x['qty'] * ROOM_PRICE[x['room_type']]} BDT</td></tr>" for x in rooms)

    # screen layout
    out = ('<div class="rcpt"><div class="rh">'
           '<div class="rb">Travel<span>Agency</span><small>Booking Confirmation</small></div>'
           f'<div class="rid"><small>Booking ID</small><b>{h(r["booking_id"])}</b></div></div>'
           '<div class="rbody">'
           '<div class="rcol"><h4>Customer</h4><div class="rg">'
           + span('Name', r['name']) + span('Mobile', r['mobile'])
           + span('Email', r['email']) + span('Address', r['address'])
           + '</div></div>'
           '<div class="rcol"><h4>Trip details</h4><div class="rg">'
           + span('Travel date', travel_date) + span('Destination', r['destination'])
           + span('Vehicle', vehicle) + span('Hotel', r['hotel'])
           + span('Rooms', rooms_line, ' class="full"')
           + '</div></div>'
           '<div class="rcol"><h4>Payment</h4><table class="pay">'
           f'<tr><td>{h(r["vehicle"])} x {h(r["seats"])} @ {price}</td><td>{transport} BDT</td></tr>')
    if discount:
        out += f'<tr><td>Transport discount (10%)</td><td>- {discount} BDT</td></tr>'
    out += (room_rows
            + f'<tr class="tot"><td>Total</td><td>{h(r["total_price"])} BDT</td></tr>'
            '</table></div></div>'
            f'<div class="rf">Booked on {h(booked_on)} &middot; Please keep this voucher and show your Booking ID at check-in.</div></div>')

    # A4 voucher (visible only when printing)
    out += ('<div class="vwrap">'
            '<div class="vt">Travel Agency</div><div class="vs">Booking Voucher</div>'
            f'<div class="vi">Booking ID: {h(r["booking_id"])}</div><div class="vl"></div>'
            '<div class="vsec">CUSTOMER</div>'
            + voucher_field('Name', r['name']) + voucher_field('Mobile', r['mobile'])
            + voucher_field('Email', r['email']) + voucher_field('Address', r['address'])
            + '<div class="vsec">TRIP</div>'
            + voucher_field('Travel date', travel_date) + voucher_field('Destination', r['destination'])
            + voucher_field('Vehicle', vehicle) + voucher_field('Hotel', r['hotel'])
            + voucher_field('Rooms', rooms_line)
            + '<div class="vsec">PAYMENT</div>'
            + voucher_field('Transport', f'{transport} BDT'))
    if discount:
        out += voucher_field('Discount (10%)', f'- {discount} BDT')
    out += (voucher_field('Rooms', f'{room_cost} BDT')
            + '<div class="vl thin"></div>'
            + voucher_field('TOTAL', f"{r['total_price']} BDT")
            + f'<div class="vn">Booked on {h(booked_on)}. Please show your Booking ID at check-in.</div></div>')
    return out
