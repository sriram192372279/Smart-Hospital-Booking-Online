import sqlite3
import bcrypt
from config import Config

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

def seed():
    try:
        conn = sqlite3.connect(Config.SQLITE_DB)
        conn.row_factory = dict_factory
        cursor = conn.cursor()

        # Execute database.sql to create tables
        with open('database.sql', 'r') as f:
            sql_content = f.read()
            # SQLite doesn't support ENUM or complex CREATE DATABASE
            sql_content = sql_content.replace('CREATE DATABASE IF NOT EXISTS hospital_booking_db;', '')
            sql_content = sql_content.replace('USE hospital_booking_db;', '')
            sql_content = sql_content.replace("ENUM('patient', 'admin') DEFAULT 'patient'", "VARCHAR(20) DEFAULT 'patient'")
            sql_content = sql_content.replace("ENUM('pending', 'approved', 'cancelled') DEFAULT 'pending'", "VARCHAR(20) DEFAULT 'pending'")
            
            sql_commands = sql_content.split(';')
            for command in sql_commands:
                if command.strip():
                    cursor.execute(command)
        
        conn.commit()

        # Add Admin
        hashed_admin_pw = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        cursor.execute("SELECT id FROM users WHERE email = ?", ('admin@smartease.com',))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (name, email, password, phone, role) VALUES (?, ?, ?, ?, ?)", 
                        ('System Admin', 'admin@smartease.com', hashed_admin_pw, '9999999999', 'admin'))

        # Add Hospitals
        hospitals_data = [
            ('Apollo Hospitals', 'Jubilee Hills, Hyderabad', 4.8, 'https://images.unsplash.com/photo-1519494026892-80bbd2d6fd0d?auto=format&fit=crop&q=80&w=1000'),
            ('Yashoda Hospitals', 'Somajiguda, Hyderabad', 4.6, 'https://images.unsplash.com/photo-1586773860418-d37222d8fce3?auto=format&fit=crop&q=80&w=800'),
            ('Continental Hospitals', 'Gachibowli, Hyderabad', 4.5, 'https://images.unsplash.com/photo-1516549655169-df83a0774514?auto=format&fit=crop&q=80&w=800'),
            ('Care Hospitals', 'Banjara Hills, Hyderabad', 4.7, '/static/images/care_hospital.png'),
            ('Rainbow Children\'s Hospital', 'Banjara Hills, Hyderabad', 4.8, 'https://images.unsplash.com/photo-1512678080530-7760d81faba6?auto=format&fit=crop&q=80&w=800'),
            ('KIMS Hospitals', 'Secunderabad, Hyderabad', 4.5, 'https://images.unsplash.com/photo-1504439468489-c8920d796a29?auto=format&fit=crop&q=80&w=800'),
            ('Medicover Hospitals', 'Hitech City, Hyderabad', 4.6, 'https://images.unsplash.com/photo-1516549655169-df83a0774514?auto=format&fit=crop&q=80&w=800'),
            ('Star Hospitals', 'Banjara Hills, Hyderabad', 4.7, '/static/images/star_hospital.png'),
            ('AIG Hospitals', 'Gachibowli, Hyderabad', 4.9, 'https://images.unsplash.com/photo-1551601651-2a8555f1a136?auto=format&fit=crop&q=80&w=800')
        ]
        
        for name, address, rating, img in hospitals_data:
            cursor.execute("SELECT id FROM hospitals WHERE name = ?", (name,))
            if not cursor.fetchone():
                cursor.execute("INSERT INTO hospitals (name, address, rating, image_url) VALUES (?, ?, ?, ?) ", 
                               (name, address, rating, img))
        
        conn.commit()

        # Get hospital IDs mapping
        cursor.execute("SELECT id, name FROM hospitals")
        h_map = {row['name']: row['id'] for row in cursor.fetchall()}

        # Add Doctors
        doctors_data = [
            ('Dr. Ramesh Kumar', 'Cardiology', h_map['Apollo Hospitals'], 'Dr. Ramesh has 20+ years of experience in heart surgeries.'),
            ('Dr. Sunita Sharma', 'Dermatology', h_map['Apollo Hospitals'], 'Expert in skincare and advanced cosmetic treatments.'),
            ('Dr. Anish Patel', 'Pediatrics', h_map['Yashoda Hospitals'], 'Specializes in newborn care and child development.'),
            ('Dr. Vikram Reddy', 'General Surgery', h_map['Continental Hospitals'], 'Master in endoscopic and laparoscopic procedures.'),
            ('Dr. Neha Gupta', 'Cardiology', h_map['Care Hospitals'], 'Passionate about preventive cardiology and heart health.'),
            ('Dr. Prithvi Raj', 'Pediatrics', h_map['Rainbow Children\'s Hospital'], 'Renowned specialist in neonatal intensive care.'),
            ('Dr. Kavitha Reddy', 'Gynaecology', h_map['Rainbow Children\'s Hospital'], 'Expert in high-risk pregnancy management.'),
            ('Dr. Srinivas Rao', 'Neurology', h_map['KIMS Hospitals'], 'Specialist in stroke and complex neurological disorders.'),
            ('Dr. Lakshmi Narayana', 'Orthopedics', h_map['Medicover Hospitals'], 'Master in joint replacement and trauma surgeries.'),
            ('Dr. Rajesh Varma', 'Oncology', h_map['AIG Hospitals'], 'Leading oncologist with expertise in precision medicine.')
        ]
        
        for name, spec, h_id, bio in doctors_data:
            cursor.execute("SELECT id FROM doctors WHERE name = ? AND hospital_id = ?", (name, h_id))
            if not cursor.fetchone():
                cursor.execute("INSERT INTO doctors (name, specialization, hospital_id, bio) VALUES (?, ?, ?, ?)", 
                               (name, spec, h_id, bio))
        
        conn.commit()

        print("SQLite Database seeded successfully!")
        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Error seeding SQLite database: {e}")

if __name__ == '__main__':
    seed()
