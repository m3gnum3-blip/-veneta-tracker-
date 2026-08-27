from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import json
import os
from datetime import datetime, timedelta
import random
import secrets
from functools import wraps

app = Flask(__name__, static_folder='.')
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))
CORS(app, supports_credentials=True)

DATABASE = 'veneta.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS surveillance_data;
        DROP TABLE IF EXISTS regions;
        DROP TABLE IF EXISTS reports;
        DROP TABLE IF EXISTS risk_history;

        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'analyst',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE regions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            latitude REAL,
            longitude REAL,
            population INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE surveillance_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER,
            disease TEXT NOT NULL,
            risk_level TEXT CHECK(risk_level IN ('high','medium','low')),
            rainfall_mm REAL,
            temperature_c REAL,
            urban_density TEXT,
            humidity_percent REAL,
            vegetation_index REAL,
            elevation_m REAL,
            risk_score REAL,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (region_id) REFERENCES regions(id),
            FOREIGN KEY (created_by) REFERENCES users(id)
        );

        CREATE TABLE reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            report_type TEXT,
            status TEXT CHECK(status IN ('critical','review','complete')),
            content TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        );

        CREATE TABLE risk_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT,
            predicted_risk REAL,
            actual_cases REAL,
            accuracy REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    admin_hash = generate_password_hash('admin123')
    conn.execute("INSERT INTO users (username, email, password_hash, role) VALUES (?,?,?,?)",
                 ('admin', 'admin@veneta.org', admin_hash, 'admin'))

    analyst_hash = generate_password_hash('demo123')
    conn.execute("INSERT INTO users (username, email, password_hash, role) VALUES (?,?,?,?)",
                 ('analyst1', 'analyst@veneta.org', analyst_hash, 'analyst'))

    regions = [
        ('Mombasa Central', -4.0435, 39.6682, 1200000),
        ('Kisumu East', -0.0917, 34.7680, 500000),
        ('Nairobi South', -1.2921, 36.8219, 4500000),
        ('Malindi Coast', -3.2173, 40.1169, 200000),
        ('Eldoret West', 0.5143, 35.2698, 350000),
        ('Nakuru North', -0.3031, 36.0800, 400000),
        ('Lamu Island', -2.2717, 40.9020, 25000),
        ('Machakos', -1.5177, 37.2634, 150000),
        ('Kilifi North', -3.6305, 39.8499, 180000),
        ('Garissa Central', -0.4532, 39.6460, 120000),
    ]
    conn.executemany('INSERT INTO regions (name, latitude, longitude, population) VALUES (?,?,?,?)', regions)

    diseases = ['Dengue', 'Malaria', 'Zika', 'Chikungunya', 'Yellow fever']
    densities = ['Very high', 'High', 'Medium', 'Low']

    for i in range(50):
        region_id = random.randint(1, 10)
        disease = random.choice(diseases)
        rainfall = round(random.uniform(50, 300), 1)
        temp = round(random.uniform(22, 35), 1)
        humidity = round(random.uniform(40, 95), 1)
        veg = round(random.uniform(0.2, 0.9), 2)
        elev = round(random.uniform(0, 2500), 0)

        risk_score = min(100, (rainfall/3) + (temp-20)*3 + (humidity/5) + (1-veg)*20 - (elev/100))
        if risk_score > 70: risk_level = 'high'
        elif risk_score > 45: risk_level = 'medium'
        else: risk_level = 'low'

        days_ago = random.randint(0, 30)
        created = (datetime.now() - timedelta(days=days_ago, hours=random.randint(0,23))).strftime('%Y-%m-%d %H:%M:%S')

        conn.execute("""
            INSERT INTO surveillance_data 
            (region_id, disease, risk_level, rainfall_mm, temperature_c, urban_density, 
             humidity_percent, vegetation_index, elevation_m, risk_score, created_by, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (region_id, disease, risk_level, rainfall, temp, random.choice(densities),
              humidity, veg, elev, round(risk_score,1), 1, created))

    reports = [
        ('Q3 Dengue outbreak analysis', 'Outbreak', 'critical', 'Detailed analysis of dengue outbreak patterns in coastal regions.', 1),
        ('Coastal malaria risk assessment', 'Risk map', 'review', 'Comprehensive risk mapping for malaria in coastal counties.', 2),
        ('Urban density correlation study', 'Research', 'complete', 'Statistical analysis of urban density vs vector breeding rates.', 1),
        ('Rainfall prediction model v2.1', 'Model', 'complete', 'Updated rainfall prediction using XGBoost with 94.2% accuracy.', 1),
        ('Temperature anomaly alert Q3', 'Alert', 'critical', 'Unusual temperature patterns detected in 5 regions.', 2),
    ]
    conn.executemany('INSERT INTO reports (title, report_type, status, content, created_by) VALUES (?,?,?,?,?)', reports)

    months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
    for i, month in enumerate(months):
        pred = 45 + i*3 + random.randint(-5, 5)
        actual = pred + random.randint(-8, 8)
        acc = round(100 - abs(pred-actual)/pred*100, 1)
        conn.execute('INSERT INTO risk_history (month, predicted_risk, actual_cases, accuracy) VALUES (?,?,?,?)',
                     (month, pred, actual, acc))

    conn.commit()
    conn.close()

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')

    if not username or not email or not password:
        return jsonify({'error': 'All fields are required'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400

    conn = get_db()
    existing = conn.execute('SELECT id FROM users WHERE username=? OR email=?', (username, email)).fetchone()
    if existing:
        conn.close()
        return jsonify({'error': 'Username or email already exists'}), 409

    password_hash = generate_password_hash(password)
    cur = conn.execute(
        'INSERT INTO users (username, email, password_hash) VALUES (?,?,?)',
        (username, email, password_hash)
    )
    user_id = cur.lastrowid
    conn.commit()
    conn.close()

    session['user_id'] = user_id
    session['username'] = username
    return jsonify({'message': 'Account created', 'username': username}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')

    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
    conn.close()

    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'error': 'Invalid username or password'}), 401

    session['user_id'] = user['id']
    session['username'] = user['username']
    session['role'] = user['role']
    return jsonify({'message': 'Login successful', 'username': user['username'], 'role': user['role']})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out'})

@app.route('/api/me', methods=['GET'])
def get_me():
    if 'user_id' not in session:
        return jsonify({'logged_in': False}), 200
    return jsonify({
        'logged_in': True,
        'user_id': session['user_id'],
        'username': session.get('username'),
        'role': session.get('role', 'analyst')
    })

@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    conn = get_db()
    high = conn.execute("SELECT COUNT(*) as c FROM surveillance_data WHERE risk_level='high'").fetchone()['c']
    medium = conn.execute("SELECT COUNT(*) as c FROM surveillance_data WHERE risk_level='medium'").fetchone()['c']
    low = conn.execute("SELECT COUNT(*) as c FROM surveillance_data WHERE risk_level='low'").fetchone()['c']
    total = conn.execute("SELECT COUNT(DISTINCT region_id) as c FROM surveillance_data").fetchone()['c']
    avg_acc = conn.execute("SELECT AVG(accuracy) as a FROM risk_history").fetchone()['a']
    conn.close()
    return jsonify({
        'high_risk': high,
        'medium_risk': medium,
        'low_risk': low,
        'monitored': total * 15 + 6,
        'accuracy': round(avg_acc or 94.2, 1)
    })

@app.route('/api/data', methods=['GET'])
@login_required
def get_data():
    conn = get_db()
    rows = conn.execute("""
        SELECT s.*, r.name as region_name, r.latitude, r.longitude, u.username as creator
        FROM surveillance_data s
        JOIN regions r ON s.region_id = r.id
        LEFT JOIN users u ON s.created_by = u.id
        ORDER BY s.created_at DESC
        LIMIT 100
    """).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/data', methods=['POST'])
@login_required
def add_data():
    data = request.get_json()
    conn = get_db()

    region = conn.execute('SELECT id FROM regions WHERE name=?', (data.get('region'),)).fetchone()
    if region:
        region_id = region['id']
    else:
        cur = conn.execute('INSERT INTO regions (name, latitude, longitude) VALUES (?,?,?)',
                           (data.get('region'), data.get('lat', 0), data.get('lng', 0)))
        region_id = cur.lastrowid

    rainfall = float(data.get('rainfall', 0))
    temp = float(data.get('temperature', 0))
    humidity = float(data.get('humidity', 70))
    veg = float(data.get('vegetation', 0.5))
    elev = float(data.get('elevation', 500))

    risk_score = min(100, (rainfall/3) + (temp-20)*3 + (humidity/5) + (1-veg)*20 - (elev/100))
    if risk_score > 70: risk_level = 'high'
    elif risk_score > 45: risk_level = 'medium'
    else: risk_level = 'low'

    cur = conn.execute("""
        INSERT INTO surveillance_data 
        (region_id, disease, risk_level, rainfall_mm, temperature_c, urban_density,
         humidity_percent, vegetation_index, elevation_m, risk_score, created_by)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
    """, (region_id, data.get('disease'), risk_level, rainfall, temp,
          data.get('density', 'Medium'), humidity, veg, elev, round(risk_score,1), session['user_id']))

    new_id = cur.lastrowid
    conn.commit()

    row = conn.execute("""
        SELECT s.*, r.name as region_name, r.latitude, r.longitude
        FROM surveillance_data s
        JOIN regions r ON s.region_id = r.id
        WHERE s.id = ?
    """, (new_id,)).fetchone()
    conn.close()
    return jsonify(dict(row)), 201

@app.route('/api/charts', methods=['GET'])
@login_required
def get_charts():
    conn = get_db()
    history = conn.execute('SELECT month, predicted_risk, actual_cases FROM risk_history ORDER BY id').fetchall()
    dist = conn.execute("SELECT risk_level, COUNT(*) as count FROM surveillance_data GROUP BY risk_level").fetchall()
    features = conn.execute("""
        SELECT 
            AVG(rainfall_mm) as avg_rain,
            AVG(temperature_c) as avg_temp,
            AVG(humidity_percent) as avg_hum,
            AVG(vegetation_index) as avg_veg,
            AVG(elevation_m) as avg_elev
        FROM surveillance_data
    """).fetchone()
    conn.close()

    return jsonify({
        'line_chart': {
            'labels': [h['month'] for h in history],
            'predicted': [h['predicted_risk'] for h in history],
            'actual': [h['actual_cases'] for h in history]
        },
        'bar_chart': {
            'labels': [d['risk_level'].capitalize() for d in dist],
            'values': [d['count'] for d in dist]
        },
        'feature_importance': {
            'labels': ['Rainfall', 'Temperature', 'Humidity', 'Vegetation', 'Elevation'],
            'values': [
                round(features['avg_rain'] / 3, 1),
                round(features['avg_temp'] * 2, 1),
                round(features['avg_hum'] / 3, 1),
                round((1 - features['avg_veg']) * 30, 1),
                round(features['avg_elev'] / 100, 1)
            ]
        }
    })

@app.route('/api/reports', methods=['GET'])
@login_required
def get_reports():
    conn = get_db()
    rows = conn.execute("""
        SELECT r.*, u.username as creator_name 
        FROM reports r 
        LEFT JOIN users u ON r.created_by = u.id
        ORDER BY r.created_at DESC
    """).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/regions', methods=['GET'])
@login_required
def get_regions():
    conn = get_db()
    rows = conn.execute('SELECT * FROM regions').fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/map-points', methods=['GET'])
@login_required
def get_map_points():
    conn = get_db()
    rows = conn.execute("""
        SELECT r.name, r.latitude, r.longitude, s.risk_level, s.risk_score, s.disease
        FROM regions r
        JOIN surveillance_data s ON r.id = s.region_id
        WHERE s.created_at = (
            SELECT MAX(created_at) FROM surveillance_data WHERE region_id = r.id
        )
    """).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

@app.route('/api/export', methods=['GET'])
@login_required
def export_csv():
    conn = get_db()
    rows = conn.execute("""
        SELECT s.*, r.name as region_name, u.username as creator
        FROM surveillance_data s
        JOIN regions r ON s.region_id = r.id
        LEFT JOIN users u ON s.created_by = u.id
        ORDER BY s.created_at DESC
    """).fetchall()
    conn.close()

    import csv
    import io
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID','Region','Disease','Risk Level','Risk Score','Rainfall (mm)',
                     'Temperature (C)','Humidity (%)','Vegetation','Elevation (m)',
                     'Urban Density','Creator','Created At'])
    for row in rows:
        writer.writerow([
            row['id'], row['region_name'], row['disease'], row['risk_level'],
            row['risk_score'], row['rainfall_mm'], row['temperature_c'],
            row['humidity_percent'], row['vegetation_index'], row['elevation_m'],
            row['urban_density'], row['creator'], row['created_at']
        ])

    from flask import Response
    return Response(output.getvalue(), mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment; filename=veneta-data.csv'})

if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
