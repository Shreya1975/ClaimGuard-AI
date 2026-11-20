import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MOTOR_DIR = os.path.join(BASE_DIR, "motor")
PROPERTY_DIR = os.path.join(BASE_DIR, "property")

os.makedirs(MOTOR_DIR, exist_ok=True)
os.makedirs(PROPERTY_DIR, exist_ok=True)

def create_pdf(filename: str, title: str, subtitle: str, fields: dict, body_paragraphs: list):
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter

    # Header banner
    c.setFillColor(colors.HexColor("#1E3A8A")) # Deep Navy
    c.rect(0, height - 70, width, 70, fill=1, stroke=0)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(40, height - 42, title)

    c.setFont("Helvetica", 10)
    c.drawString(40, height - 58, subtitle)

    # Document Details Box
    c.setFillColor(colors.HexColor("#F1F5F9"))
    c.rect(40, height - 260, width - 80, 175, fill=1, stroke=0)

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(55, height - 100, "RECORD METADATA & PARTICULARS")

    c.setFont("Helvetica", 10)
    y = height - 122
    for k, v in fields.items():
        c.setFont("Helvetica-Bold", 9)
        c.drawString(55, y, f"{k}:")
        c.setFont("Helvetica", 9)
        c.drawString(200, y, str(v))
        y -= 18

    # Body paragraphs / terms / findings
    y = height - 280
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "DOCUMENT NARRATIVE & STATUTORY DECLARATION")
    y -= 20

    c.setFont("Helvetica", 9)
    for p in body_paragraphs:
        # Simple line wrap
        words = p.split()
        line = ""
        for w in words:
            if c.stringWidth(line + " " + w, "Helvetica", 9) < width - 90:
                line += " " + w if line else w
            else:
                c.drawString(40, y, line)
                y -= 14
                line = w
        if line:
            c.drawString(40, y, line)
            y -= 18

    # Footer
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.line(40, 45, width - 40, 45)
    c.setFont("Helvetica-Oblique", 8)
    c.setFillColor(colors.HexColor("#64748B"))
    c.drawString(40, 32, "ClaimGuard AI Synthetic Insurance Test Case Document - Strictly for Validation & Demonstration")
    c.drawString(width - 100, 32, "Page 1 of 1")

    c.save()

def generate_all_samples():
    print("Generating 10 Motor Synthetic Test Scenarios...")
    motor_scenarios = [
        # 1. Complete Valid Claim
        {
            "id": "CASE_M01_COMPLETE",
            "name": "Rajesh Kumar",
            "policy": "POL-MOT-2026-9011",
            "reg": "MH02CB4510",
            "acc_date": "2026-10-12",
            "est_amt": 42000,
            "inv_amt": 43500,
            "inv_no": "INV-M-101",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Vehicle collision on Western Express Highway while turning left."
        },
        # 2. Date Mismatch (Claim form says Oct 15, Invoice says Oct 10)
        {
            "id": "CASE_M02_DATE_MISMATCH",
            "name": "Amit Shah",
            "policy": "POL-MOT-2026-9012",
            "reg": "DL01AB9876",
            "acc_date": "2026-10-15",
            "inv_date": "2026-10-10",
            "est_amt": 35000,
            "inv_amt": 35000,
            "inv_no": "INV-M-102",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Rear fender dented during parking maneuver."
        },
        # 3. Expired Policy (Accident after expiry)
        {
            "id": "CASE_M03_EXPIRED_POLICY",
            "name": "Vikram Malhotra",
            "policy": "POL-MOT-2026-9013",
            "reg": "KA03MM1122",
            "acc_date": "2026-11-05",
            "est_amt": 65000,
            "inv_amt": 64000,
            "inv_no": "INV-M-103",
            "pol_start": "2025-10-01",
            "pol_end": "2026-09-30",
            "desc": "Side swipe against guard rail on flyover."
        },
        # 4. Duplicate Invoice
        {
            "id": "CASE_M04_DUPLICATE_INVOICE",
            "name": "Sanjay Patel",
            "policy": "POL-MOT-2026-9014",
            "reg": "GJ01XY3344",
            "acc_date": "2026-08-20",
            "est_amt": 50000,
            "inv_amt": 52000,
            "inv_no": "INV-M-101", # Duplicate of M01!
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Engine bay underbody scraping against road median."
        },
        # 5. Missing FIR (Major Collision)
        {
            "id": "CASE_M05_MISSING_FIR",
            "name": "Priya Sharma",
            "policy": "POL-MOT-2026-9015",
            "reg": "TN07BB5566",
            "acc_date": "2026-09-14",
            "est_amt": 180000,
            "inv_amt": 185000,
            "inv_no": "INV-M-105",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Major multi-car collision on highway with heavy structural chassis frame damage."
        },
        # 6. Registration Number Mismatch (RC says MH12AB1234, Invoice says MH12XY9999)
        {
            "id": "CASE_M06_REG_MISMATCH",
            "name": "Karan Singhania",
            "policy": "POL-MOT-2026-9016",
            "reg": "MH12AB1234",
            "inv_reg": "MH12XY9999",
            "acc_date": "2026-07-11",
            "est_amt": 28000,
            "inv_amt": 28000,
            "inv_no": "INV-M-106",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Front bumper crack from low-speed bollard impact."
        },
        # 7. Repair Estimate Inconsistency (Estimate 30k, Invoice 75k)
        {
            "id": "CASE_M07_ESTIMATE_INCONSISTENT",
            "name": "Ananya Roy",
            "policy": "POL-MOT-2026-9017",
            "reg": "WB02CC7788",
            "acc_date": "2026-06-18",
            "est_amt": 30000,
            "inv_amt": 75000, # +150% increase!
            "inv_no": "INV-M-107",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Minor side mirror replacement escalated to full transmission overhaul."
        },
        # 8. Policy Exclusion (Unlicensed Driver)
        {
            "id": "CASE_M08_UNLICENSED_DRIVER",
            "name": "Deepak Verma",
            "policy": "POL-MOT-2026-9018",
            "reg": "UP16DD4455",
            "acc_date": "2026-05-22",
            "est_amt": 45000,
            "inv_amt": 45000,
            "inv_no": "INV-M-108",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Vehicle driven by an individual without valid driving licence who lost steering control."
        },
        # 9. Incomplete Documentation
        {
            "id": "CASE_M09_INCOMPLETE_DOCS",
            "name": "Naveen Reddy",
            "policy": "POL-MOT-2026-9019",
            "reg": "TS09EE9900",
            "acc_date": "2026-04-10",
            "est_amt": 55000,
            "inv_amt": 55000,
            "inv_no": "INV-M-109",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Headlamp assembly shattered by flying road debris."
        },
        # 10. Routine Valid Claim
        {
            "id": "CASE_M10_ROUTINE",
            "name": "Meera Nair",
            "policy": "POL-MOT-2026-9020",
            "reg": "KL07FF1212",
            "acc_date": "2026-03-05",
            "est_amt": 12000,
            "inv_amt": 12500,
            "inv_no": "INV-M-110",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Scratch buffing and minor paint touch-up on left quarter panel."
        }
    ]

    for sc in motor_scenarios:
        case_dir = os.path.join(MOTOR_DIR, sc["id"])
        os.makedirs(case_dir, exist_ok=True)

        # Policy PDF
        create_pdf(
            os.path.join(case_dir, "policy.pdf"),
            "MOTOR COMPREHENSIVE POLICY SCHEDULE",
            "Insured Policy Terms & Coverage Schedule",
            {
                "Policy Number": sc["policy"],
                "Insured Name": sc["name"],
                "Vehicle Registration": sc["reg"],
                "Policy Period": f"{sc['pol_start']} to {sc['pol_end']}",
                "Coverage Limit": "INR 800,000",
                "Deductible": "INR 2,000"
            },
            [
                "SECTION I - LOSS OR DAMAGE TO THE VEHICLE INSURED: The Company will indemnify the Insured against loss or damage to the vehicle insured and/or its accessories whilst thereon by accidental external means.",
                "SECTION II - GENERAL EXCLUSIONS: The Company shall not be liable to make any payment in respect of any accidental loss or damage suffered whilst the vehicle insured is being driven by any person without valid driving licence or under influence of liquor.",
                "SECTION III - CONDITIONS PRECEDENT: Notice shall be given in writing to the Company immediately upon the occurrence of any accidental loss or damage and in the event of any claim."
            ]
        )

        # Claim Form PDF
        create_pdf(
            os.path.join(case_dir, "claim_form.pdf"),
            "MOTOR ACCIDENT CLAIM FORM",
            "Claim Application and Driver Declaration",
            {
                "Policy Number": sc["policy"],
                "Customer Name": sc["name"],
                "Vehicle Registration": sc["reg"],
                "Accident Date": sc["acc_date"],
                "Claim Amount": f"INR {sc['inv_amt']:,.2f}"
            },
            [
                f"INCIDENT PARTICULARS: {sc['desc']}",
                "I hereby declare that the particulars given above are true and correct to the best of my knowledge and belief, and that no information has been concealed."
            ]
        )

        # RC PDF
        create_pdf(
            os.path.join(case_dir, "rc.pdf"),
            "CERTIFICATE OF MOTOR VEHICLE REGISTRATION",
            "Form 23 - Transport Department",
            {
                "Registration No": sc["reg"],
                "Owner Name": sc["name"],
                "Vehicle Class": "Motor Car (LMV)",
                "Chassis No": f"MA3EW2{sc['reg'][:6]}90",
                "Engine No": f"K12M{sc['reg'][:4]}88"
            },
            [
                "This is to certify that the motor vehicle described above has been registered under the provisions of the Motor Vehicles Act."
            ]
        )

        # Repair Estimate PDF
        create_pdf(
            os.path.join(case_dir, "repair_estimate.pdf"),
            "AUTHORIZED WORKSHOP REPAIR ESTIMATE",
            "Preliminary Damage Assessment & Parts Quotation",
            {
                "Customer Name": sc["name"],
                "Vehicle Registration": sc["reg"],
                "Estimated Cost": f"INR {sc['est_amt']:,.2f}",
                "Date of Estimate": sc["acc_date"]
            },
            [
                "The preliminary assessment includes replacement of damaged panels, paint refinishing, and certified workshop technician labor charges."
            ]
        )

        # Repair Invoice PDF (skip for incomplete scenario)
        if sc["id"] != "CASE_M09_INCOMPLETE_DOCS":
            inv_date = sc.get("inv_date", sc["acc_date"])
            inv_reg = sc.get("inv_reg", sc["reg"])
            create_pdf(
                os.path.join(case_dir, "repair_invoice.pdf"),
                "TAX INVOICE / FINAL REPAIR BILL",
                "Official Cash / Credit Bill of Supply",
                {
                    "Invoice No": sc["inv_no"],
                    "Customer Name": sc["name"],
                    "Vehicle Registration": inv_reg,
                    "Invoice Amount": f"INR {sc['inv_amt']:,.2f}",
                    "Date of Invoice": inv_date
                },
                [
                    "Received full payment against certified repairs and OEM parts installation in accordance with service standards."
                ]
            )

        # FIR PDF (skip for missing FIR scenario and routine)
        if sc["id"] not in ["CASE_M05_MISSING_FIR", "CASE_M09_INCOMPLETE_DOCS", "CASE_M10_ROUTINE"]:
            create_pdf(
                os.path.join(case_dir, "fir.pdf"),
                "FIRST INFORMATION REPORT (FIR)",
                "State Police Department - Station General Diary Entry",
                {
                    "FIR No": f"FIR/2026/{sc['reg'][:4]}/88",
                    "Complainant Name": sc["name"],
                    "Date of Incident": sc["acc_date"],
                    "Vehicle Involved": sc["reg"]
                },
                [
                    f"Police diary entry recorded regarding vehicular accident. Driver reported: {sc['desc']}. No criminal intent or intoxication detected at scene."
                ]
            )

    print("Generating 10 Property Synthetic Test Scenarios...")
    property_scenarios = [
        # 1. Complete Valid Claim
        {
            "id": "CASE_P01_COMPLETE",
            "name": "Dr. Sunita Deshmukh",
            "policy": "POL-PRP-2026-4401",
            "address": "Flat 402, Sea Green Heights, Worli, Mumbai 400018",
            "inc_date": "2026-09-02",
            "inc_type": "Fire and Smoke Damage",
            "est_amt": 350000,
            "inv_amt": 360000,
            "inv_no": "INV-P-401",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Kitchen electrical short circuit resulting in localized fire and heavy smoke damage to cabinetry."
        },
        # 2. Flood Exclusion Scenario
        {
            "id": "CASE_P02_FLOOD_EXCLUSION",
            "name": "Rohan Mehra",
            "policy": "POL-PRP-2026-4402",
            "address": "Villa 12, Riverview Enclave, Aluva, Kochi 683101",
            "inc_date": "2026-08-15",
            "inc_type": "Water Inundation and River Flood",
            "est_amt": 600000,
            "inv_amt": 610000,
            "inv_no": "INV-P-402",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Heavy seasonal monsoon rains caused severe river overflow and flood water inundation into basement and ground floor."
        },
        # 3. Missing Ownership Proof
        {
            "id": "CASE_P03_MISSING_OWNERSHIP",
            "name": "Arjun Rao",
            "policy": "POL-PRP-2026-4403",
            "address": "B-104, Sunrise Apartments, Indiranagar, Bangalore 560038",
            "inc_date": "2026-07-20",
            "inc_type": "Pipe Burst and Water Seepage",
            "est_amt": 120000,
            "inv_amt": 125000,
            "inv_no": "INV-P-403",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Concealed plumbing joint rupture in master bathroom causing wall damage."
        },
        # 4. Address Mismatch (Claim form says Worli, Invoice says Bandra)
        {
            "id": "CASE_P04_ADDRESS_MISMATCH",
            "name": "Gaurav Kapoor",
            "policy": "POL-PRP-2026-4404",
            "address": "Shop 14, Galaxy Mall, MG Road, Pune 411001",
            "inv_address": "Plot 88, Industrial Area, Hadapsar, Pune 411028",
            "inc_date": "2026-06-12",
            "inc_type": "Structural Glass Facade Breakage",
            "est_amt": 85000,
            "inv_amt": 85000,
            "inv_no": "INV-P-404",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Sudden windstorm caused shatter of storefront toughened glass panel."
        },
        # 5. Repair Amount Mismatch (+60% increase)
        {
            "id": "CASE_P05_AMOUNT_MISMATCH",
            "name": "Kavita Krishnan",
            "policy": "POL-PRP-2026-4405",
            "address": "House 55, Green Meadows, Anna Nagar, Chennai 600040",
            "inc_date": "2026-05-18",
            "inc_type": "Roof Damage from Fallen Tree Branch",
            "est_amt": 90000,
            "inv_amt": 195000, # Huge surge
            "inv_no": "INV-P-405",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Cyclonic squall felled large tree limb onto tile roof structure."
        },
        # 6. Expired Policy
        {
            "id": "CASE_P06_EXPIRED_POLICY",
            "name": "Manoj Tiwari",
            "policy": "POL-PRP-2026-4406",
            "address": "Flat 201, Shanti Niketan, Gomti Nagar, Lucknow 226010",
            "inc_date": "2026-11-10",
            "inc_type": "Electrical Fire",
            "est_amt": 220000,
            "inv_amt": 220000,
            "inv_no": "INV-P-406",
            "pol_start": "2025-10-01",
            "pol_end": "2026-09-30", # Expired Sept 30
            "desc": "Short circuit in air conditioner wiring sparked living room blaze."
        },
        # 7. Missing Incident Report
        {
            "id": "CASE_P07_MISSING_REPORT",
            "name": "Pooja Hegde",
            "policy": "POL-PRP-2026-4407",
            "address": "Penthouse 12A, Marina Heights, Jubilee Hills, Hyderabad 500033",
            "inc_date": "2026-04-25",
            "inc_type": "Extensive Fire Outbreak",
            "est_amt": 750000,
            "inv_amt": 760000,
            "inv_no": "INV-P-407",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Unattended candle ignited curtains resulting in structural fire damage."
        },
        # 8. Duplicate Repair Invoice
        {
            "id": "CASE_P08_DUPLICATE_INVOICE",
            "name": "Siddharth Jain",
            "policy": "POL-PRP-2026-4408",
            "address": "Plot 22, Cyber Valley, HITEC City, Hyderabad 500081",
            "inc_date": "2026-03-14",
            "inc_type": "Water Leakage",
            "est_amt": 150000,
            "inv_amt": 150000,
            "inv_no": "INV-P-401", # Duplicate of P01!
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Overhead water storage tank overflow seeped into false ceiling panels."
        },
        # 9. Incomplete Claim
        {
            "id": "CASE_P09_INCOMPLETE",
            "name": "Nandini Mukherjee",
            "policy": "POL-PRP-2026-4409",
            "address": "34B, Ballygunge Circular Road, Kolkata 700019",
            "inc_date": "2026-02-11",
            "inc_type": "Window Wall Cracks",
            "est_amt": 60000,
            "inv_amt": 60000,
            "inv_no": "INV-P-409",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Minor cosmetic wall plaster cracking due to adjacent subway tunneling."
        },
        # 10. Routine Claim
        {
            "id": "CASE_P10_ROUTINE",
            "name": "Aditya Sengupta",
            "policy": "POL-PRP-2026-4410",
            "address": "House 10, Salt Lake Sector 2, Kolkata 700091",
            "inc_date": "2026-01-20",
            "inc_type": "Minor Roof Tile Fracture",
            "est_amt": 25000,
            "inv_amt": 25500,
            "inv_no": "INV-P-410",
            "pol_start": "2026-01-01",
            "pol_end": "2026-12-31",
            "desc": "Two damaged terracotta roof tiles replaced and waterproofed."
        }
    ]

    for sc in property_scenarios:
        case_dir = os.path.join(PROPERTY_DIR, sc["id"])
        os.makedirs(case_dir, exist_ok=True)

        # Policy PDF
        create_pdf(
            os.path.join(case_dir, "policy.pdf"),
            "STANDARD FIRE AND SPECIAL PERILS POLICY",
            "Property & Asset Insurance Coverage Schedule",
            {
                "Policy Number": sc["policy"],
                "Insured Name": sc["name"],
                "Property Address": sc["address"],
                "Period of Insurance": f"{sc['pol_start']} to {sc['pol_end']}",
                "Sum Insured": "INR 5,000,000",
                "Deductible": "INR 10,000"
            },
            [
                "COVERED PERILS: Fire, Lightning, Explosion/Implosion, Aircraft Damage, Riot, Strike, Storm, Cyclone, Tempest, Hurricane, Tornado, Flood and Inundation (where explicitly endorsed).",
                "GENERAL EXCLUSION 4 - WATER AND FLOOD DAMAGE: The Company shall not be liable for loss, destruction or damage caused by flood, inundation, rising groundwater table, or backflow of sewers unless the Special Flood Rider Endorsement has been specifically purchased and declared in schedule.",
                "POLICY CLAUSE 8 - ARSON AND WILLFUL NEGLECT: Loss or damage caused by the willful act or connivance of the insured is strictly excluded."
            ]
        )

        # Claim Form PDF
        create_pdf(
            os.path.join(case_dir, "claim_form.pdf"),
            "PROPERTY DAMAGE INSURANCE CLAIM FORM",
            "Claimant Particulars & Loss Notification",
            {
                "Policy Number": sc["policy"],
                "Customer Name": sc["name"],
                "Property Address": sc["address"],
                "Incident Date": sc["inc_date"],
                "Incident Type": sc["inc_type"],
                "Estimated Loss": f"INR {sc['inv_amt']:,.2f}"
            },
            [
                f"STATEMENT OF LOSS: {sc['desc']}",
                "The undersigned hereby affirms that the damaged property is owned/leased by the claimant and no other insurance policy covers the same peril."
            ]
        )

        # Ownership Proof (skip for missing ownership scenario and routine)
        if sc["id"] not in ["CASE_P03_MISSING_OWNERSHIP", "CASE_P09_INCOMPLETE"]:
            create_pdf(
                os.path.join(case_dir, "ownership_proof.pdf"),
                "REGISTERED TITLE DEED / LEASE CONVEYANCE",
                "Office of the Sub-Registrar of Assurances",
                {
                    "Owner / Lessee Name": sc["name"],
                    "Property Address": sc["address"],
                    "Registration Deed No": f"DOC/REG/{sc['policy'][-4:]}/2021"
                },
                [
                    "This deed confirms that the title, possession, and occupancy rights of the aforementioned premises belong to the declared owner."
                ]
            )

        # Repair Estimate PDF
        create_pdf(
            os.path.join(case_dir, "repair_estimate.pdf"),
            "CONTRACTOR REPAIR ESTIMATE & QUOTATION",
            "Civil and Structural Remediation Estimate",
            {
                "Client Name": sc["name"],
                "Site Address": sc["address"],
                "Estimated Cost": f"INR {sc['est_amt']:,.2f}",
                "Estimate Date": sc["inc_date"]
            },
            [
                "Itemized estimate for structural restoration, surface decontamination, painting, and fixture re-installation."
            ]
        )

        # Repair Invoice PDF (skip for incomplete scenario)
        if sc["id"] != "CASE_P09_INCOMPLETE":
            inv_addr = sc.get("inv_address", sc["address"])
            create_pdf(
                os.path.join(case_dir, "repair_invoice.pdf"),
                "CONTRACTOR FINAL WORK INVOICE",
                "Certified Tax Invoice for Completed Repairs",
                {
                    "Invoice No": sc["inv_no"],
                    "Customer Name": sc["name"],
                    "Site Address": inv_addr,
                    "Total Bill": f"INR {sc['inv_amt']:,.2f}",
                    "Date of Invoice": sc["inc_date"]
                },
                [
                    "Work certified as completed in full satisfaction. Payment received in full."
                ]
            )

        # Incident / Fire Department Report PDF (skip for missing report)
        if sc["id"] not in ["CASE_P07_MISSING_REPORT", "CASE_P09_INCOMPLETE", "CASE_P10_ROUTINE"]:
            create_pdf(
                os.path.join(case_dir, "incident_report.pdf"),
                "MUNICIPAL FIRE & RESCUE INCIDENT REPORT",
                "Emergency Services Department Incident Docket",
                {
                    "Incident Docket No": f"FIRE/{sc['policy'][-4:]}/2026",
                    "Caller Name": sc["name"],
                    "Incident Date": sc["inc_date"],
                    "Premises Address": sc["address"],
                    "Incident Classification": sc["inc_type"]
                },
                [
                    f"Official dispatch report. Cause of loss determined to be consistent with declared event: {sc['desc']}."
                ]
            )

    print("All 20 synthetic test cases generated successfully!")

if __name__ == "__main__":
    generate_all_samples()
