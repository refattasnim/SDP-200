# app.py - starts the application and decides which page to show
# Run:  python app.py   then open http://localhost:5000
import os
import secrets
import sys

import pymysql
from flask import Flask, g, jsonify, redirect, request, session

# The code is split into one folder per member, so tell Python where to look
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for member in ('refat', 'sadika', 'sayem', 'adnan', 'jahid'):
    sys.path.append(os.path.join(ROOT, member))

import config
from functions import availability, get_destinations, parse_date
from layout import footer_html, h, header_html
from steps import guard_step, handle_post
from views import show_page

app = Flask(__name__, static_folder=os.path.join(ROOT, 'sayem', 'static'))
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.json.sort_keys = False      # keep the room order Single, Double, Family in the session


@app.teardown_appcontext
def close_db(_error):
    """Close the database connection after every request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


@app.route('/', methods=['GET', 'POST'])
def index():
    """The single page address: live availability, menu links and form steps."""
    try:
        db = g.db = config.connect()
    except pymysql.MySQLError as e:
        return (header_html('Database error', 'dash', 'Travel Agency Booking System')
                + f'<div class="alert err">Database error: {h(e)}</div>'
                + '<p class="hint">Check the database settings in .env (or MySQL in XAMPP) and run setup_db.py once.</p>'
                + '<a class="btn" href="/?go=menu">Try again</a>'
                + footer_html()), 500

    # PART 1 - AJAX: live seats / rooms for the Trip page
    if request.args.get('ajax') == 'avail':
        try:
            travel_date = parse_date(request.args.get('date', ''))
            dest = request.args.get('dest', '')
            if travel_date is None or dest not in get_destinations(db):
                return jsonify(error='Invalid date or destination'), 400
            hotel = request.args.get('hotel', 0, type=int)
            return jsonify(availability(db, travel_date, dest, hotel))
        except pymysql.MySQLError as e:
            return jsonify(error=str(e)), 500

    # PART 2 - Menu links: each one starts a fresh flow
    if 'go' in request.args:
        pages = {'book': 'customer', 'view': 'view', 'bye': 'bye'}
        session['b'] = {}
        session.pop('from_summary', None)
        session['step'] = pages.get(request.args['go'], 'menu')
        return redirect('/')

    # PART 3 - Normal page load
    booking = session.setdefault('b', {})
    step = session.get('step', 'menu')
    session.modified = True     # we change the dictionary inside the session

    if request.method == 'POST':
        handle_post(db, booking, step)      # always ends with a redirect
    guard_step(booking, step)
    return show_page(db, booking, step)


if __name__ == '__main__':
    app.run(port=5000)
