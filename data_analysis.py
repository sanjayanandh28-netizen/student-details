import numpy as np
import pandas as pd

SEMESTER_SUBJECTS = {
    1: [
        "Engineering Mathematics I",
        "Engineering Physics",
        "Engineering Chemistry",
        "Problem Solving & Python",
        "Communicative English",
        "Engineering Graphics",
    ],
    2: [
        "Engineering Mathematics II",
        "Basic Electrical & Electronics",
        "Programming in C",
        "Digital Principles & System Design",
        "Physics for Information Science",
        "Environmental Science",
    ],
    3: [
        "Discrete Mathematics",
        "Data Structures",
        "Object Oriented Programming",
        "Digital Logic & Computer Org",
        "Database Management Systems",
        "Operating Systems",
    ],
    4: [
        "Probability & Statistics",
        "Design & Analysis of Algorithms",
        "Computer Networks",
        "Software Engineering",
        "Web Technology",
        "Microprocessors & Microcontrollers",
    ],
    5: [
        "Theory of Computation",
        "Artificial Intelligence",
        "Compiler Design",
        "Cryptography & Network Security",
        "Distributed Systems",
        "Cloud Computing",
    ],
    6: [
        "Machine Learning",
        "Mobile Computing",
        "Internet of Things",
        "Big Data Analytics",
        "Full Stack Development",
    ],
    7: [
        "Deep Learning",
        "Human Computer Interaction",
        "Cyber Forensics",
        "Software Project Management",
        "Blockchain Technology",
    ],
    8: [
        "Professional Ethics",
        "Information Retrieval",
        "DevOps & Agile Practices",
        "Project Work & Viva",
    ],
}

SUBJECT_COLS = [
    "mathematics",
    "data_structures",
    "computer_networks",
    "database_systems",
    "operating_systems",
    "subject_6",
]

SUBJECT_LABELS = {
    "mathematics": "Subject 1",
    "data_structures": "Subject 2",
    "computer_networks": "Subject 3",
    "database_systems": "Subject 4",
    "operating_systems": "Subject 5",
    "subject_6": "Subject 6",
}


def get_subjects_for_semester(sem: int) -> list:
  return SEMESTER_SUBJECTS.get(int(sem), SEMESTER_SUBJECTS[3])


def compute_kpis(df: pd.DataFrame) -> dict:
  if df.empty:
    return {
        "total_students": 0,
        "avg_marks": 0.0,
        "avg_attendance": 0.0,
        "pass_pct": 0.0,
        "high_performers": 0,
        "support_needed": 0,
    }

  total = len(df)
  avg_marks = round(float(df["final_exam_marks"].mean()), 2)
  avg_att = round(float(df["attendance_pct"].mean()), 2)
  pass_count = int((df["final_exam_marks"] >= 50.0).sum())
  pass_pct = round((pass_count / total) * 100, 1)
  high_perf = int((df["final_exam_marks"] >= 80.0).sum())
  support_needed = int(
      ((df["final_exam_marks"] < 60.0) | (df["attendance_pct"] < 75.0)).sum()
  )

  return {
      "total_students": total,
      "avg_marks": avg_marks,
      "avg_attendance": avg_att,
      "pass_pct": pass_pct,
      "high_performers": high_perf,
      "support_needed": support_needed,
  }


def get_department_summary(df: pd.DataFrame) -> pd.DataFrame:
  if df.empty:
    return pd.DataFrame()
  return (
      df.groupby("department", as_index=False)
      .agg(
          Students=("student_id", "count"),
          Avg_Marks=("final_exam_marks", "mean"),
          Avg_Attendance=("attendance_pct", "mean"),
      )
      .round(2)
  )


def get_semester_summary(df: pd.DataFrame) -> pd.DataFrame:
  if df.empty:
    return pd.DataFrame()
  return (
      df.groupby("semester", as_index=False)
      .agg(
          Students=("student_id", "count"),
          Avg_Actual_Marks=("final_exam_marks", "mean"),
          Avg_Marks=("final_exam_marks", "mean"),
          Avg_Attendance=("attendance_pct", "mean"),
      )
      .round(2)
      .sort_values("semester")
  )


def get_subject_averages(df: pd.DataFrame) -> pd.DataFrame:
  if df.empty:
    return pd.DataFrame()
  unique_sems = df["semester"].unique()
  if len(unique_sems) == 1:
    names = get_subjects_for_semester(int(unique_sems[0]))
  else:
    names = [
        "Subject 1",
        "Subject 2",
        "Subject 3",
        "Subject 4",
        "Subject 5",
        "Subject 6",
    ]

  records = []
  for idx, sub_name in enumerate(names):
    col = SUBJECT_COLS[idx]
    records.append({
        "Subject": sub_name,
        "Average Marks": round(float(df[col].mean()), 2),
        "Lowest Score": round(float(df[col].min()), 2),
        "Highest Score": round(float(df[col].max()), 2),
    })
  return pd.DataFrame(records).sort_values("Average Marks", ascending=True)