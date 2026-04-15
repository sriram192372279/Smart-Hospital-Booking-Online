import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_cors import CORS
from config import Config
from datetime import datetime, date
import bcrypt
import traceback

import firebase_admin
from firebase_admin import credentials, firestore

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = app.config['SECRET_KEY']
CORS(app)

# Initialize Firebase Admin
try:
    if not firebase_admin._apps:
        cred_path_or_json = app.config.get('FIREBASE_SERVICE_ACCOUNT', '')
        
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
                'projectId': app.config.get('FIREBASE_PROJECT_ID', 'sriram-project-1-aea78'),
            })
    firebase_db = firestore.client()
    firebase_enabled = True
except Exception as e:
    print(f"Firebase initialization failed: {e}")
    traceback.print_exc()
    firebase_enabled = False
    firebase_db = None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if not firebase_enabled:
        flash('Firebase is not configured properly.', 'danger')
        return redirect(url_for('index'))

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        role = request.form.get('role', 'patient')

        try:
            # Check if user already exists
            existing_user = list(firebase_db.collection('users').where('email', '==', email).limit(1).stream())
            if existing_user:
                flash('Email already registered!', 'danger')
                return redirect(url_for('register'))

            hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

            # Create new user document
            new_user_ref = firebase_db.collection('users').document()
            new_user_ref.set({
                'id': new_user_ref.id,
                'name': name,
                'email': email,
                'phone': phone,
                'password': hashed_pw,
                'role': role,
                'created_at': firestore.SERVER_TIMESTAMP
            })

            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as err:
            flash(f'Error: {err}', 'danger')
            return redirect(url_for('register'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if not firebase_enabled:
        flash('Firebase is not configured properly.', 'danger')
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        try:
            docs = list(firebase_db.collection('users').where('email', '==', email).limit(1).stream())
            
            if docs:
                user_doc = docs[0]
                user_data = user_doc.to_dict()
                
                if bcrypt.checkpw(password.encode('utf-8'), user_data.get('password', '').encode('utf-8')):
                    session['user_id'] = user_doc.id
                    session['user_name'] = user_data.get('name')
                    session['role'] = user_data.get('role')
                    flash('Login successful!', 'success')
                    if user_data.get('role') == 'admin':
                        return redirect(url_for('admin_dashboard'))
                    return redirect(url_for('dashboard'))
            
            flash('Invalid email or password', 'danger')
        except Exception as err:
            flash(f'Error logging in: {err}', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/hospitals')
def hospitals():
    if not firebase_enabled:
        return render_template('hospitals.html', hospitals=[])

    spec = request.args.get('specialization', '')
    
    try:
        if spec:
            # Need to get doctors with this specialization first, then their hospitals
            doctors_docs = list(firebase_db.collection('doctors').where('specialization', '==', spec).stream())
            hospital_ids = set([d.to_dict().get('hospital_id') for d in doctors_docs if d.to_dict().get('hospital_id')])
            
            hospitals_list = []
            for hid in hospital_ids:
                if not hid: continue
                h_doc = firebase_db.collection('hospitals').document(hid).get()
                if h_doc.exists:
                    h_data = h_doc.to_dict()
                    h_data['id'] = h_doc.id
                    hospitals_list.append(h_data)
        else:
            hospitals_docs = list(firebase_db.collection('hospitals').stream())
            hospitals_list = []
            for doc in hospitals_docs:
                h_data = doc.to_dict()
                h_data['id'] = doc.id
                hospitals_list.append(h_data)
                
        return render_template('hospitals.html', hospitals=hospitals_list)
    except Exception as e:
        print(f"Error fetching hospitals: {e}")
        return render_template('hospitals.html', hospitals=[])

@app.route('/hospital/<hospital_id>/doctors')
def hospital_doctors(hospital_id):
    if not firebase_enabled:
        return redirect(url_for('hospitals'))

    try:
        hospital_doc = firebase_db.collection('hospitals').document(hospital_id).get()
        if not hospital_doc.exists:
            flash('Hospital not found', 'danger')
            return redirect(url_for('hospitals'))
            
        hospital = hospital_doc.to_dict()
        hospital['id'] = hospital_doc.id
        
        doctors_docs = list(firebase_db.collection('doctors').where('hospital_id', '==', hospital_id).stream())
        doctors_list = []
        for doc in doctors_docs:
            d_data = doc.to_dict()
            d_data['id'] = doc.id
            doctors_list.append(d_data)
            
        return render_template('doctors.html', hospital=hospital, doctors=doctors_list)
    except Exception as e:
        flash(f'Error fetching doctors: {e}', 'danger')
        return redirect(url_for('hospitals'))

@app.route('/book/<doctor_id>', methods=['GET', 'POST'])
def book_appointment(doctor_id):
    if 'user_id' not in session:
        flash('Please login to book an appointment', 'warning')
        return redirect(url_for('login'))

    if not firebase_enabled:
        flash('Booking system unavailable', 'danger')
        return redirect(url_for('dashboard'))

    try:
        if request.method == 'POST':
            appt_date = request.form.get('date')
            time_slot = request.form.get('time_slot')
            user_id = session['user_id']

            new_appt_ref = firebase_db.collection('appointments').document()
            
            new_appt_ref.set({
                'id': new_appt_ref.id,
                'user_id': user_id,
                'doctor_id': doctor_id,
                'appointment_date': appt_date,
                'time_slot': time_slot,
                'status': 'pending',
                'created_at': firestore.SERVER_TIMESTAMP
            })
            
            flash('Appointment booked successfully!', 'success')
            return redirect(url_for('dashboard'))

        doctor_doc = firebase_db.collection('doctors').document(doctor_id).get()
        if not doctor_doc.exists:
            flash('Doctor not found', 'danger')
            return redirect(url_for('hospitals'))
            
        doctor = doctor_doc.to_dict()
        doctor['id'] = doctor_doc.id
        
        hospital_id = doctor.get('hospital_id')
        hospital = {'name': 'Unknown Hospital'}
        if hospital_id:
            h_doc = firebase_db.collection('hospitals').document(hospital_id).get()
            if h_doc.exists:
                hospital = h_doc.to_dict()

        return render_template('booking.html', doctor=doctor, hospital=hospital, min_date=date.today().strftime('%Y-%m-%d'))
    except Exception as err:
        flash(f'Error: {err}', 'danger')
        return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    if not firebase_enabled:
        return render_template('user_dashboard.html', user={}, appointments=[], stats={'active':0, 'total':0, 'past':0})
    
    user_id = session['user_id']
    
    try:
        user_doc = firebase_db.collection('users').document(user_id).get()
        if not user_doc.exists:
            session.clear()
            return redirect(url_for('login'))
        user = user_doc.to_dict()
        user['id'] = user_doc.id
        
        appointments_docs = list(firebase_db.collection('appointments').where('user_id', '==', user_id).stream())
        
        appointments_list = []
        for doc in appointments_docs:
            a_data = doc.to_dict()
            a_data['id'] = doc.id
            
            d_id = a_data.get('doctor_id')
            a_data['doctor_name'] = 'Unknown'
            a_data['hospital_name'] = 'Unknown'
            
            if d_id:
                d_doc = firebase_db.collection('doctors').document(d_id).get()
                if d_doc.exists:
                    d_data = d_doc.to_dict()
                    a_data['doctor_name'] = d_data.get('name', 'Unknown')
                    
                    h_id = d_data.get('hospital_id')
                    if h_id:
                        h_doc = firebase_db.collection('hospitals').document(h_id).get()
                        if h_doc.exists:
                            a_data['hospital_name'] = h_doc.to_dict().get('name', 'Unknown')
                            
            appointments_list.append(a_data)
            
        appointments_list.sort(key=lambda x: (x.get('appointment_date', ''), x.get('time_slot', '')), reverse=True)
        
        today_str = date.today().strftime('%Y-%m-%d')
        
        stats = {
            'active': sum(1 for a in appointments_list if a.get('status') in ['pending', 'approved'] and a.get('appointment_date', '') >= today_str),
            'total': len(appointments_list),
            'past': sum(1 for a in appointments_list if a.get('status') == 'completed' or a.get('appointment_date', '') < today_str)
        }
        
        return render_template('user_dashboard.html', user=user, appointments=appointments_list, stats=stats)
    except Exception as e:
        print(f"Dashboard error: {e}")
        return render_template('user_dashboard.html', user={}, appointments=[], stats={'active':0, 'total':0, 'past':0})

@app.route('/admin-dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Unauthorized access', 'danger')
        return redirect(url_for('login'))
        
    if not firebase_enabled:
        return render_template('admin_dashboard.html', pending_appointments=[], stats={'hospitals':0, 'doctors':0, 'bookings':0}, hospitals=[])
    
    try:
        hospitals_docs = list(firebase_db.collection('hospitals').stream())
        hospitals = []
        for doc in hospitals_docs:
            h = doc.to_dict()
            h['id'] = doc.id
            hospitals.append(h)
            
        pending_docs = list(firebase_db.collection('appointments').where('status', '==', 'pending').stream())
        pending = []
        for doc in pending_docs:
            a_data = doc.to_dict()
            a_data['id'] = doc.id
            
            d_id = a_data.get('doctor_id')
            u_id = a_data.get('user_id')
            
            a_data['doctor_name'] = 'Unknown'
            a_data['hospital_name'] = 'Unknown'
            a_data['user_name'] = 'Unknown'
            
            if u_id:
                u_doc = firebase_db.collection('users').document(u_id).get()
                if u_doc.exists:
                    a_data['user_name'] = u_doc.to_dict().get('name', 'Unknown')
                    
            if d_id:
                d_doc = firebase_db.collection('doctors').document(d_id).get()
                if d_doc.exists:
                    d_data = d_doc.to_dict()
                    a_data['doctor_name'] = d_data.get('name', 'Unknown')
                    
                    h_id = d_data.get('hospital_id')
                    if h_id:
                        h_doc = firebase_db.collection('hospitals').document(h_id).get()
                        if h_doc.exists:
                            a_data['hospital_name'] = h_doc.to_dict().get('name', 'Unknown')
                            
            pending.append(a_data)
            
        pending.sort(key=lambda x: str(x.get('appointment_date', '')), reverse=True)
        
        d_docs = list(firebase_db.collection('doctors').stream())
        a_docs = list(firebase_db.collection('appointments').stream())
        
        stats = {
            'hospitals': len(hospitals),
            'doctors': len(d_docs),
            'bookings': len(a_docs)
        }
        
        return render_template('admin_dashboard.html', pending_appointments=pending, stats=stats, hospitals=hospitals)
    except Exception as e:
        print(f"Admin dashboard error: {e}")
        return render_template('admin_dashboard.html', pending_appointments=[], stats={'hospitals':0, 'doctors':0, 'bookings':0}, hospitals=[])

@app.route('/admin/add-hospital', methods=['POST'])
def add_hospital():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    name = request.form.get('name')
    address = request.form.get('address')
    rating = request.form.get('rating')
    
    try:
        new_h_ref = firebase_db.collection('hospitals').document()
        new_h_ref.set({
            'id': new_h_ref.id,
            'name': name,
            'address': address,
            'rating': float(rating) if rating else 0.0,
            'created_at': firestore.SERVER_TIMESTAMP
        })
        flash('Hospital added successfully!', 'success')
    except Exception as e:
        flash(f'Error adding hospital: {e}', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add-doctor', methods=['POST'])
def add_doctor():
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    name = request.form.get('name')
    spec = request.form.get('specialization')
    h_id = request.form.get('hospital_id')
    bio = request.form.get('bio')
    
    try:
        new_d_ref = firebase_db.collection('doctors').document()
        new_d_ref.set({
            'id': new_d_ref.id,
            'name': name,
            'specialization': spec,
            'hospital_id': h_id,
            'bio': bio,
            'created_at': firestore.SERVER_TIMESTAMP
        })
        flash('Doctor added successfully!', 'success')
    except Exception as e:
        flash(f'Error adding doctor: {e}', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/approve-appointment/<appt_id>', methods=['POST'])
def approve_appointment(appt_id):
    if session.get('role') != 'admin': return redirect(url_for('login'))
    
    try:
        firebase_db.collection('appointments').document(appt_id).update({'status': 'approved'})
        flash('Appointment approved!', 'success')
    except Exception as e:
        flash(f'Error approving appointment: {e}', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/cancel-appointment/<appt_id>', methods=['POST'])
def cancel_appointment(appt_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    try:
        doc_ref = firebase_db.collection('appointments').document(appt_id)
        doc = doc_ref.get()
        if doc.exists and doc.to_dict().get('user_id') == session['user_id']:
            doc_ref.update({'status': 'cancelled'})
            flash('Appointment cancelled.', 'info')
        else:
            flash('Unauthorized or appointment not found.', 'danger')
    except Exception as e:
        flash(f'Error cancelling appointment: {e}', 'danger')
        
    return redirect(url_for('dashboard'))

@app.route('/db-explorer')
def db_explorer():
    return redirect(url_for('index'))

@app.route('/admin/sync-to-firebase')
def sync_to_firebase():
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
