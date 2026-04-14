import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_cors import CORS
from config import Config
import mysql.connector
from datetime import datetime, date
import bcrypt
import sqlite3
import firebase_admin
from firebase_admin import credentials, firestore

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = app.config['SECRET_KEY']
CORS(app)

def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DATABASE'],
            port=app.config['MYSQL_PORT'],
            connect_timeout=2
        )
        return conn, "mysql"
    except mysql.connector.Error:
        if app.config.get('USE_SQLITE_FALLBACK'):
            conn = sqlite3.connect(app.config['SQLITE_DB'])
            conn.row_factory = sqlite3.Row
            return conn, "sqlite"
        raise

# Initialize Firebase Admin
try:
    if not firebase_admin._apps:
        cred_path_or_json = app.config['FIREBASE_SERVICE_ACCOUNT']
        
        if cred_path_or_json.startswith('{'):
            # It's a JSON string
            import json
            cred_dict = json.loads(cred_path_or_json)
            cred = credentials.Certificate(cred_dict)
            firebase_admin.initialize_app(cred)
        elif os.path.exists(cred_path_or_json):
            # It's a file path
            cred = credentials.Certificate(cred_path_or_json)
            firebase_admin.initialize_app(cred)
        else:
            # Fallback to default or project ID
            firebase_admin.initialize_app(options={
                'projectId': app.config['FIREBASE_PROJECT_ID'],
            })
    firebase_db = firestore.client()
    firebase_enabled = True
except Exception as e:
    print(f"Firebase initialization failed: {e}")
    firebase_enabled = False
    firebase_db = None

def get_db_cursor(conn, type, dictionary=True):
    if type == "mysql":
        return conn.cursor(dictionary=dictionary)
    else:
        return conn.cursor()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        role = request.form.get('role', 'patient')

        hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

        try:
            conn, db_type = get_db_connection()
            cursor = get_db_cursor(conn, db_type)
            query = "INSERT INTO users (name, email, phone, password, role) VALUES (%s, %s, %s, %s, %s)"
            if db_type == "sqlite": query = query.replace("%s", "?")
            cursor.execute(query, (name, email, phone, hashed_pw, role))
            conn.commit()
            
            # Sync to Firebase if enabled
            if firebase_enabled:
                try:
                    firebase_db.collection('users').add({
                        'name': name,
                        'email': email,
                        'phone': phone,
                        'role': role,
                        'created_at': datetime.now()
                    })
                except Exception as fe:
                    print(f"Firestore sync error: {fe}")

            cursor.close()
            conn.close()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as err:
            flash(f'Error: {err}', 'danger')
            return redirect(url_for('register'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        conn, db_type = get_db_connection()
        cursor = get_db_cursor(conn, db_type)
        query = "SELECT * FROM users WHERE email = %s"
        if db_type == "sqlite": query = query.replace("%s", "?")
        cursor.execute(query, (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            flash('Login successful!', 'success')
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/hospitals')
def hospitals():
    spec = request.args.get('specialization', '')
    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)
    
    if spec:
        query = """
            SELECT DISTINCT h.* FROM hospitals h 
            JOIN doctors d ON h.id = d.hospital_id 
            WHERE d.specialization = %s
        """
        if db_type == "sqlite": query = query.replace("%s", "?")
        cursor.execute(query, (spec,))
    else:
        cursor.execute("SELECT * FROM hospitals")
    
    hospitals_list = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('hospitals.html', hospitals=hospitals_list)

@app.route('/hospital/<int:hospital_id>/doctors')
def hospital_doctors(hospital_id):
    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)
    
    query = "SELECT * FROM hospitals WHERE id = %s"
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (hospital_id,))
    hospital = cursor.fetchone()
    
    query = "SELECT * FROM doctors WHERE hospital_id = %s"
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (hospital_id,))
    doctors_list = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('doctors.html', hospital=hospital, doctors=doctors_list)

@app.route('/book/<int:doctor_id>', methods=['GET', 'POST'])
def book_appointment(doctor_id):
    if 'user_id' not in session:
        flash('Please login to book an appointment', 'warning')
        return redirect(url_for('login'))

    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)

    if request.method == 'POST':
        appt_date = request.form.get('date')
        time_slot = request.form.get('time_slot')
        user_id = session['user_id']

        try:
            query = "INSERT INTO appointments (user_id, doctor_id, appointment_date, time_slot) VALUES (%s, %s, %s, %s)"
            if db_type == "sqlite": query = query.replace("%s", "?")
            cursor.execute(query, (user_id, doctor_id, appt_date, time_slot))
            conn.commit()
            flash('Appointment booked successfully!', 'success')
            return redirect(url_for('dashboard'))
        except Exception as err:
            flash(f'Error: {err}', 'danger')
        finally:
            cursor.close()
            conn.close()
            # Need to reconnect for the GET part if POST failed but we didn't redirect
            conn, db_type = get_db_connection()
            cursor = get_db_cursor(conn, db_type)

    query = """
        SELECT d.*, h.name as hospital_name 
        FROM doctors d 
        JOIN hospitals h ON d.hospital_id = h.id 
        WHERE d.id = %s
    """
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (doctor_id,))
    doctor = cursor.fetchone()
    hospital = {'name': doctor['hospital_name']} if doctor else {'name': 'Unknown Hospital'}
    
    cursor.close()
    conn.close()
    
    return render_template('booking.html', doctor=doctor, hospital=hospital, min_date=date.today().strftime('%Y-%m-%d'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)
    
    # Get user info
    query = "SELECT * FROM users WHERE id = %s"
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (user_id,))
    user = cursor.fetchone()
    
    # Get appointments
    query = """
        SELECT a.*, d.name as doctor_name, h.name as hospital_name 
        FROM appointments a 
        JOIN doctors d ON a.doctor_id = d.id 
        JOIN hospitals h ON d.hospital_id = h.id 
        WHERE a.user_id = %s 
        ORDER BY a.appointment_date DESC, a.time_slot DESC
    """
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (user_id,))
    appointments_list = cursor.fetchall()
    
    # Stats
    stats = {
        'active': sum(1 for a in appointments_list if a['status'] in ['pending', 'approved']),
        'total': len(appointments_list),
        'past': sum(1 for a in appointments_list if a['status'] == 'completed' or a['appointment_date'] < date.today())
    }
    
    cursor.close()
    conn.close()
    return render_template('user_dashboard.html', user=user, appointments=appointments_list, stats=stats)

@app.route('/admin-dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Unauthorized access', 'danger')
        return redirect(url_for('login'))
    
    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)
    
    # Get all hospitals for the doctor modal
    cursor.execute("SELECT * FROM hospitals")
    hospitals = cursor.fetchall()
    
    # Get pending appointments
    query = """
        SELECT a.*, d.name as doctor_name, h.name as hospital_name, u.name as user_name 
        FROM appointments a 
        JOIN doctors d ON a.doctor_id = d.id 
        JOIN hospitals h ON d.hospital_id = h.id 
        JOIN users u ON a.user_id = u.id 
        WHERE a.status = 'pending'
        ORDER BY a.appointment_date DESC
    """
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query)
    pending = cursor.fetchall()
    
    # Stats
    cursor.execute("SELECT COUNT(*) as count FROM hospitals")
    row = cursor.fetchone()
    h_count = row['count'] if row else 0
    
    cursor.execute("SELECT COUNT(*) as count FROM doctors")
    row = cursor.fetchone()
    d_count = row['count'] if row else 0
    
    cursor.execute("SELECT COUNT(*) as count FROM appointments")
    row = cursor.fetchone()
    a_count = row['count'] if row else 0
    
    stats = {
        'hospitals': h_count,
        'doctors': d_count,
        'bookings': a_count
    }
    
    cursor.close()
    conn.close()
    return render_template('admin_dashboard.html', pending_appointments=pending, stats=stats, hospitals=hospitals)

@app.route('/admin/add-hospital', methods=['POST'])
def add_hospital():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    name = request.form.get('name')
    address = request.form.get('address')
    rating = request.form.get('rating')
    
    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)
    query = "INSERT INTO hospitals (name, address, rating) VALUES (%s, %s, %s)"
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (name, address, rating))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Hospital added successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add-doctor', methods=['POST'])
def add_doctor():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    name = request.form.get('name')
    spec = request.form.get('specialization')
    h_id = request.form.get('hospital_id')
    bio = request.form.get('bio')
    
    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)
    query = "INSERT INTO doctors (name, specialization, hospital_id, bio) VALUES (%s, %s, %s, %s)"
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (name, spec, h_id, bio))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Doctor added successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/approve-appointment/<int:appt_id>', methods=['POST'])
def approve_appointment(appt_id):
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)
    query = "UPDATE appointments SET status = 'approved' WHERE id = %s"
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (appt_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Appointment approved!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/cancel-appointment/<int:appt_id>', methods=['POST'])
def cancel_appointment(appt_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn, db_type = get_db_connection()
    cursor = get_db_cursor(conn, db_type)
    query = "UPDATE appointments SET status = 'cancelled' WHERE id = %s AND user_id = %s"
    if db_type == "sqlite": query = query.replace("%s", "?")
    cursor.execute(query, (appt_id, session['user_id']))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Appointment cancelled.', 'info')
    return redirect(url_for('dashboard'))

@app.route('/db-explorer')
def db_explorer():
    try:
        conn, db_type = get_db_connection()
        cursor = get_db_cursor(conn, db_type)
        
        tables = []
        if db_type == "mysql":
            cursor.execute("SHOW TABLES")
            tables = [list(row.values())[0] for row in cursor.fetchall()]
        else:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row['name'] for row in cursor.fetchall() if row['name'] != 'sqlite_sequence']

        db_data = {}
        for table in tables:
            cursor.execute(f"SELECT * FROM {table} LIMIT 50")
            db_data[table] = cursor.fetchall()

        cursor.close()
        conn.close()
        return render_template('db_explorer.html', db_data=db_data, db_type=db_type)
    except Exception as e:
        return f"Database Error: {e}"

@app.route('/admin/sync-to-firebase')
def sync_to_firebase():
    if not firebase_enabled:
        return "Firebase not enabled or configured.", 400
    
    try:
        conn, db_type = get_db_connection()
        cursor = get_db_cursor(conn, db_type)
        
        # Sync Hospitals
        cursor.execute("SELECT * FROM hospitals")
        hospitals = cursor.fetchall()
        for h in hospitals:
            h_data = dict(h) if db_type == "sqlite" else h
            firebase_db.collection('hospitals').document(str(h_data['id'])).set(h_data)
            
        # Sync Doctors
        cursor.execute("SELECT * FROM doctors")
        doctors = cursor.fetchall()
        for d in doctors:
            d_data = dict(d) if db_type == "sqlite" else d
            firebase_db.collection('doctors').document(str(d_data['id'])).set(d_data)
            
        cursor.close()
        conn.close()
        return "Data synced successfully to Firestore!", 200
    except Exception as e:
        return f"Sync failed: {e}", 500

# Vercel requires the app variable to be available at the top level
# The following is only for local development
if __name__ == '__main__':
    app.run(debug=True, port=5000)
