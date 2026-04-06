from __future__ import annotations

import random
import sqlite3
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "clinic.db"
RANDOM_SEED = 42
PATIENT_COUNT = 200
DOCTOR_COUNT = 15
APPOINTMENT_COUNT = 500
TREATMENT_COUNT = 350
INVOICE_COUNT = 300


FIRST_NAMES = [
    "Aarav",
    "Aditi",
    "Arjun",
    "Anaya",
    "Bhavya",
    "Diya",
    "Ishaan",
    "Kabir",
    "Kiara",
    "Meera",
    "Neha",
    "Nikhil",
    "Priya",
    "Rahul",
    "Riya",
    "Saanvi",
    "Siddharth",
    "Tara",
    "Vihaan",
    "Yash",
    "Zara",
    "John",
    "Jane",
    "Michael",
    "Emily",
    "Daniel",
    "Sophia",
    "Olivia",
    "Ethan",
    "Noah",
]

LAST_NAMES = [
    "Sharma",
    "Verma",
    "Patel",
    "Reddy",
    "Gupta",
    "Kapoor",
    "Nair",
    "Iyer",
    "Singh",
    "Das",
    "Mehta",
    "Joshi",
    "Brown",
    "Wilson",
    "Taylor",
    "Miller",
    "Davis",
    "Anderson",
    "Thomas",
    "Clark",
]

CITIES = [
    "Bengaluru",
    "Mumbai",
    "Delhi",
    "Hyderabad",
    "Chennai",
    "Pune",
    "Ahmedabad",
    "Kolkata",
    "Jaipur",
    "Coimbatore",
]

SPECIALIZATIONS = [
    ("Dermatology", "Skin Care"),
    ("Cardiology", "Heart Center"),
    ("Orthopedics", "Bone & Joint"),
    ("General", "Primary Care"),
    ("Pediatrics", "Child Health"),
]

TREATMENTS_BY_SPECIALIZATION = {
    "Dermatology": [
        ("Skin Consultation", (300, 1200), (15, 35)),
        ("Allergy Treatment", (600, 1800), (20, 40)),
        ("Laser Procedure", (1800, 4500), (30, 70)),
    ],
    "Cardiology": [
        ("ECG Review", (500, 1400), (20, 35)),
        ("Cardiac Consultation", (800, 2200), (25, 45)),
        ("Stress Test", (2000, 5000), (40, 80)),
    ],
    "Orthopedics": [
        ("Fracture Follow-up", (700, 1800), (20, 40)),
        ("Physio Session", (500, 1500), (30, 60)),
        ("Joint Procedure", (2200, 5000), (45, 90)),
    ],
    "General": [
        ("General Checkup", (200, 900), (10, 25)),
        ("Vaccination", (150, 700), (10, 20)),
        ("Health Screening", (800, 1800), (25, 40)),
    ],
    "Pediatrics": [
        ("Child Consultation", (250, 900), (15, 30)),
        ("Growth Assessment", (350, 1100), (20, 35)),
        ("Immunization Visit", (200, 850), (15, 25)),
    ],
}


def maybe_null(value: str, chance: float) -> str | None:
    return None if random.random() < chance else value


def random_date(start: datetime, end: datetime) -> datetime:
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=random.randint(0, seconds))


def create_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


def reset_database(connection: sqlite3.Connection) -> None:
    cursor = connection.cursor()
    cursor.executescript(
        """
        DROP TABLE IF EXISTS treatments;
        DROP TABLE IF EXISTS invoices;
        DROP TABLE IF EXISTS appointments;
        DROP TABLE IF EXISTS doctors;
        DROP TABLE IF EXISTS patients;

        CREATE TABLE patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            date_of_birth DATE,
            gender TEXT,
            city TEXT,
            registered_date DATE
        );

        CREATE TABLE doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialization TEXT,
            department TEXT,
            phone TEXT
        );

        CREATE TABLE appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            appointment_date DATETIME,
            status TEXT,
            notes TEXT,
            FOREIGN KEY (patient_id) REFERENCES patients(id),
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        );

        CREATE TABLE treatments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER NOT NULL,
            treatment_name TEXT,
            cost REAL,
            duration_minutes INTEGER,
            FOREIGN KEY (appointment_id) REFERENCES appointments(id)
        );

        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            invoice_date DATE,
            total_amount REAL,
            paid_amount REAL,
            status TEXT,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );
        """
    )
    connection.commit()


def generate_patients(now: datetime) -> list[tuple]:
    patients = []
    for index in range(PATIENT_COUNT):
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        email = maybe_null(
            f"{first_name.lower()}.{last_name.lower()}{index + 1}@example.com",
            chance=0.12,
        )
        phone = maybe_null(f"+91-9{random.randint(100000000, 999999999)}", chance=0.08)
        age = random.randint(1, 90)
        dob = (now - timedelta(days=age * 365 + random.randint(0, 364))).date().isoformat()
        gender = random.choices(["M", "F", "Other"], weights=[0.46, 0.5, 0.04], k=1)[0]
        city = random.choices(CITIES, weights=[18, 16, 15, 14, 10, 9, 7, 5, 4, 2], k=1)[0]
        registered_on = (now - timedelta(days=random.randint(5, 540))).date().isoformat()
        patients.append((first_name, last_name, email, phone, dob, gender, city, registered_on))
    return patients


def generate_doctors() -> list[tuple]:
    doctors = []
    names = [
        "Dr. Maya Iyer",
        "Dr. Rohan Kapoor",
        "Dr. Nisha Sharma",
        "Dr. Arvind Mehta",
        "Dr. Priyanka Nair",
        "Dr. Kevin Thomas",
        "Dr. Neel Patel",
        "Dr. Sarah Brown",
        "Dr. Kiran Das",
        "Dr. Asha Gupta",
        "Dr. Vivek Joshi",
        "Dr. Anjali Reddy",
        "Dr. Mehul Singh",
        "Dr. Ethan Clark",
        "Dr. Sneha Verma",
    ]
    for name, (specialization, department) in zip(names, SPECIALIZATIONS * 3):
        phone = f"+91-8{random.randint(100000000, 999999999)}"
        doctors.append((name, specialization, department, phone))
    return doctors[:DOCTOR_COUNT]


def generate_appointments(
    now: datetime,
    connection: sqlite3.Connection,
) -> list[tuple[int, int, str, str, str | None]]:
    patient_ids = [row[0] for row in connection.execute("SELECT id FROM patients").fetchall()]
    doctor_rows = connection.execute("SELECT id, specialization FROM doctors").fetchall()

    heavy_repeat_patients = random.sample(patient_ids, 45)
    appointment_weights = {
        patient_id: 8 if patient_id in heavy_repeat_patients else 2 for patient_id in patient_ids
    }
    doctor_weights = {
        doctor_id: weight
        for (doctor_id, _specialization), weight in zip(
            doctor_rows,
            [12, 10, 9, 8, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2],
        )
    }

    start = now - timedelta(days=365)
    statuses = ["Scheduled", "Completed", "Cancelled", "No-Show"]
    status_weights = [0.16, 0.64, 0.12, 0.08]
    note_templates = [
        "Follow-up visit",
        "First consultation",
        "Requested lab review",
        "Complains of recurring symptoms",
        "Routine annual check",
        "Needs repeat visit if symptoms persist",
    ]

    appointments = []
    for _ in range(APPOINTMENT_COUNT):
        patient_id = random.choices(
            population=list(appointment_weights.keys()),
            weights=list(appointment_weights.values()),
            k=1,
        )[0]
        doctor_id = random.choices(
            population=list(doctor_weights.keys()),
            weights=list(doctor_weights.values()),
            k=1,
        )[0]
        appointment_at = random_date(start, now).replace(
            hour=random.randint(8, 18),
            minute=random.choice([0, 15, 30, 45]),
            second=0,
            microsecond=0,
        )
        status = random.choices(statuses, weights=status_weights, k=1)[0]
        notes = maybe_null(random.choice(note_templates), chance=0.22)
        appointments.append(
            (
                patient_id,
                doctor_id,
                appointment_at.strftime("%Y-%m-%d %H:%M:%S"),
                status,
                notes,
            )
        )
    return appointments


def generate_treatments(connection: sqlite3.Connection) -> list[tuple]:
    completed_rows = connection.execute(
        """
        SELECT a.id, d.specialization
        FROM appointments a
        JOIN doctors d ON d.id = a.doctor_id
        WHERE a.status = 'Completed'
        ORDER BY a.appointment_date
        """
    ).fetchall()
    if len(completed_rows) >= TREATMENT_COUNT:
        selected = random.sample(completed_rows, k=TREATMENT_COUNT)
    else:
        selected = completed_rows + random.choices(
            completed_rows,
            k=TREATMENT_COUNT - len(completed_rows),
        )

    treatments = []
    for appointment_id, specialization in selected:
        treatment_name, cost_range, duration_range = random.choice(
            TREATMENTS_BY_SPECIALIZATION[specialization]
        )
        cost = round(random.uniform(*cost_range), 2)
        duration = random.randint(*duration_range)
        treatments.append((appointment_id, treatment_name, cost, duration))
    return treatments


def generate_invoices(now: datetime, connection: sqlite3.Connection) -> list[tuple]:
    patient_ids = [row[0] for row in connection.execute("SELECT id FROM patients").fetchall()]
    invoice_patients = random.choices(
        population=patient_ids,
        weights=[6 if patient_id <= 70 else 3 for patient_id in patient_ids],
        k=INVOICE_COUNT,
    )
    start = now - timedelta(days=365)
    statuses = ["Paid", "Pending", "Overdue"]
    status_weights = [0.58, 0.24, 0.18]

    invoices = []
    for patient_id in invoice_patients:
        invoice_date = random_date(start, now).date().isoformat()
        total_amount = round(random.uniform(200, 5000), 2)
        status = random.choices(statuses, weights=status_weights, k=1)[0]
        if status == "Paid":
            paid_amount = total_amount
        elif status == "Pending":
            paid_amount = round(total_amount * random.uniform(0.2, 0.8), 2)
        else:
            paid_amount = round(total_amount * random.uniform(0, 0.35), 2)
        invoices.append((patient_id, invoice_date, total_amount, paid_amount, status))
    return invoices


def insert_many(connection: sqlite3.Connection, query: str, rows: list[tuple]) -> None:
    connection.executemany(query, rows)
    connection.commit()


def print_summary(connection: sqlite3.Connection) -> None:
    tables = ["patients", "doctors", "appointments", "treatments", "invoices"]
    counts = {
        table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables
    }
    appointment_statuses = Counter(
        dict(connection.execute("SELECT status, COUNT(*) FROM appointments GROUP BY status").fetchall())
    )
    invoice_statuses = Counter(
        dict(connection.execute("SELECT status, COUNT(*) FROM invoices GROUP BY status").fetchall())
    )
    print(
        "Created "
        f"{counts['patients']} patients, "
        f"{counts['doctors']} doctors, "
        f"{counts['appointments']} appointments, "
        f"{counts['treatments']} treatments, "
        f"{counts['invoices']} invoices."
    )
    print(f"Appointment status breakdown: {dict(appointment_statuses)}")
    print(f"Invoice status breakdown: {dict(invoice_statuses)}")
    print(f"Database written to: {DB_PATH}")


def main() -> None:
    random.seed(RANDOM_SEED)
    now = datetime.now()
    connection = create_connection()
    try:
        reset_database(connection)
        patients = generate_patients(now)
        insert_many(
            connection,
            """
            INSERT INTO patients (
                first_name, last_name, email, phone, date_of_birth, gender, city, registered_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            patients,
        )

        doctors = generate_doctors()
        insert_many(
            connection,
            "INSERT INTO doctors (name, specialization, department, phone) VALUES (?, ?, ?, ?)",
            doctors,
        )

        appointments = generate_appointments(now, connection)
        insert_many(
            connection,
            """
            INSERT INTO appointments (
                patient_id, doctor_id, appointment_date, status, notes
            ) VALUES (?, ?, ?, ?, ?)
            """,
            appointments,
        )

        treatments = generate_treatments(connection)
        insert_many(
            connection,
            """
            INSERT INTO treatments (
                appointment_id, treatment_name, cost, duration_minutes
            ) VALUES (?, ?, ?, ?)
            """,
            treatments,
        )

        invoices = generate_invoices(now, connection)
        insert_many(
            connection,
            """
            INSERT INTO invoices (
                patient_id, invoice_date, total_amount, paid_amount, status
            ) VALUES (?, ?, ?, ?, ?)
            """,
            invoices,
        )

        print_summary(connection)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
