from datetime import datetime
import hashlib
import os
import sqlite3
import pandas as pd

DB_PATH = os.path.join("data", "edupulse_academic.db")


def get_connection():
  os.makedirs("data", exist_ok=True)
  conn = sqlite3.connect(DB_PATH, check_same_thread=False)
  conn.row_factory = sqlite3.Row
  return conn


def hash_password(password: str) -> str:
  return hashlib.sha256(password.encode("utf-8")).hexdigest()


def register_user(
    username: str, password: str, full_name: str, role: str, department: str
) -> tuple[bool, str]:
  conn = get_connection()
  cur = conn.cursor()
  try:
    dept_val = "All" if role == "Admin" else department
    cur.execute(
        "INSERT INTO users (username, password_hash, full_name, role,"
        " department) VALUES (?, ?, ?, ?, ?)",
        (
            username.strip(),
            hash_password(password),
            full_name.strip(),
            role,
            dept_val,
        ),
    )
    conn.commit()
    return (
        True,
        "Account created successfully! Switch to Faculty / Admin Login tab.",
    )
  except sqlite3.IntegrityError as e:
    if "UNIQUE constraint failed" in str(e):
      return (
          False,
          "Username already exists. Please choose a different username.",
      )
    return False, f"Database error: {e}"
  finally:
    conn.close()


def init_db():
  conn = get_connection()
  cur = conn.cursor()

  cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('Admin', 'Teacher')),
            department TEXT DEFAULT 'All'
        )
    """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            student_name TEXT NOT NULL,
            department TEXT NOT NULL,
            semester INTEGER NOT NULL,
            study_hours REAL NOT NULL DEFAULT 0.0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            attendance_pct REAL NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS academic_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            internal_marks REAL NOT NULL,
            assignment_marks REAL NOT NULL,
            prev_sem_marks REAL NOT NULL,
            final_exam_marks REAL NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS subject_marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            mathematics REAL NOT NULL,
            data_structures REAL NOT NULL,
            computer_networks REAL NOT NULL,
            database_systems REAL NOT NULL,
            operating_systems REAL NOT NULL,
            subject_6 REAL NOT NULL DEFAULT 75.0,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    """)

  cur.execute("PRAGMA table_info(subject_marks)")
  cols = [row[1] for row in cur.fetchall()]
  if "subject_6" not in cols:
    cur.execute(
        "ALTER TABLE subject_marks ADD COLUMN subject_6 REAL NOT NULL DEFAULT"
        " 75.0"
    )
    cur.execute("""
            UPDATE subject_marks
            SET subject_6 = ROUND((mathematics + data_structures + computer_networks + database_systems + operating_systems) / 5.0, 1)
        """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            predicted_marks REAL NOT NULL,
            support_category TEXT NOT NULL,
            explanation TEXT NOT NULL,
            model_used TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
        )
    """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS ai_conversation_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

  cur.execute("SELECT COUNT(*) FROM students")
  if cur.fetchone()[0] == 0:
    seed_students(conn)

  conn.commit()
  conn.close()


def seed_students(conn):
  sample_data = [
      (
          "25ITC01",
          "AKSHAYA S",
          "Information Technology",
          3,
          3.7,
          81.5,
          37.3,
          19.2,
          77.1,
          76.9,
          79,
          74,
          76,
          74,
          75,
          76,
      ),
      (
          "25ITC02",
          "ANISHA SELVA CHRISTY P",
          "Information Technology",
          3,
          3.2,
          76.5,
          33.5,
          18.2,
          69.0,
          67.1,
          68,
          69,
          64,
          69,
          68,
          68,
      ),
      (
          "25ITC03",
          "ARUL SELVI P",
          "Information Technology",
          3,
          2.6,
          70.8,
          31.4,
          15.3,
          58.0,
          57.6,
          60,
          58,
          59,
          59,
          58,
          59,
      ),
      (
          "25ITC04",
          "ATCHAYA LAKSHMI B",
          "Information Technology",
          3,
          4.9,
          95.5,
          46.9,
          25.0,
          94.2,
          95.7,
          96,
          97,
          93,
          94,
          94,
          95,
      ),
      (
          "25ITC05",
          "DHANUJALAKSHMI P",
          "Information Technology",
          3,
          1.6,
          61.3,
          21.9,
          11.6,
          46.9,
          45.4,
          45,
          44,
          44,
          48,
          46,
          45,
      ),
      (
          "25ITC06",
          "DHARSHINI. V",
          "Information Technology",
          3,
          3.0,
          75.8,
          32.5,
          16.9,
          68.4,
          66.2,
          67,
          65,
          68,
          66,
          65,
          66,
      ),
      (
          "25ITC07",
          "DHAYA S",
          "Information Technology",
          3,
          4.2,
          89.0,
          42.1,
          21.8,
          84.5,
          85.0,
          86,
          84,
          85,
          87,
          83,
          85,
      ),
      (
          "25ITC08",
          "EVANGELIN JEBA SHINY J M",
          "Information Technology",
          3,
          3.9,
          86.2,
          40.0,
          20.5,
          80.1,
          81.3,
          82,
          80,
          81,
          83,
          80,
          81,
      ),
      (
          "25ITC09",
          "FATHIMA SAHANNARA M",
          "Information Technology",
          3,
          4.5,
          92.4,
          44.8,
          23.1,
          89.0,
          90.2,
          91,
          89,
          90,
          92,
          89,
          90,
      ),
      (
          "25ITC10",
          "GAYATHRI C",
          "Information Technology",
          3,
          3.5,
          80.4,
          36.2,
          18.8,
          74.0,
          75.1,
          76,
          74,
          75,
          77,
          73,
          75,
      ),
      (
          "25ITC11",
          "JOSHIKA L",
          "Information Technology",
          3,
          2.8,
          73.1,
          31.0,
          16.1,
          62.5,
          63.4,
          64,
          62,
          63,
          65,
          63,
          63,
      ),
      (
          "25ITC12",
          "KEERTHANA .G .D",
          "Information Technology",
          3,
          4.1,
          88.5,
          41.5,
          21.2,
          83.0,
          84.2,
          85,
          83,
          84,
          86,
          83,
          84,
      ),
      (
          "25ITC13",
          "LATSHANA M",
          "Information Technology",
          3,
          3.4,
          79.2,
          35.4,
          18.4,
          72.8,
          73.5,
          74,
          72,
          73,
          75,
          73,
          73,
      ),
      (
          "25ITC14",
          "MADHUMATHI . J",
          "Information Technology",
          3,
          4.6,
          93.8,
          45.5,
          23.6,
          90.4,
          91.8,
          92,
          91,
          93,
          91,
          92,
          92,
      ),
      (
          "25ITC15",
          "MAHIMA B",
          "Information Technology",
          3,
          3.1,
          77.0,
          33.8,
          17.5,
          68.9,
          69.5,
          70,
          68,
          69,
          71,
          69,
          69,
      ),
      (
          "25ITC16",
          "MEENAKSHI C",
          "Information Technology",
          3,
          3.8,
          85.0,
          39.2,
          20.1,
          78.6,
          79.4,
          80,
          78,
          79,
          81,
          79,
          79,
      ),
      (
          "25ITC17",
          "MUTHALAGU E",
          "Information Technology",
          3,
          2.2,
          68.4,
          27.8,
          14.5,
          55.0,
          54.2,
          55,
          53,
          54,
          56,
          53,
          54,
      ),
      (
          "25ITC18",
          "POOJA P",
          "Information Technology",
          3,
          4.4,
          91.2,
          43.9,
          22.7,
          87.5,
          88.6,
          89,
          88,
          90,
          87,
          89,
          89,
      ),
      (
          "25ITC19",
          "PRADHASNA . D",
          "Information Technology",
          3,
          3.6,
          82.3,
          37.5,
          19.4,
          76.0,
          76.8,
          77,
          76,
          78,
          76,
          77,
          77,
      ),
      (
          "25ITC20",
          "RIYA KIRUBA A",
          "Information Technology",
          3,
          4.0,
          87.6,
          40.8,
          21.0,
          81.5,
          82.4,
          83,
          81,
          82,
          84,
          82,
          82,
      ),
      (
          "25ITC21",
          "SAMPRITHA N B",
          "Information Technology",
          3,
          4.7,
          94.5,
          46.2,
          24.0,
          91.8,
          93.0,
          94,
          92,
          93,
          94,
          92,
          93,
      ),
      (
          "25ITC22",
          "SANTHIYA V",
          "Information Technology",
          3,
          2.9,
          74.5,
          32.0,
          16.6,
          64.8,
          65.5,
          66,
          64,
          65,
          67,
          65,
          65,
      ),
      (
          "25ITC23",
          "SASMITHA SHREE R",
          "Information Technology",
          3,
          4.3,
          90.1,
          43.0,
          22.2,
          86.0,
          87.2,
          88,
          86,
          87,
          89,
          86,
          87,
      ),
      (
          "25ITC24",
          "SIVARANJANI K S",
          "Information Technology",
          3,
          3.3,
          78.6,
          34.9,
          18.1,
          71.2,
          72.0,
          73,
          71,
          72,
          74,
          70,
          72,
      ),
      (
          "25ITC25",
          "SUBHA SRI S",
          "Information Technology",
          3,
          3.7,
          83.4,
          38.1,
          19.7,
          77.4,
          78.2,
          79,
          77,
          78,
          80,
          77,
          78,
      ),
      (
          "25ITC26",
          "SWEETYLIN JERUSHA.A",
          "Information Technology",
          3,
          4.1,
          88.0,
          41.2,
          21.3,
          82.4,
          83.5,
          84,
          82,
          83,
          85,
          83,
          83,
      ),
      (
          "25ITC27",
          "SWETHA S",
          "Information Technology",
          3,
          3.5,
          81.0,
          36.8,
          19.0,
          74.6,
          75.4,
          76,
          74,
          75,
          77,
          75,
          75,
      ),
      (
          "25ITC28",
          "VINAYINI B S",
          "Information Technology",
          3,
          3.9,
          85.8,
          39.6,
          20.4,
          79.5,
          80.6,
          81,
          79,
          80,
          82,
          81,
          81,
      ),
      (
          "25ITC29",
          "VISHALINI .R",
          "Information Technology",
          3,
          4.4,
          91.6,
          44.2,
          22.8,
          88.1,
          89.0,
          90,
          88,
          89,
          91,
          87,
          89,
      ),
      (
          "25ITC30",
          "YUVADHARSHINI K",
          "Information Technology",
          3,
          3.2,
          77.4,
          34.1,
          17.7,
          69.5,
          70.2,
          71,
          69,
          70,
          72,
          69,
          70,
      ),
      (
          "25ITC31",
          "ABISHEK MANI P.Y",
          "Information Technology",
          3,
          2.5,
          70.2,
          29.5,
          15.4,
          59.0,
          58.4,
          59,
          57,
          58,
          60,
          58,
          58,
      ),
      (
          "25ITC32",
          "AJAI KUMAR E",
          "Information Technology",
          3,
          1.9,
          64.5,
          24.8,
          13.0,
          49.8,
          48.5,
          49,
          47,
          48,
          50,
          48,
          48,
      ),
      (
          "25ITC33",
          "AKASH KUMAR A",
          "Information Technology",
          3,
          3.1,
          76.0,
          33.2,
          17.2,
          67.5,
          68.2,
          69,
          67,
          68,
          70,
          67,
          68,
      ),
      (
          "25ITC34",
          "ARAVINDPANDIYAN M",
          "Information Technology",
          3,
          2.7,
          72.4,
          30.8,
          16.0,
          61.8,
          62.5,
          63,
          61,
          62,
          64,
          62,
          62,
      ),
      (
          "25ITC35",
          "CHARAN DHEV S",
          "Information Technology",
          3,
          3.8,
          84.6,
          38.9,
          20.0,
          78.0,
          78.8,
          79,
          78,
          80,
          78,
          79,
          79,
      ),
      (
          "25ITC36",
          "CHIRADEEP K.V",
          "Information Technology",
          3,
          4.2,
          89.4,
          42.4,
          21.9,
          84.8,
          85.6,
          86,
          85,
          87,
          85,
          85,
          86,
      ),
      (
          "25ITC37",
          "DEEPAK KIRLOOSH M",
          "Information Technology",
          3,
          2.3,
          69.0,
          28.2,
          14.7,
          56.4,
          55.8,
          56,
          55,
          57,
          55,
          56,
          56,
      ),
      (
          "25ITC38",
          "DEVADHARSAN .S.S",
          "Information Technology",
          3,
          3.4,
          79.8,
          35.8,
          18.5,
          73.2,
          74.0,
          75,
          73,
          74,
          75,
          73,
          74,
      ),
      (
          "25ITC39",
          "DURAIPANDI .K",
          "Information Technology",
          3,
          1.5,
          60.2,
          21.5,
          11.4,
          46.0,
          44.2,
          44,
          43,
          45,
          44,
          45,
          44,
      ),
      (
          "25ITC40",
          "GOKULNATH K V",
          "Information Technology",
          3,
          3.6,
          82.0,
          37.2,
          19.3,
          75.5,
          76.2,
          77,
          75,
          76,
          77,
          76,
          76,
      ),
      (
          "25ITC41",
          "GOVINDHA RAJ S",
          "Information Technology",
          3,
          2.4,
          69.8,
          28.9,
          15.0,
          57.8,
          57.0,
          58,
          56,
          57,
          58,
          56,
          57,
      ),
      (
          "25ITC42",
          "GURU MUNIYANDI R",
          "Information Technology",
          3,
          2.0,
          65.4,
          25.5,
          13.4,
          51.2,
          50.4,
          51,
          49,
          50,
          52,
          50,
          50,
      ),
      (
          "25ITC43",
          "HARI KRISHNA GOKUL.M",
          "Information Technology",
          3,
          4.0,
          87.2,
          40.5,
          20.9,
          81.0,
          81.8,
          82,
          81,
          83,
          81,
          82,
          82,
      ),
      (
          "25ITC44",
          "HARIBALAN V",
          "Information Technology",
          3,
          3.0,
          75.2,
          32.4,
          16.8,
          66.0,
          66.8,
          67,
          66,
          68,
          66,
          67,
          67,
      ),
      (
          "25ITC45",
          "HARIGREEVA V",
          "Information Technology",
          3,
          3.5,
          80.8,
          36.5,
          18.9,
          74.2,
          74.9,
          75,
          74,
          76,
          74,
          75,
          75,
      ),
      (
          "25ITC46",
          "HARIHARAN I",
          "Information Technology",
          3,
          2.8,
          73.5,
          31.2,
          16.2,
          63.0,
          63.8,
          64,
          63,
          65,
          63,
          64,
          64,
      ),
      (
          "25ITC47",
          "KAVINNITHISH T S",
          "Information Technology",
          3,
          4.3,
          90.4,
          43.2,
          22.3,
          86.5,
          87.4,
          88,
          87,
          89,
          86,
          87,
          87,
      ),
      (
          "25ITC48",
          "LAKSHMANA PERUMAL R",
          "Information Technology",
          3,
          1.8,
          63.0,
          23.6,
          12.5,
          48.5,
          47.2,
          48,
          46,
          47,
          49,
          46,
          47,
      ),
      (
          "25ITC49",
          "MOHAMED RIYAS J",
          "Information Technology",
          3,
          3.3,
          78.4,
          34.8,
          18.0,
          70.8,
          71.5,
          72,
          71,
          73,
          70,
          71,
          71,
      ),
      (
          "25ITC50",
          "MUTHU JAYA SURYA M",
          "Information Technology",
          3,
          2.9,
          74.2,
          31.8,
          16.5,
          64.2,
          65.0,
          65,
          64,
          66,
          64,
          66,
          65,
      ),
      (
          "25ITC51",
          "MUTHUKRISHNAN R",
          "Information Technology",
          3,
          3.7,
          83.0,
          37.9,
          19.6,
          76.8,
          77.5,
          78,
          77,
          79,
          76,
          77,
          77,
      ),
      (
          "25ITC52",
          "RAJKUMAR S",
          "Information Technology",
          3,
          2.2,
          67.8,
          27.2,
          14.2,
          54.5,
          53.6,
          54,
          53,
          55,
          52,
          54,
          54,
      ),
      (
          "25ITC53",
          "SAAI PRANAV P M",
          "Information Technology",
          3,
          4.5,
          92.0,
          44.5,
          23.0,
          88.6,
          89.8,
          90,
          89,
          91,
          89,
          90,
          90,
      ),
      (
          "25ITC54",
          "SANJAY ANANDH L S",
          "Information Technology",
          3,
          1.7,
          64.2,
          22.5,
          12.0,
          47.1,
          45.9,
          43,
          48,
          44,
          44,
          48,
          45,
      ),
      (
          "25ITC55",
          "SERAN S",
          "Information Technology",
          3,
          2.6,
          73.7,
          30.6,
          15.2,
          57.6,
          62.7,
          60,
          64,
          63,
          64,
          64,
          63,
      ),
      (
          "25ITC56",
          "SHARVESHVARAN N",
          "Information Technology",
          3,
          3.7,
          83.7,
          39.0,
          19.0,
          74.8,
          77.4,
          76,
          78,
          77,
          78,
          77,
          77,
      ),
      (
          "25ITC57",
          "SOMESHWARAN M",
          "Information Technology",
          3,
          4.1,
          86.8,
          41.4,
          20.7,
          80.3,
          79.3,
          77,
          77,
          80,
          81,
          77,
          78,
      ),
      (
          "25ITC58",
          "TAMIL SELVAN A",
          "Information Technology",
          3,
          2.1,
          67.5,
          27.4,
          14.9,
          53.6,
          52.2,
          50,
          50,
          51,
          50,
          49,
          50,
      ),
  ]
  cur = conn.cursor()
  for row in sample_data:
    (
        sid,
        name,
        dept,
        sem,
        hrs,
        att,
        internal,
        assign,
        prev_s,
        final_e,
        m1,
        m2,
        m3,
        m4,
        m5,
        m6,
    ) = row
    cur.execute(
        "INSERT INTO students (student_id, student_name, department, semester,"
        " study_hours) VALUES (?, ?, ?, ?, ?)",
        (sid, name, dept, sem, hrs),
    )
    cur.execute(
        "INSERT INTO attendance (student_id, attendance_pct) VALUES (?, ?)",
        (sid, att),
    )
    cur.execute(
        "INSERT INTO academic_records (student_id, internal_marks,"
        " assignment_marks, prev_sem_marks, final_exam_marks) VALUES (?, ?, ?,"
        " ?, ?)",
        (sid, internal, assign, prev_s, final_e),
    )
    cur.execute(
        "INSERT INTO subject_marks (student_id, mathematics, data_structures,"
        " computer_networks, database_systems, operating_systems, subject_6)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (sid, m1, m2, m3, m4, m5, m6),
    )


def fetch_all_students_df(department_filter: str = "All") -> pd.DataFrame:
  conn = get_connection()
  query = """
        SELECT
            s.student_id,
            s.student_name,
            s.department,
            s.semester,
            s.study_hours,
            a.attendance_pct,
            ar.internal_marks,
            ar.assignment_marks,
            ar.prev_sem_marks,
            ar.final_exam_marks,
            sm.mathematics,
            sm.data_structures,
            sm.computer_networks,
            sm.database_systems,
            sm.operating_systems,
            sm.subject_6,
            COALESCE(p.predicted_marks, ar.final_exam_marks) AS predicted_marks,
            COALESCE(p.support_category, 'Not Evaluated') AS support_category,
            COALESCE(p.explanation, 'Run ML model to generate explanation.') AS explanation
        FROM students s
        JOIN attendance a ON s.student_id = a.student_id
        JOIN academic_records ar ON s.student_id = ar.student_id
        JOIN subject_marks sm ON s.student_id = sm.student_id
        LEFT JOIN predictions p ON s.student_id = p.student_id
    """
  if department_filter and department_filter != "All":
    query += " WHERE s.department = ?"
    df = pd.read_sql_query(query, conn, params=(department_filter,))
  else:
    df = pd.read_sql_query(query, conn)
  conn.close()
  return df


def upsert_student(data: dict):
  conn = get_connection()
  cur = conn.cursor()
  sid = data["student_id"].strip().upper()

  cur.execute(
      """
        INSERT INTO students (student_id, student_name, department, semester, study_hours)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(student_id) DO UPDATE SET
            student_name=excluded.student_name,
            department=excluded.department,
            semester=excluded.semester,
            study_hours=excluded.study_hours
    """,
      (
          sid,
          data["student_name"],
          data["department"],
          int(data["semester"]),
          float(data.get("study_hours", 0.0)),
      ),
  )

  cur.execute(
      """
        INSERT INTO attendance (student_id, attendance_pct)
        VALUES (?, ?)
        ON CONFLICT(student_id) DO UPDATE SET attendance_pct=excluded.attendance_pct
    """,
      (sid, float(data["attendance_pct"])),
  )

  cur.execute(
      """
        INSERT INTO academic_records (student_id, internal_marks, assignment_marks, prev_sem_marks, final_exam_marks)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(student_id) DO UPDATE SET
            internal_marks=excluded.internal_marks,
            assignment_marks=excluded.assignment_marks,
            prev_sem_marks=excluded.prev_sem_marks,
            final_exam_marks=excluded.final_exam_marks
    """,
      (
          sid,
          float(data["internal_marks"]),
          float(data["assignment_marks"]),
          float(data["prev_sem_marks"]),
          float(data["final_exam_marks"]),
      ),
  )

  cur.execute(
      """
        INSERT INTO subject_marks (student_id, mathematics, data_structures, computer_networks, database_systems, operating_systems, subject_6)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(student_id) DO UPDATE SET
            mathematics=excluded.mathematics,
            data_structures=excluded.data_structures,
            computer_networks=excluded.computer_networks,
            database_systems=excluded.database_systems,
            operating_systems=excluded.operating_systems,
            subject_6=excluded.subject_6
    """,
      (
          sid,
          float(data["mathematics"]),
          float(data["data_structures"]),
          float(data["computer_networks"]),
          float(data["database_systems"]),
          float(data["operating_systems"]),
          float(data.get("subject_6", 75.0)),
      ),
  )

  conn.commit()
  conn.close()


def delete_student(student_id: str):
  conn = get_connection()
  cur = conn.cursor()
  cur.execute("DELETE FROM predictions WHERE student_id = ?", (student_id,))
  cur.execute("DELETE FROM subject_marks WHERE student_id = ?", (student_id,))
  cur.execute(
      "DELETE FROM academic_records WHERE student_id = ?", (student_id,)
  )
  cur.execute("DELETE FROM attendance WHERE student_id = ?", (student_id,))
  cur.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
  conn.commit()
  conn.close()


def save_predictions_batch(pred_rows: list):
  conn = get_connection()
  cur = conn.cursor()
  now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  for r in pred_rows:
    cur.execute(
        """
            INSERT INTO predictions (student_id, predicted_marks, support_category, explanation, model_used, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id) DO UPDATE SET
                predicted_marks=excluded.predicted_marks,
                support_category=excluded.support_category,
                explanation=excluded.explanation,
                model_used=excluded.model_used,
                updated_at=excluded.updated_at
        """,
        (
            r["student_id"],
            r["predicted_marks"],
            r["support_category"],
            r["explanation"],
            r["model_used"],
            now,
        ),
    )
  conn.commit()
  conn.close()


def log_ai_message(username: str, role: str, message: str):
  conn = get_connection()
  cur = conn.cursor()
  cur.execute(
      "INSERT INTO ai_conversation_history (username, role, message) VALUES (?,"
      " ?, ?)",
      (username, role, message),
  )
  conn.commit()
  conn.close()


def clear_ai_history(username: str):
  conn = get_connection()
  cur = conn.cursor()
  cur.execute(
      "DELETE FROM ai_conversation_history WHERE username = ?", (username,)
  )
  conn.commit()
  conn.close()