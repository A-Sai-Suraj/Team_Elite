"""
Creates clearly-labelled SYNTHETIC university PDF documents in sample_documents/
and seeds CampusAssist AI with two isolated campuses, departments, demo users,
indexed documents, and realistic initial tickets.

NOTE: All documents created here are strictly synthetic demonstration data for
The Unforeseen | Chubb AI Case Competition at IIT Hyderabad.
"""

import json
import logging
import os
import shutil
import uuid
from datetime import date, timedelta

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

from app.core.config import settings
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.entities import (
    AuditLog,
    Campus,
    Department,
    Document,
    Notification,
    Ticket,
    TicketComment,
    User,
)
from app.services.documents.processor import ingest_document

logger = logging.getLogger("campusassist.seed")

SAMPLE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sample_documents"))

SYNTHETIC_DOCS = [
    {
        "filename": "fee_circular_spring_2027.pdf",
        "title": "Fee Circular — Spring 2027 Semester",
        "dept_code": "ACCOUNTS",
        "summary": "Official synthetic tuition fee payment schedule, late fee penalties, and installment rules.",
        "pages": [
            [
                "SYNTHETIC DEMO DOCUMENT — NOT ACTUAL UNIVERSITY POLICY",
                "SPRING 2027 SEMESTER FEE PAYMENT CIRCULAR",
                "Circular No: FIN/2027/01 | Issued by: Accounts & Finance Department | Campus: Main Campus (Hyderabad)",
                "1. Tuition & Semester Fee Payment Schedule",
                "All undergraduate and postgraduate students must pay the Spring 2027 semester fees through the official Student Finance Portal (https://portal.demo.edu/fees) before the stated deadlines.",
                "Regular Fee Payment Deadline: 15 January 2027 (no late fee).",
                "Late Fee Window (Rs. 500 per day penalty): 16 January 2027 to 25 January 2027.",
                "Final Fee Payment Deadline with Rs. 2,500 administrative surcharge: 31 January 2027.",
                "2. Semester Fee Breakdown (Synthetic Figures)",
                "Tuition Fee (B.Tech / M.Tech): Rs. 1,00,000 per semester.",
                "Hostel Room Rent & Establishment: Rs. 22,000 per semester.",
                "Mess Advance Deposit: Rs. 18,000 per semester.",
                "Medical & Campus Facilities Fee: Rs. 3,500 per semester.",
            ],
            [
                "3. Payment Modes & Receipts",
                "Accepted payment modes include UPI, Net Banking, NEFT/RTGS via auto-generated challan, and Debit/Credit Cards. Cash payments are not accepted at the Accounts counter.",
                "Required Documents for Fee Verification or Refund Requests:",
                "- Copy of payment transaction receipt / bank UTR number",
                "- Valid University Student ID Card",
                "- Bank passbook front page copy (for refunds only)",
                "4. Installment & Loan Support",
                "Students availing educational loans must upload the bank sanction letter on the finance portal before 10 January 2027 to request a temporary fee extension.",
                "Contact Accounts Department: accounts.help@demo.edu | Room A-104, Admin Block | Timings: 9:30 AM to 5:00 PM (Mon–Fri).",
            ],
        ],
        "effective_offset": -15,
        "expiry_offset": 180,
    },
    {
        "filename": "hostel_application_notice_2027.pdf",
        "title": "Hostel Application & Allotment Notice 2027",
        "dept_code": "HOSTEL",
        "summary": "Step-by-step hostel room application procedure, allotment criteria, and check-in rules.",
        "pages": [
            [
                "SYNTHETIC DEMO DOCUMENT — NOT ACTUAL UNIVERSITY POLICY",
                "HOSTEL APPLICATION & ROOM ALLOTMENT NOTICE — 2027",
                "Notice No: HST/2027/04 | Issued by: Hostel Administration Office",
                "1. How to Apply for Hostel Accommodation",
                "Eligible students seeking campus hostel accommodation for the Spring 2027 semester must submit an online application via the Housing Portal (https://portal.demo.edu/hostel).",
                "Hostel Application Deadline: 20 January 2027.",
                "Step 1: Log in with your university email ID and complete the Room Preference Form (Single / Twin Sharing).",
                "Step 2: Upload your signed Hostel Code of Conduct undertaking and emergency contact details.",
                "Step 3: Pay the hostel establishment fee and mess advance before room allotment is confirmed.",
            ],
            [
                "2. Required Documents for Hostel Check-In",
                "- Printed Hostel Allotment Letter downloaded from the portal",
                "- Fee payment receipt showing hostel and mess advance clearance",
                "- Valid Student ID Card and Government Photo ID",
                "- Two passport-size photographs",
                "3. Allotment & Room Change Policy",
                "First-year students are allotted shared rooms automatically upon admission confirmation. Room change requests are entertained only during the first 10 working days of the semester by submitting Form H-02 to the Chief Warden office.",
                "Hostel Office Contact: hostel.office@demo.edu | Warden Desk: Ground Floor, Kautilya Block | Phone: 040-0000-2210.",
            ],
        ],
        "effective_offset": -10,
        "expiry_offset": 180,
    },
    {
        "filename": "scholarship_notification_2027.pdf",
        "title": "Scholarship & Financial Aid Notification 2027",
        "dept_code": "SCHOL",
        "summary": "Required documents, renewal timelines, and portal submission guidelines for scholarships.",
        "pages": [
            [
                "SYNTHETIC DEMO DOCUMENT — NOT ACTUAL UNIVERSITY POLICY",
                "MERIT & NEED-BASED SCHOLARSHIP NOTIFICATION — 2027",
                "Ref: SCH/2027/02 | Issued by: Scholarship Cell",
                "1. Available Scholarship Categories",
                "The university administers Merit-cum-Means (MCM) Scholarships, SC/ST/OBC Fee Waiver Schemes, and External National Scholarship Portal (NSP) verifications.",
                "NOTE: Final eligibility decisions are made strictly by the Scholarship Review Committee. CampusAssist AI cannot approve or deny eligibility.",
                "Scholarship Application Deadline: 28 January 2027.",
            ],
            [
                "2. Required Documents for Scholarship Applications",
                "All applicants must upload clear PDF scans of the following documents on the Scholarship Portal:",
                "- Family Annual Income Certificate issued by a competent revenue authority (valid for current FY)",
                "- Latest Semester Marksheet / Grade Card showing no unresolved disciplinary hold",
                "- Valid Student ID Card and Bonafide Certificate",
                "- Bank Account Passbook front page (student's name and IFSC clearly visible)",
                "- Caste / Category Certificate (where applicable)",
                "3. Submission & Verification",
                "Hard copies of uploaded documents must be verified at the Scholarship Cell (Room B-202) within 5 working days of online submission.",
                "Contact Scholarship Cell: scholarships@demo.edu | Hours: 10:00 AM to 4:00 PM.",
            ],
        ],
        "effective_offset": -10,
        "expiry_offset": 180,
    },
    {
        "filename": "attendance_regulations_2027.pdf",
        "title": "Attendance Regulations & Correction Procedure",
        "dept_code": "ACAD",
        "summary": "Minimum attendance requirement, medical leave condonation, and discrepancy correction process.",
        "pages": [
            [
                "SYNTHETIC DEMO DOCUMENT — NOT ACTUAL UNIVERSITY POLICY",
                "ACADEMIC ATTENDANCE REGULATIONS & CORRECTION GUIDELINES",
                "Circular No: ACAD/REG/2027/07 | Issued by: Academic Department",
                "1. Minimum Attendance Requirement",
                "Students are expected to maintain a minimum of 75% attendance in each registered theory and laboratory course to remain eligible for end-semester examinations.",
                "2. Medical & Approved Duty Leave",
                "If a student misses classes due to hospitalization or university-approved representation, supporting medical certificates or duty leave letters must be submitted within 7 working days of returning to campus.",
                "Attendance Condonation Submission Deadline: 10 February 2027.",
            ],
            [
                "3. How to Correct an Attendance Discrepancy",
                "If your biometric or portal attendance shows an incorrect absence:",
                "Step 1: Contact the respective Course Instructor within 3 working days of the class date.",
                "Step 2: Submit Form AC-01 (Attendance Correction Request) along with proof of presence or approved medical certificate.",
                "Step 3: If unresolved after instructor review, raise a support ticket routed to the Academic Department.",
                "Required Documents: Student ID Card, Form AC-01, and Medical Certificate or Duty Leave Approval Letter.",
                "Contact Academic Department: academics@demo.edu | Room A-210.",
            ],
        ],
        "effective_offset": -20,
        "expiry_offset": 300,
    },
    {
        "filename": "examination_notice_spring_2027.pdf",
        "title": "Examination Schedule & Marksheet Guidelines",
        "dept_code": "EXAM",
        "summary": "Mid-semester/end-semester exam dates, hall tickets, result publication, and marksheet collection.",
        "pages": [
            [
                "SYNTHETIC DEMO DOCUMENT — NOT ACTUAL UNIVERSITY POLICY",
                "SPRING 2027 EXAMINATION NOTICE & MARKSHEET GUIDELINES",
                "Notice No: EXAM/2027/03 | Issued by: Controller of Examinations",
                "1. Key Examination Dates",
                "Mid-Semester Examination Window: 22 February 2027 to 28 February 2027.",
                "End-Semester Examination Window: 26 April 2027 to 8 May 2027.",
                "Revaluation Application Deadline: 20 May 2027.",
                "Hall tickets are released on the Exam Portal 5 days prior to the first examination paper. Students with pending fee dues or attendance holds must resolve them before downloading hall tickets.",
            ],
            [
                "2. Results, Marksheets & Transcripts",
                "Provisional results are published on the Academic Portal within 15 working days after the last examination.",
                "Physical consolidated marksheets and official transcripts can be requested online and collected from the Examination Cell (Room E-101) with a valid Student ID Card.",
                "Required Documents for Revaluation: Exam Hall Ticket copy, Revaluation Request Form, and payment receipt of Rs. 500 per course.",
                "Contact Examination Cell: exams@demo.edu | Room E-101.",
            ],
        ],
        "effective_offset": -5,
        "expiry_offset": 200,
    },
    {
        "filename": "course_registration_notice_2027.pdf",
        "title": "Course Registration Notice — Spring 2027",
        "dept_code": "ACAD",
        "summary": "Semester course registration schedule, add/drop window, and faculty advisor approval steps.",
        "pages": [
            [
                "SYNTHETIC DEMO DOCUMENT — NOT ACTUAL UNIVERSITY POLICY",
                "COURSE REGISTRATION NOTICE — SPRING 2027 SEMESTER",
                "Notice No: ACAD/CR/2027/01 | Issued by: Academic Department",
                "1. Registration Timeline",
                "Semester Course Registration begins on 2 January 2027 at 9:00 AM via the Academic ERP Portal.",
                "Regular Course Registration Deadline: 9 January 2027.",
                "Add/Drop Course Modification Window: 10 January 2027 to 18 January 2027.",
                "2. Registration Steps",
                "Step 1: Verify fee clearance status on the Student Finance Portal.",
                "Step 2: Select core courses and approved electives (recommended load: 16 to 22 credits).",
                "Step 3: Obtain digital approval from your Faculty Advisor before the deadline.",
                "Contact Academic Office: academics@demo.edu | Room A-210.",
            ],
        ],
        "effective_offset": -10,
        "expiry_offset": 180,
    },
    {
        "filename": "transport_pass_guidelines_2027.pdf",
        "title": "Campus Transport & Bus Pass Guidelines",
        "dept_code": "TRANS",
        "summary": "Bus pass application process, campus shuttle routes, fees, and renewal deadline.",
        "pages": [
            [
                "SYNTHETIC DEMO DOCUMENT — NOT ACTUAL UNIVERSITY POLICY",
                "CAMPUS TRANSPORT & SHUTTLE BUS PASS GUIDELINES — 2027",
                "Notice No: TRN/2027/05 | Issued by: Transport Department",
                "1. Bus Pass Application & Renewal",
                "Day scholars and commuting staff can apply for a semester shuttle pass covering city pick-up points to Main Campus.",
                "Transport Pass Renewal Deadline: 18 January 2027.",
                "Semester Bus Pass Fee: Rs. 6,500 (Zone A) | Rs. 8,500 (Zone B).",
                "2. Required Documents",
                "- Valid Student ID Card",
                "- Recent passport-size photograph (digital upload)",
                "- Fee payment receipt for selected transport zone",
                "3. Shuttle Timings & Lost Pass",
                "Morning buses depart major hubs between 7:15 AM and 8:00 AM. Evening return shuttles run at 5:15 PM and 6:30 PM. Lost passes can be reissued for a Rs. 200 replacement fee at the Transport Desk.",
                "Contact Transport Department: transport@demo.edu | Security & Transport Annex.",
            ],
        ],
        "effective_offset": -5,
        "expiry_offset": 200,
    },
    # An EXPIRED document to verify expired document filtering in RAG!
    {
        "filename": "fee_circular_expired_2025.pdf",
        "title": "OLD Fee Circular — Autumn 2025 (Expired)",
        "dept_code": "ACCOUNTS",
        "summary": "Expired historical circular; must NEVER be retrieved for current student queries.",
        "status": "expired",
        "effective_offset": -400,
        "expiry_offset": -180,
        "pages": [
            [
                "SYNTHETIC EXPIRED DOCUMENT — DO NOT USE",
                "AUTUMN 2025 OLD FEE CIRCULAR",
                "The old tuition fee payment deadline was 12 August 2025 with tuition fee Rs. 75,000.",
            ],
        ],
    },
]


def _render_pdf(file_path: str, title: str, pages_content: list[list[str]]) -> None:
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    doc = SimpleDocTemplate(
        file_path,
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54,
        title=title,
    )
    styles = getSampleStyleSheet()
    banner_style = ParagraphStyle(
        "Banner",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#92400e"),
        backColor=colors.HexColor("#fef3c7"),
        borderPadding=6,
        spaceAfter=12,
    )
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=8,
    )
    h2_style = ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=5,
    )

    story = []
    for p_idx, lines in enumerate(pages_content):
        for l_idx, line in enumerate(lines):
            safe = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            if "SYNTHETIC" in line and l_idx == 0:
                story.append(Paragraph(safe, banner_style))
            elif p_idx == 0 and l_idx == 1:
                story.append(Paragraph(safe, title_style))
            elif line.startswith(("1.", "2.", "3.", "4.")):
                story.append(Paragraph(safe, h2_style))
            else:
                story.append(Paragraph(safe, body_style))
        if p_idx < len(pages_content) - 1:
            story.append(PageBreak())

    doc.build(story)


def generate_sample_pdfs() -> list[dict]:
    os.makedirs(SAMPLE_DIR, exist_ok=True)
    generated = []
    for spec in SYNTHETIC_DOCS:
        out_path = os.path.join(SAMPLE_DIR, spec["filename"])
        _render_pdf(out_path, spec["title"], spec["pages"])
        generated.append({**spec, "sample_path": out_path})

    # Also generate a second-campus exclusive PDF for isolation demo/testing
    branch_pdf = os.path.join(SAMPLE_DIR, "north_campus_shuttle_2027.pdf")
    _render_pdf(
        branch_pdf,
        "North Campus Exclusive Shuttle Notice",
        [
            [
                "SYNTHETIC DEMO DOCUMENT — NORTH CAMPUS ONLY",
                "NORTH CAMPUS EXCLUSIVE SHUTTLE SCHEDULE 2027",
                "North Campus Shuttle Fee is Rs. 4,200 and operates ONLY for North Campus students between Tech Park Gate and North Block.",
            ]
        ],
    )
    return generated


def seed_if_empty() -> None:
    db = SessionLocal()
    try:
        if db.query(Campus).count() > 0:
            return
        logger.info("Database empty — seeding CampusAssist AI synthetic demonstration data...")
        _run_seed(db)
    finally:
        db.close()


def _run_seed(db) -> None:
    generated = generate_sample_pdfs()
    today = date.today()

    # Create two campuses for multi-campus isolation
    main_campus = Campus(code="IITH-MAIN", name="Main Campus — Hyderabad", city="Hyderabad", is_active=True)
    north_campus = Campus(code="IITH-NORTH", name="North Campus — Kandi Annex", city="Sangareddy", is_active=True)
    db.add_all([main_campus, north_campus])
    db.flush()

    dept_defs = [
        ("ACCOUNTS", "Accounts Department", "Tuition fees, refunds, challans, installments", "accounts.help@demo.edu", "fee,fees,tuition,payment,refund,challan,dues,receipt", 24),
        ("ACAD", "Academic Department", "Course registration, attendance corrections, curriculum", "academics@demo.edu", "attendance,course,registration,credit,elective,condonation,absent", 24),
        ("HOSTEL", "Hostel Administration", "Hostel applications, allotment, mess & maintenance", "hostel.office@demo.edu", "hostel,room,allotment,mess,warden,dorm,accommodation", 24),
        ("SCHOL", "Scholarship Cell", "Merit-cum-Means, fee waivers, NSP verification", "scholarships@demo.edu", "scholarship,financial aid,waiver,stipend,income certificate,merit", 48),
        ("EXAM", "Examination Cell", "Exam schedules, hall tickets, marksheets, revaluation", "exams@demo.edu", "exam,marksheet,result,hall ticket,revaluation,transcript,grade", 24),
        ("TRANS", "Transport Department", "Bus passes, shuttle schedules, campus parking", "transport@demo.edu", "transport,bus,shuttle,pass,route,commute", 12),
        ("ADMIT", "Admissions Office", "Admissions, orientation, migration & enrollment", "admissions@demo.edu", "admission,enrollment,orientation,migration,counseling", 48),
        ("ADMIN", "General Administration", "ID cards, bonafide certificates, general inquiries", "admin@demo.edu", "id card,bonafide,certificate,library,wifi,noc,general", 36),
    ]

    main_depts: dict[str, Department] = {}
    north_depts: dict[str, Department] = {}
    for code, name, desc, email, kw, sla in dept_defs:
        d1 = Department(campus_id=main_campus.id, code=code, name=name, description=desc, email=email, routing_keywords=kw, sla_hours=sla)
        d2 = Department(campus_id=north_campus.id, code=code, name=name, description=desc, email=email, routing_keywords=kw, sla_hours=sla)
        db.add_all([d1, d2])
        db.flush()
        main_depts[code] = d1
        north_depts[code] = d2

    # Demo Users (all use documented demo passwords)
    admin_main = User(
        name="Dr. Ananya Rao",
        email="admin@campusassist.edu",
        password_hash=hash_password("Admin@123"),
        role="admin",
        campus_id=main_campus.id,
        is_active=True,
    )
    student_main = User(
        name="Aarav Sharma",
        email="student@campusassist.edu",
        password_hash=hash_password("Student@123"),
        role="student",
        campus_id=main_campus.id,
        roll_number="CS24BTECH1042",
        program="B.Tech Computer Science",
        is_active=True,
    )
    staff_acad = User(
        name="Priya Nair",
        email="academics@campusassist.edu",
        password_hash=hash_password("Staff@123"),
        role="staff",
        campus_id=main_campus.id,
        department_id=main_depts["ACAD"].id,
        is_active=True,
    )
    staff_accounts = User(
        name="Vikram Mehta",
        email="accounts@campusassist.edu",
        password_hash=hash_password("Staff@123"),
        role="staff",
        campus_id=main_campus.id,
        department_id=main_depts["ACCOUNTS"].id,
        is_active=True,
    )
    staff_hostel = User(
        name="Kavitha Reddy",
        email="hostel@campusassist.edu",
        password_hash=hash_password("Staff@123"),
        role="staff",
        campus_id=main_campus.id,
        department_id=main_depts["HOSTEL"].id,
        is_active=True,
    )
    # North Campus users (to test multi-campus isolation)
    admin_north = User(
        name="Prof. Rohan Desai",
        email="admin.north@campusassist.edu",
        password_hash=hash_password("Admin@123"),
        role="admin",
        campus_id=north_campus.id,
        is_active=True,
    )
    student_north = User(
        name="Meera Iyer",
        email="student.north@campusassist.edu",
        password_hash=hash_password("Student@123"),
        role="student",
        campus_id=north_campus.id,
        roll_number="EE25BTECH2011",
        program="B.Tech Electrical Engineering",
        is_active=True,
    )
    db.add_all([admin_main, student_main, staff_acad, staff_accounts, staff_hostel, admin_north, student_north])
    db.commit()

    # Copy sample PDFs into uploads/ and ingest via full RAG pipeline
    for spec in generated:
        dest_name = f"seed_{spec['filename']}"
        dest_path = os.path.join(settings.upload_path, dest_name)
        shutil.copy2(spec["sample_path"], dest_path)
        doc_status = spec.get("status", "active")
        doc = Document(
            campus_id=main_campus.id,
            department_id=main_depts[spec["dept_code"]].id,
            title=spec["title"],
            filename=spec["filename"],
            file_path=dest_path,
            file_size=os.path.getsize(dest_path),
            mime_type="application/pdf",
            version=1,
            version_group_id=str(uuid.uuid4()),
            status=doc_status,
            effective_date=today + timedelta(days=spec["effective_offset"]),
            expiry_date=today + timedelta(days=spec["expiry_offset"]),
            summary=spec["summary"],
            uploaded_by=admin_main.id,
            is_synthetic=True,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        ingest_document(db, doc, supersede_previous=False)

    # Ingest North Campus exclusive document
    north_src = os.path.join(SAMPLE_DIR, "north_campus_shuttle_2027.pdf")
    north_dest = os.path.join(settings.upload_path, "seed_north_campus_shuttle_2027.pdf")
    shutil.copy2(north_src, north_dest)
    north_doc = Document(
        campus_id=north_campus.id,
        department_id=north_depts["TRANS"].id,
        title="North Campus Exclusive Shuttle Notice",
        filename="north_campus_shuttle_2027.pdf",
        file_path=north_dest,
        file_size=os.path.getsize(north_dest),
        mime_type="application/pdf",
        version=1,
        version_group_id=str(uuid.uuid4()),
        status="active",
        effective_date=today - timedelta(days=5),
        expiry_date=today + timedelta(days=180),
        summary="Exclusive to North Campus students (for multi-campus isolation verification).",
        uploaded_by=admin_north.id,
        is_synthetic=True,
    )
    db.add(north_doc)
    db.commit()
    db.refresh(north_doc)
    ingest_document(db, north_doc, supersede_previous=False)

    # Seed realistic initial tickets
    t1 = Ticket(
        ticket_number="CA-2027-10001",
        campus_id=main_campus.id,
        department_id=main_depts["ACAD"].id,
        student_id=student_main.id,
        assigned_to_id=staff_acad.id,
        category="Attendance",
        subject="Biometric attendance missing for CS202 lab",
        description="I attended the CS202 Data Structures lab on Tuesday, but the portal still displays Absent.",
        priority="high",
        status="in_progress",
        routing_confidence=0.89,
    )
    t2 = Ticket(
        ticket_number="CA-2027-10002",
        campus_id=main_campus.id,
        department_id=main_depts["ACCOUNTS"].id,
        student_id=student_main.id,
        category="Accounts",
        subject="Confirm UPI fee payment receipt reflection",
        description="I completed my Spring 2027 tuition fee payment via UPI yesterday. Portal receipt has not updated yet.",
        priority="medium",
        status="pending",
        routing_confidence=0.92,
    )
    db.add_all([t1, t2])
    db.flush()

    db.add(
        TicketComment(
            ticket_id=t1.id,
            campus_id=main_campus.id,
            author_id=staff_acad.id,
            body="Thank you for reporting this. We are verifying the lab sign-in sheet with the TA and will update you shortly.",
            is_internal=False,
        )
    )
    db.add(
        Notification(
            campus_id=main_campus.id,
            user_id=student_main.id,
            title="Welcome to CampusAssist AI",
            message="Explore verified Spring 2027 circulars or opt in to upcoming deadline reminders.",
            type="system",
        )
    )
    db.add(
        AuditLog(
            campus_id=main_campus.id,
            user_id=admin_main.id,
            action="system.seeded",
            resource_type="campus",
            resource_id=main_campus.id,
            details_json=json.dumps({"synthetic_documents": len(generated)}),
        )
    )
    db.commit()
    logger.info("Seed completed successfully.")


if __name__ == "__main__":
    from app.database.session import init_db

    init_db()
    seed_if_empty()
