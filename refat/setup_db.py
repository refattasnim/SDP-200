# setup_db.py - run ONCE: creates the database, the tables and the hotel data.
import os

import pymysql

import config

folder = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(folder, '..', 'sadika', 'schema_for_hosting.sql'), encoding='utf-8') as f:
    # remove "--" comments, then split the file into single statements
    sql = '\n'.join(line.split('--')[0] for line in f)

db = config.connect(with_database=False)
with db.cursor() as cur:
    cur.execute(f'CREATE DATABASE IF NOT EXISTS `{config.DB_NAME}`')
    cur.execute(f'USE `{config.DB_NAME}`')
    for statement in sql.split(';'):
        if not statement.strip():
            continue
        try:
            cur.execute(statement)
        except pymysql.MySQLError as e:
            if e.args[0] != 1061:       # 1061 = index already exists
                raise
    cur.execute('SELECT COUNT(*) AS total FROM hotels')
    print('Database ready on', config.DB_HOST, '- hotels:', cur.fetchone()['total'])
db.close()
