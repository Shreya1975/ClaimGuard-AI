import os
import sys
import shutil

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database.session import SessionLocal, engine, Base
from app.models import User, Claim, Document
from app.core.security import get_password_hash
from app.workflows.graph import execute_claim_investigation
from app.main import seed_default_users

SAMPLE_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sample_data")
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")

os.makedirs(UPLOAD_DIR, exist_ok=True)

def seed_database():
    print("Creating database schema if not exists...")
    Base.metadata.create_all(bind=engine)
    seed_default_users()

    db = SessionLocal()
    try:
        officer = db.query(User).filter(User.email == "officer@claimguard.ai").first()
        officer_id = officer.id if officer else None

        # Check if claims already seeded
        if db.query(Claim).count() > 0:
            print("Claims already exist in database. Skipping duplicate seed.")
            return

        demo_claims = [
            {
                "folder": "motor/CASE_M01_COMPLETE",
                "claim_number": "CLM-2026-M01",
                "category": "motor",
                "customer_name": "Rajesh Kumar",
                "policy_number": "POL-MOT-2026-9011",
                "claim_amount": 43500.0,
                "incident_date": "2026-10-12",
                "incident_description": "Vehicle collision on Western Express Highway while turning left.",
                "details": {"vehicle_registration": "MH02CB4510", "vehicle_model": "Maruti Suzuki Swift"}
            },
            {
                "folder": "motor/CASE_M02_DATE_MISMATCH",
                "claim_number": "CLM-2026-M02",
                "category": "motor",
                "customer_name": "Amit Shah",
                "policy_number": "POL-MOT-2026-9012",
                "claim_amount": 35000.0,
                "incident_date": "2026-10-15",
                "incident_description": "Rear fender dented during parking maneuver.",
                "details": {"vehicle_registration": "DL01AB9876", "vehicle_model": "Hyundai Creta"}
            },
            {
                "folder": "motor/CASE_M04_DUPLICATE_INVOICE",
                "claim_number": "CLM-2026-M04",
                "category": "motor",
                "customer_name": "Sanjay Patel",
                "policy_number": "POL-MOT-2026-9014",
                "claim_amount": 52000.0,
                "incident_date": "2026-08-20",
                "incident_description": "Engine bay underbody scraping against road median.",
                "details": {"vehicle_registration": "GJ01XY3344", "vehicle_model": "Honda City"}
            },
            {
                "folder": "property/CASE_P01_COMPLETE",
                "claim_number": "CLM-2026-P01",
                "category": "property",
                "customer_name": "Dr. Sunita Deshmukh",
                "policy_number": "POL-PRP-2026-4401",
                "claim_amount": 360000.0,
                "incident_date": "2026-09-02",
                "incident_description": "Kitchen electrical short circuit resulting in localized fire and heavy smoke damage to cabinetry.",
                "details": {"property_address": "Flat 402, Sea Green Heights, Worli, Mumbai 400018", "property_type": "Residential Apartment"}
            },
            {
                "folder": "property/CASE_P02_FLOOD_EXCLUSION",
                "claim_number": "CLM-2026-P02",
                "category": "property",
                "customer_name": "Rohan Mehra",
                "policy_number": "POL-PRP-2026-4402",
                "claim_amount": 610000.0,
                "incident_date": "2026-08-15",
                "incident_description": "Heavy seasonal monsoon rains caused severe river overflow and flood water inundation into basement and ground floor.",
                "details": {"property_address": "Villa 12, Riverview Enclave, Aluva, Kochi 683101", "property_type": "Residential Villa"}
            }
        ]

        from datetime import datetime

        for c_data in demo_claims:
            print(f"Ingesting {c_data['claim_number']} ({c_data['customer_name']})...")
            inc_d = datetime.strptime(c_data["incident_date"], "%Y-%m-%d").date()

            claim = Claim(
                claim_number=c_data["claim_number"],
                category=c_data["category"],
                customer_name=c_data["customer_name"],
                policy_number=c_data["policy_number"],
                claim_amount=c_data["claim_amount"],
                incident_date=inc_d,
                incident_description=c_data["incident_description"],
                details=c_data["details"],
                created_by_id=officer_id,
                status="submitted"
            )
            db.add(claim)
            db.commit()
            db.refresh(claim)

            # Copy and attach PDF documents from sample folder
            folder_path = os.path.join(SAMPLE_DATA_DIR, c_data["folder"])
            if os.path.exists(folder_path):
                for fn in os.listdir(folder_path):
                    if fn.endswith(".pdf"):
                        src = os.path.join(folder_path, fn)
                        safe_fn = f"{claim.id}_{fn}"
                        dst = os.path.join(UPLOAD_DIR, safe_fn)
                        shutil.copyfile(src, dst)

                        doc_type = fn.replace(".pdf", "")
                        doc = Document(
                            claim_id=claim.id,
                            document_type=doc_type,
                            original_filename=fn,
                            stored_filename=safe_fn,
                            file_path=dst,
                            file_size=os.path.getsize(dst),
                            mime_type="application/pdf",
                            is_ocr_applied=False
                        )
                        db.add(doc)
                db.commit()

            # Execute LangGraph Multi-Agent investigation pipeline on the claim
            print(f"Executing LangGraph 5-Agent pipeline on {c_data['claim_number']}...")
            execute_claim_investigation(
                claim_id=claim.id,
                category=claim.category,
                customer_name=claim.customer_name,
                claim_number=claim.claim_number,
                claim_amount=claim.claim_amount,
                incident_date=str(claim.incident_date),
                incident_description=claim.incident_description
            )
            print(f"Investigation complete for {c_data['claim_number']}.")

        print("Demonstration claims successfully seeded with complete multi-agent investigation dossiers!")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
