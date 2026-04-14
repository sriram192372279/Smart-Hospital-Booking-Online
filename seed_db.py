import mysql.connector
import bcrypt
from config import Config

def seed():
    try:
        # Connect without database to create it if it doesn't exist
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            port=Config.MYSQL_PORT
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DATABASE}")
        cursor.execute(f"USE {Config.MYSQL_DATABASE}")

        # Execute database.sql to create tables
        with open('database.sql', 'r') as f:
            sql_commands = f.read().split(';')
            for command in sql_commands:
                if command.strip():
                    cursor.execute(command)
        
        conn.commit()
        cursor.close()
        conn.close()

        # Reconnect with database
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            port=Config.MYSQL_PORT
        )
        cursor = conn.cursor(dictionary=True)

        # Add Admin
        hashed_admin_pw = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        cursor.execute("INSERT IGNORE INTO users (name, email, password, phone, role) VALUES (%s, %s, %s, %s, %s)", 
                       ('System Admin', 'admin@smartease.com', hashed_admin_pw, '9999999999', 'admin'))

        # Add Hospitals
        hospitals_data = [
            ('Apollo Hospitals', 'Jubilee Hills, Hyderabad', 4.8, 'https://images.unsplash.com/photo-1519494026892-80bbd2d6fd0d?auto=format&fit=crop&q=80&w=1000'),
            ('Yashoda Hospitals', 'Somajiguda, Hyderabad', 4.6, 'https://images.unsplash.com/photo-1586773860418-d37222d8fce3?auto=format&fit=crop&q=80&w=800'),
            ('Continental Hospitals', 'Gachibowli, Hyderabad', 4.5, 'https://images.unsplash.com/photo-1516549655169-df83a0774514?auto=format&fit=crop&q=80&w=800'),
            ('Care Hospitals', 'Banjara Hills, Hyderabad', 4.7, 'https://images.unsplash.com/photo-1538108149393-fdfd81895907?auto=format&fit=crop&q=80&w=800'),
            ('Rainbow Children\'s Hospital', 'Banjara Hills, Hyderabad', 4.8, 'https://images.unsplash.com/photo-1512678080530-7760d81faba6?auto=format&fit=crop&q=80&w=800'),
            ('KIMS Hospitals', 'Secunderabad, Hyderabad', 4.5, 'https://images.unsplash.com/photo-1504439468489-c8920d796a29?auto=format&fit=crop&q=80&w=800'),
            ('Medicover Hospitals', 'Hitech City, Hyderabad', 4.6, 'https://images.unsplash.com/photo-1516549655169-df83a0774514?auto=format&fit=crop&q=80&w=800'),
            ('Star Hospitals', 'Banjara Hills, Hyderabad', 4.7, 'https://images.unsplash.com/photo-1587350859728-aba089026451?auto=format&fit=crop&q=80&w=800'),
            ('AIG Hospitals', 'Gachibowli, Hyderabad', 4.9, 'https://images.unsplash.com/photo-1551601651-2a8555f1a136?auto=format&fit=crop&q=80&w=800')
        ]
        
        for name, address, rating, img in hospitals_data:
            cursor.execute("SELECT id FROM hospitals WHERE name = %s", (name,))
            if not cursor.fetchone():
                cursor.execute("INSERT INTO hospitals (name, address, rating, image_url) VALUES (%s, %s, %s, %s)", 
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
            cursor.execute("SELECT id FROM doctors WHERE name = %s AND hospital_id = %s", (name, h_id))
            if not cursor.fetchone():
                cursor.execute("INSERT INTO doctors (name, specialization, hospital_id, bio) VALUES (%s, %s, %s, %s)", 
                               (name, spec, h_id, bio))
        
        conn.commit()

        print("Database seeded successfully with new hospitals and doctors!")
        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Error seeding database: {e}")

if __name__ == '__main__':
    seed()
