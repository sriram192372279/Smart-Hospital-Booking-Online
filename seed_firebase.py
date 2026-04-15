import firebase_admin
from firebase_admin import credentials, firestore
import json
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
SERVICE_ACCOUNT_KEY = os.getenv('FIREBASE_SERVICE_ACCOUNT', 'serviceAccountKey.json')
PROJECT_ID = os.getenv('FIREBASE_PROJECT_ID', 'sriram-project-1-aea78')

def initialize_firebase():
    if not firebase_admin._apps:
        if SERVICE_ACCOUNT_KEY.startswith('{'):
            cred_dict = json.loads(SERVICE_ACCOUNT_KEY)
            cred = credentials.Certificate(cred_dict)
            firebase_admin.initialize_app(cred)
        elif os.path.exists(SERVICE_ACCOUNT_KEY):
            cred = credentials.Certificate(SERVICE_ACCOUNT_KEY)
            firebase_admin.initialize_app(cred)
        else:
            firebase_admin.initialize_app(options={'projectId': PROJECT_ID})
    return firestore.client()

def seed_data():
    db = initialize_firebase()
    print("Connected to Firestore. Seeding data...")

    # 1. Seed Hospitals
    hospitals = [
        {
            "name": "Apollo Hospitals",
            "address": "Jubilee Hills, Hyderabad",
            "rating": 4.9,
            "location": "Hyderabad"
        },
        {
            "name": "Yashoda Hospitals",
            "address": "Secunderabad, Hyderabad",
            "rating": 4.8,
            "location": "Hyderabad"
        },
        {
            "name": "KIMS Hospitals",
            "address": "Begumpet, Hyderabad",
            "rating": 4.7,
            "location": "Hyderabad"
        },
        {
            "name": "Continental Hospitals",
            "address": "Gachibowli, Hyderabad",
            "rating": 4.6,
            "location": "Hyderabad"
        },
        {
            "name": "Care Hospitals",
            "address": "Banjara Hills, Hyderabad",
            "rating": 4.5,
            "location": "Hyderabad"
        },
        {
            "name": "Sunshine Hospitals",
            "address": "Gachibowli, Hyderabad",
            "rating": 4.4,
            "location": "Hyderabad"
        }
    ]

    hospital_refs = {}
    for h in hospitals:
        # Check if hospital already exists by name
        existing = list(db.collection('hospitals').where('name', '==', h['name']).limit(1).stream())
        if existing:
            hospital_refs[h['name']] = existing[0].id
            print(f"Hospital {h['name']} already exists.")
            continue
            
        doc_ref = db.collection('hospitals').document()
        h['id'] = doc_ref.id
        doc_ref.set(h)
        hospital_refs[h['name']] = doc_ref.id
        print(f"Added Hospital: {h['name']}")

    # 2. Seed Doctors
    doctors = [
        {
            "name": "Dr. Sriram Chowdary",
            "specialization": "Cardiology",
            "hospital_id": hospital_refs["Apollo Hospitals"],
            "bio": "Senior Cardiologist with 20+ years of experience in heart transplants."
        },
        {
            "name": "Dr. Anjali Rao",
            "specialization": "Neurology",
            "hospital_id": hospital_refs["Yashoda Hospitals"],
            "bio": "Specialist in neuro-related surgeries and treatments."
        },
        {
            "name": "Dr. Vikram Seth",
            "specialization": "Orthopedics",
            "hospital_id": hospital_refs["KIMS Hospitals"],
            "bio": "Expert in robotic knee and hip replacements."
        },
        {
            "name": "Dr. Priya Sharma",
            "specialization": "Pediatrics",
            "hospital_id": hospital_refs["Continental Hospitals"],
            "bio": "Dedicated child specialist with focus on neonatal care."
        },
        {
            "name": "Dr. Rajesh Kumar",
            "specialization": "General Surgery",
            "hospital_id": hospital_refs["Care Hospitals"],
            "bio": "High precision surgeon for abdominal and thoracic surgeries."
        },
        {
            "name": "Dr. Sneha Reddy",
            "specialization": "Dermatology",
            "hospital_id": hospital_refs["Sunshine Hospitals"],
            "bio": "Specialist in skin health and aesthetic treatments."
        },
        {
            "name": "Dr. Rahul Verma",
            "specialization": "Cardiology",
            "hospital_id": hospital_refs["KIMS Hospitals"],
            "bio": "Specialist in non-invasive cardiology."
        }
    ]

    for d in doctors:
        # Check if doctor already exists
        existing = list(db.collection('doctors').where('name', '==', d['name']).limit(1).stream())
        if existing:
            print(f"Doctor {d['name']} already exists.")
            continue
            
        doc_ref = db.collection('doctors').document()
        d['id'] = doc_ref.id
        doc_ref.set(d)
        print(f"Added Doctor: {d['name']}")

    # 3. Create an Admin User
    import bcrypt
    hashed_pw = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    admin_user = {
        "name": "Admin User",
        "email": "admin@hospital.com",
        "password": hashed_pw,
        "role": "admin",
        "phone": "9999999999"
    }
    
    docs = list(db.collection('users').where('email', '==', admin_user['email']).stream())
    if not docs:
        doc_ref = db.collection('users').document()
        admin_user['id'] = doc_ref.id
        doc_ref.set(admin_user)
        print(f"Added Admin User: {admin_user['email']}")
    else:
        print("Admin user already exists.")

    print("Seeding complete!")

if __name__ == "__main__":
    seed_data()
