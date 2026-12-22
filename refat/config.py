# config.py - database settings + database connection
# Settings are read from the ".env" file in this folder (online database).
# Without a .env file the local XAMPP database is used.
import os

import certifi
import pymysql

# Read every KEY=value line of .env into the environment
ENV_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
if os.path.exists(ENV_FILE):
    with open(ENV_FILE, encoding='utf-8-sig') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"\''))

DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_PORT = int(os.environ.get('DB_PORT', '3306'))
DB_NAME = os.environ.get('DB_NAME', 'travel_agency')
DB_USER = os.environ.get('DB_USER', 'root')
DB_PASS = os.environ.get('DB_PASS', '')
# Aiven: put the downloaded ca.pem in this folder and set DB_SSL_CA=ca.pem
DB_SSL_CA = os.environ.get('DB_SSL_CA', '')
if DB_SSL_CA:
    DB_SSL_CA = os.path.join(os.path.dirname(ENV_FILE), DB_SSL_CA)
IS_ONLINE = DB_HOST not in ('localhost', '127.0.0.1')


def connect(with_database=True):
    """Open a new database connection."""
    options = dict(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASS,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,   # row['name']
        autocommit=True,
        init_command="SET time_zone = '+06:00'",  # Bangladesh time
    )
    if with_database:
        options['database'] = DB_NAME
    if IS_ONLINE:
        # Online databases need an encrypted (TLS) connection
        options.update(ssl_ca=DB_SSL_CA or certifi.where(), ssl_verify_cert=True, ssl_verify_identity=True)
        # READ-COMMITTED: after waiting for a lock, see other people's new bookings
        options['init_command'] += ", SESSION transaction_isolation = 'READ-COMMITTED'"
    return pymysql.connect(**options)


def query(db, sql, params=None):
    """Run a prepared-style query (%s = ?) and return all rows."""
    with db.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()
