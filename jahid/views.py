# views.py - what the user SEES for each step
import json
from datetime import date

from flask import session

from config import query
from functions import (ROOM_PRICE, ROOM_TYPES, VEHICLE_PRICE, VEHICLES, calc_cost, dmy,
                       get_destinations, get_hotel_map, rooms_text, today_bd)
from layout import ask, card, footer_html, h, header_html, ico
from receipt import show_receipt

# JavaScript of the customer and trip pages (runs in the browser)
CUSTOMER_JS = r"""
<script>
(function () {
    var phone = document.getElementById('mobile');
    var email = document.getElementById('email');

    // Mobile box: keep only digits, drop a leading 880 or 0, put a space after 4 digits
    function formatPhone() {
        var raw = phone.value, s = raw.replace(/[^0-9]/g, '');
        if (s.indexOf('880') === 0 && (s.length > 10 || raw.trim().charAt(0) === '+')) s = s.substring(3);
        if (s.charAt(0) === '0') s = s.substring(1);
        if (s.length > 10) s = s.substring(0, 10);
        var shown = s.length > 4 ? s.substring(0, 4) + ' ' + s.substring(4) : s;
        if (shown !== phone.value) phone.value = shown;
    }
    phone.addEventListener('input', formatPhone);

    // (the typing in the box is cleaned live; the server checks everything again in steps.py)
    // Pressing Enter moves to the next field. Only Enter in the Address field submits the form.
    var order = ['name', 'mobile', 'email', 'address'].map(function (id) { return document.getElementById(id); });
    order.forEach(function (box, i) {
        box.addEventListener('keydown', function (e) {
            if (e.key !== 'Enter' || i === order.length - 1) return;
            e.preventDefault();
            order[i + 1].focus();
        });
    });

    // Email box: capital letters become small, only a-z 0-9 @ . are accepted
    email.addEventListener('input', function () {
        var clean = email.value.toLowerCase().replace(/[^a-z0-9@.]/g, '');
        if (clean !== email.value) email.value = clean;
    });
})();
</script>
"""
TRIP_JS = r"""
<script>
(function () {
    var C = TRIP;
    var $ = function (id) { return document.getElementById(id); };
    var destBox = $('dest'), hotelBox = $('hotel'), dateBox = $('date'), vehicleInput = $('vehicle');
    var statusBox = $('status');
    var tiles = [].slice.call(document.querySelectorAll('.vtile'));
    var seatsCounter = $('seats');
    var roomCounters = C.rooms.map(function (t) { return $('room-' + t.toLowerCase()); });
    var avail = null;      // {seats:[..], rooms:[..]} or null while unknown
    var ticket = 0;        // ignores answers that arrive too late

    // ----- counters (- 2 +) -----
    // value() reads the number; show() updates the hidden input and greys out - or + at the limit;
    // setValue() changes it but keeps it between min and max.
    function value(c) { return parseInt(c.querySelector('.cv').textContent, 10) || 0; }
    function show(c) {
        var v = value(c), min = +c.dataset.min, max = +c.dataset.max;
        c.querySelector('input').value = v;
        c.querySelector('.cm').classList.toggle('off', v <= min);
        c.querySelector('.cp').classList.toggle('off', v >= max);
    }
    function setValue(c, v) {
        v = Math.max(+c.dataset.min, Math.min(+c.dataset.max, v));
        c.querySelector('.cv').textContent = v;
        show(c);
    }
    function setMax(c, max) {                       // the limit = what is still available
        c.dataset.max = Math.max(+c.dataset.min, max);
        if (value(c) > +c.dataset.max) setValue(c, +c.dataset.max);
        show(c);
        updateTotal();
    }
    [seatsCounter].concat(roomCounters).forEach(function (c) {
        c.querySelector('.cm').addEventListener('click', function () { setValue(c, value(c) - 1); updateTotal(); });
        c.querySelector('.cp').addEventListener('click', function () { setValue(c, value(c) + 1); updateTotal(); });
        show(c);
    });

    // ----- live total: transport + rooms - discount -----
    // Same rule as calc_cost() in functions.py (7+ seats = 10% off transport)
    function updateTotal() {
        var v = vehicleInput.value;
        var seats = v ? value(seatsCounter) : 0;
        var transport = v ? seats * C.vprice[v] : 0;
        var discount = seats >= 7 ? Math.floor(transport * 10 / 100) : 0;
        var rooms = 0;
        C.rooms.forEach(function (t, i) { rooms += value(roomCounters[i]) * C.rprice[t]; });
        $('total').textContent = (rooms + transport - discount) + ' BDT';
        var note = 'Transport ' + (transport - discount) + ' + Rooms ' + rooms;
        if (discount > 0) note += '   (10% transport discount applied)';
        $('totalnote').textContent = note;
    }

    // ----- hotels of the chosen destination -----
    function fillHotels(selectedId) {
        hotelBox.innerHTML = '';
        hotelBox.appendChild(new Option('Select hotel', 0));
        (C.hotels[destBox.value] || []).forEach(function (h) {
            var o = new Option(h.name, h.id);
            if (h.id === selectedId) o.selected = true;
            hotelBox.appendChild(o);
        });
    }

    // ----- seats left / sold out / room limits -----
    // apply() uses the numbers from the server (avail) to: show "x seats left" / "Sold out" on the
    // vehicle tiles, limit the seat counter, and limit each room counter.
    function dmy(s) { var p = s.split('-'); return p[2] + '-' + p[1] + '-' + p[0]; }

    function apply() {
        tiles.forEach(function (t, i) {
            var info = t.querySelector('em');
            if (avail === null) { info.textContent = ''; t.classList.remove('sold'); return; }
            var left = avail.seats[i];
            info.textContent = left === 0 ? 'Sold out' : left + ' seats left';
            t.classList.toggle('sold', left === 0);
            if (left === 0 && vehicleInput.value === t.dataset.v) {
                vehicleInput.value = '';
                t.classList.remove('sel');
            }
        });
        var vi = C.vehicles.indexOf(vehicleInput.value);
        setMax(seatsCounter, (avail === null || vi < 0) ? 50 : Math.max(1, avail.seats[vi]));

        var haveHotel = +hotelBox.value > 0;
        C.rooms.forEach(function (t, i) {
            var info = $('info-room-' + t.toLowerCase());
            var text = C.rprice[t] + ' BDT per room';
            if (avail === null || !haveHotel) {
                info.textContent = text + (haveHotel || avail === null ? '' : '  -  select a hotel first');
                info.classList.remove('bad');
                setMax(roomCounters[i], 20);
            } else {
                var left = avail.rooms[i];
                info.textContent = text + '  -  ' + (left === 0 ? 'none available' : left + ' available');
                info.classList.toggle('bad', left === 0);
                setMax(roomCounters[i], left);
            }
        });
        updateTotal();
    }

    // ----- ask the server what is free (AJAX: fetch() = a request without reloading the page) -----
    // ticket = a number that makes us ignore old, late answers.
    // ask the server what is free (date, destination or hotel changed) -----
    function refresh() {
        var mine = ++ticket;
        if (!destBox.value || !dateBox.value) {
            avail = null;
            statusBox.textContent = destBox.value ? 'Select a travel date.' : 'Select a destination to see live availability.';
            apply();
            return;
        }
        statusBox.textContent = 'Checking availability...';
        var url = '/?ajax=avail&date=' + encodeURIComponent(dateBox.value)
                + '&dest=' + encodeURIComponent(destBox.value) + '&hotel=' + encodeURIComponent(hotelBox.value);
        fetch(url).then(function (r) { return r.json(); }).then(function (data) {
            if (mine !== ticket) return;
            if (data.error) { statusBox.textContent = 'Database error: ' + data.error; return; }
            avail = data;
            statusBox.textContent = 'Live availability for ' + dmy(dateBox.value)
                + (+hotelBox.value > 0 ? '' : ' (select a hotel to see rooms)');
            apply();
        }).catch(function (e) {
            if (mine === ticket) statusBox.textContent = 'Database error: ' + e.message;
        });
    }

    // ----- choosing a vehicle: a sold-out one cannot be chosen -----
    tiles.forEach(function (t) {
        t.addEventListener('click', function () {
            if (t.classList.contains('sold')) return;
            vehicleInput.value = t.dataset.v;
            tiles.forEach(function (x) { x.classList.toggle('sel', x === t); });
            apply();
        });
    });

    // Enter inside a box must not send the form by accident (only the Next button does)
    $('tripform').addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && e.target.tagName !== 'BUTTON') e.preventDefault();
    });

    // When the date / destination / hotel changes, ask the server again
    dateBox.addEventListener('change', refresh);
    destBox.addEventListener('change', function () { fillHotels(0); refresh(); });
    hotelBox.addEventListener('change', refresh);

    // First run when the page opens
    fillHotels(C.hotel);
    updateTotal();
    refresh();
})();
</script>
"""

PRINT_BUTTON = f'<button class="btn" onclick="window.print()">{ico("printer", 16)} Print booking details</button>'
MIDDLE = '<div style="margin-top:auto;margin-bottom:auto">'


def script_json(value):
    """JSON that is safe inside <script>."""
    return (json.dumps(value).replace('<', '\\u003C').replace('>', '\\u003E')
            .replace('&', '\\u0026').replace("'", '\\u0027'))


def show_page(db, booking, step):
    flash = session.pop('flash', None)
    focus = session.pop('focus', '')

    phases = {'customer': 0, 'trip': 1, 'confirm': 2}
    is_booking = step in phases
    active = 'book' if is_booking else 'view' if step in ('view', 'details') else 'dash'

    titles = {'menu': 'Dashboard', 'view': 'View Booking', 'details': 'Booking Details',
              'result': 'Dashboard', 'done': 'Booking Complete', 'bye': 'Goodbye'}
    subtitles = {'menu': 'Plan your trip: transport, hotels and rooms in one place',
                 'view': 'Find a booking and print its details',
                 'details': 'Your booking voucher',
                 'done': 'Your booking is confirmed',
                 'result': 'Travel Agency Booking System',
                 'bye': 'We hope to see you again'}
    body_class = 'wide' if step in ('menu', 'done', 'details') else ''

    out = header_html(titles.get(step, 'Book Travel'), active,
                      subtitles.get(step, 'Complete your booking in 3 simple steps'), body_class)
    if is_booking:
        out += show_progress_bar(phases[step])
    if flash and step != 'result':
        out += f'<div class="alert {flash[0]}">{h(flash[1])}</div>'

    pages = {'menu': lambda: show_menu(db),
             'customer': lambda: show_customer(booking),
             'trip': lambda: show_trip(db, booking),
             'confirm': lambda: show_confirm(booking),
             'done': lambda: show_done(db),
             'result': lambda: show_result(flash),
             'view': show_view_form,
             'details': lambda: show_details(db),
             'bye': show_bye}
    if step in pages:
        out += pages[step]()

    if is_booking or step == 'view':
        out += f'<p class="cancel"><a href="/?go=menu">{ico("arrow-left", 16)}Cancel and return to dashboard</a></p>'

    # cursor in the box that has the mistake, marked red
    if flash and focus:
        out += ('<script>(function(){var el=document.getElementById(' + script_json(focus) + ');if(!el)return;'
                'el.classList.add("bad");el.focus();'
                'if(el.type==="text"){var n=el.value.length;el.setSelectionRange(n,n);}'
                'el.scrollIntoView({block:"center"});'
                'var clear=function(){el.classList.remove("bad");};'
                'el.addEventListener("input",clear);el.addEventListener("change",clear);el.addEventListener("click",clear);})();</script>')
    return out + footer_html()


def show_progress_bar(phase):
    out = '<div class="steps noprint">'
    for i, label in enumerate(['Customer details', 'Trip details', 'Confirmation']):
        if i < phase:
            cls, mark = 'fin', '&#10003;'
        elif i == phase:
            cls, mark = 'on', i + 1
        else:
            cls, mark = '', i + 1
        out += f'<div class="{cls}"><i>{mark}</i>{label}</div>'
    return out + '</div>'


# ---------- Dashboard ----------
def count(db, sql):
    return query(db, sql)[0]['n']


def show_menu(db):
    stats = [(count(db, "SELECT COUNT(DISTINCT destination) AS n FROM hotels"), 'Destinations', 'pin'),
             (count(db, "SELECT COUNT(*) AS n FROM hotels"), 'Partner hotels', 'brief'),
             (count(db, "SELECT COUNT(*) AS n FROM bookings"), 'Bookings made', 'check')]
    out = '<div class="stats">'
    for number, label, icon in stats:
        out += f'<div class="stat"><div class="ic">{ico(icon, 22)}</div><div><b>{number}</b><span>{label}</span></div></div>'
    out += '</div>' + card('What would you like to do?', 'Choose an option to continue') + '<div class="tiles">'
    for link, icon, title, text in [('book', 'plane', 'Book Travel', 'Transport, hotel & rooms'),
                                    ('view', 'search', 'View Booking', 'Search by ID & print voucher'),
                                    ('bye', 'exit', 'Exit', 'End this session')]:
        out += (f'<a class="tile" href="/?go={link}"><div class="ic">{ico(icon, 26)}</div>'
                f'<b>{title}</b><small>{h(text)}</small></a>')
    return out + '</div></div>'


# ---------- Step 1 ----------
def show_customer(booking):
    mobile = booking.get('mobile', '')
    digits = mobile[1:] if mobile.startswith('0') else ''
    shown = f'{digits[:4]} {digits[4:]}' if len(digits) > 4 else digits
    return (card('Customer details', "Please enter the traveller's information")
            + '<form method="post" autocomplete="off">'
            '<label class="fl" for="name">Full name</label>'
            f'<input class="fi" id="name" name="name" type="text" value="{h(booking.get("name"))}" autofocus>'
            '<label class="fl" for="mobile">Mobile number</label>'
            '<div class="phone"><span>+880</span>'
            f'<input class="fi" id="mobile" name="mobile" type="text" inputmode="numeric" value="{h(shown)}" placeholder="1712 345678"></div>'
            '<label class="fl" for="email">Email</label>'
            f'<input class="fi" id="email" name="email" type="text" value="{h(booking.get("email"))}" placeholder="name@gmail.com">'
            '<label class="fl" for="address">Address</label>'
            f'<input class="fi last" id="address" name="address" type="text" value="{h(booking.get("address"))}">'
            f'<button class="btn ir">Next {ico("arrow-right", 16)}</button>'
            '</form></div>' + CUSTOMER_JS)


# ---------- Step 2 ----------
def trip_title(icon, title, hint):
    return f'<div class="ttl"><div class="ic">{ico(icon, 20)}</div><div><b>{h(title)}</b><span>{h(hint)}</span></div></div>'


def counter_row(title, help_text, name, element_id, value, low, high):
    return (f'<div class="crow"><div><b>{h(title)}</b><span id="info-{element_id}">{h(help_text)}</span></div>'
            f'<div class="counter" id="{element_id}" data-min="{low}" data-max="{high}">'
            f'<button type="button" class="cm" aria-label="Less">{ico("minus", 16)}</button>'
            f'<span class="cv">{int(value)}</span>'
            f'<button type="button" class="cp" aria-label="More">{ico("plus", 16)}</button>'
            f'<input type="hidden" name="{name}" value="{int(value)}"></div></div>')


def show_trip(db, booking):
    today = today_bd()
    travel_date = max(booking.get('date') or today, today)
    dest = booking.get('dest') or ''
    vehicle = booking.get('vehicle') or ''
    seats = max(1, booking.get('seats', 1))
    rooms = booking.get('rooms', {})
    t = date.fromisoformat(today)
    try:
        max_date = t.replace(year=t.year + 2)
    except ValueError:                       # 29 February
        max_date = date(t.year + 2, 3, 1)

    out = (card('Trip details', 'Choose where and when you travel, how you get there, and where you stay')
           + '<form method="post" id="tripform" autocomplete="off">'
           + trip_title('pin', 'Destination and date', 'Where do you want to go, and on which day?')
           + '<div class="pair"><div><label class="fl" for="dest">Destination</label><select class="fi" id="dest" name="dest">'
           '<option value="">Select destination</option>')
    for d in get_destinations(db):
        out += f'<option value="{h(d)}"{" selected" if d == dest else ""}>{h(d)}</option>'
    out += ('</select></div><div><label class="fl" for="date">Travel date</label>'
            f'<input class="fi" id="date" name="date" type="date" value="{h(travel_date)}" min="{today}" max="{max_date}"></div></div>'
            '<p class="status" id="status">&nbsp;</p><hr>'
            + trip_title('bus', 'Transport', 'Pick a vehicle and the number of seats')
            + f'<input type="hidden" name="vehicle" id="vehicle" value="{h(vehicle)}"><div class="vtiles">')

    icons = {'Bus': 'bus', 'Train': 'train', 'Plane': 'airplane'}
    for v in VEHICLES:
        first = ' id="vtile-first"' if v == VEHICLES[0] else ''
        out += (f'<button type="button"{first} class="vtile{" sel" if v == vehicle else ""}" data-v="{v}">'
                f'<span class="vic">{ico(icons[v], 20)}</span>'
                f'<span class="tick">{ico("tick", 12)}</span>'
                f'<b>{v}</b><small>{VEHICLE_PRICE[v]} BDT / seat</small><em></em></button>')
    out += ('</div>'
            + counter_row('Number of seats', '7 or more seats get 10% off the transport cost', 'seats', 'seats', seats, 1, 50)
            + '<hr>'
            + trip_title('hotel', 'Hotel and rooms', 'Choose a hotel, then how many rooms of each type')
            + '<label class="fl" for="hotel">Hotel</label><select class="fi gap" id="hotel" name="hotel"><option value="0">Select hotel</option></select>')
    for room_type in ROOM_TYPES:
        key = room_type.lower()
        out += counter_row(f'{room_type} room', f'{ROOM_PRICE[room_type]} BDT per room',
                           'room_' + key, 'room-' + key, rooms.get(room_type, 0), 0, 20)
    out += ('<div class="est"><div><b>Estimated total</b><span id="totalnote">&nbsp;</span></div><strong id="total">0 BDT</strong></div>'
            f'<div class="btnrow"><button class="btn ir" name="act" value="next">Next {ico("arrow-right", 16)}</button>'
            f'<button class="btn light" name="act" value="back" formnovalidate>{ico("arrow-left", 16)}Back</button></div>'
            '</form></div>')

    config = {'hotels': get_hotel_map(db), 'hotel': booking.get('hotel_id', 0),
              'vehicles': VEHICLES, 'vprice': VEHICLE_PRICE,
              'rooms': ROOM_TYPES, 'rprice': ROOM_PRICE}
    return out + f'<script>var TRIP = {script_json(config)};</script>' + TRIP_JS


# ---------- Step 3 ----------
def summary_rows(rows, highlight_last=False):
    out = '<div class="rows">'
    for i, (label, value) in enumerate(rows):
        cls = ' class="hl"' if highlight_last and i == len(rows) - 1 else ''
        out += f'<div{cls}><span>{h(label)}</span><b>{h(value)}</b></div>'
    return out + '</div>'


def show_confirm(booking):
    transport, discount, room_cost, total = calc_cost(booking['seats'], booking['vehicle'], booking['rooms'])
    out = '<div class="alert ok">You got a 10% discount on transport!</div>' if discount else ''
    out += (card('Confirmation', 'Please check your booking. Press Edit to change something.')
            + '<form method="post">'
            '<div class="sh"><b>Customer details</b><button class="btn sm light" name="act" value="edit_customer">Edit</button></div>'
            + summary_rows([('Name', booking['name']), ('Mobile', booking['mobile']),
                            ('Email', booking['email']), ('Address', booking['address'])])
            + '<div class="sh"><b>Trip details</b><button class="btn sm light" name="act" value="edit_trip">Edit</button></div>'
            + summary_rows([('Travel date', dmy(booking['date'])), ('Destination', booking['dest']),
                            ('Vehicle', booking['vehicle']), ('Seats', booking['seats']),
                            ('Hotel', booking['hotel']), ('Rooms', rooms_text(booking['rooms']))])
            + '<div class="sh"><b>Price</b></div>'
            + summary_rows([('Transport cost', f'{transport - discount} BDT'),
                            ('Room cost', f'{room_cost} BDT'),
                            ('Total price', f'{total} BDT')], True))
    return out + f'<button class="btn" name="act" value="confirm">{ico("check", 16)}Confirm booking</button></form></div>'


# ---------- End pages ----------
def show_done(db):
    booking_id = session.get('bid', '')
    return (f'<div class="alert ok">Travel booked successfully! Your Booking ID is <b>{h(booking_id)}</b></div>'
            + (show_receipt(db, booking_id) or '')
            + f'<div class="acts noprint">{PRINT_BUTTON}<a class="btn light" href="/?go=menu">Back to dashboard</a></div>')


def show_result(flash):
    message = f'<div class="alert {flash[0]}">{h(flash[1])}</div>' if flash else ''
    return MIDDLE + message + '<a class="btn" href="/?go=menu">Back to dashboard</a></div>'


def show_view_form():
    return ('<div class="card"><h3>View Booking by ID</h3>'
            '<p class="hint">Search a booking to see and print its details</p>'
            + ask('Enter Booking ID to search:', 'Example: BK12345') + '</div>')


def show_details(db):
    receipt = show_receipt(db, session.get('show', ''))
    if receipt is None:
        return MIDDLE + '<div class="alert err">Booking ID not found!</div></div>'
    return (MIDDLE + receipt + f'<div class="acts noprint">{PRINT_BUTTON}'
            '<a class="btn light" href="/?go=view">Search another</a>'
            '<a class="btn light" href="/?go=menu">Dashboard</a></div></div>')


def show_bye():
    return ('<div class="card" style="text-align:center;padding:28px 26px;margin-top:auto;margin-bottom:auto">'
            '<h3 style="font-size:24px;margin-bottom:8px">Thank you for using Travel Agency.</h3>'
            '<p class="bye">Goodbye! Have a safe and happy journey.</p>'
            '<div class="acts" style="justify-content:center;margin-top:18px">'
            '<a class="btn" href="/?go=menu">Start again</a></div></div>')
