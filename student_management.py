from data_analysis import SUBJECT_COLS, get_subjects_for_semester
from database import delete_student, upsert_student
import pandas as pd
import streamlit as st

ALL_DEPARTMENTS = [
    "Information Technology",
    "Computer Science",
    "VLSI",
    "Electronics & Communication (ECE)",
    "Electrical & Electronics (EEE)",
    "Mechanical",
    "Civil",
]


def render_student_management(df: pd.DataFrame, user: dict):
  st.subheader("Student Records Management")
  is_admin = user["role"] == "Admin"

  tab_list, tab_form, tab_csv = st.tabs(
      ["Directory & Profiles", "Add / Update Student", "CSV Import & Export"]
  )

  with tab_list:
    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
      search_q = st.text_input(
          "Search by Student Name or ID", placeholder="e.g. Aarav or 25ITC01"
      )
    with f2:
      depts = ["All"] + sorted(
          list(set(df["department"].unique().tolist() + ALL_DEPARTMENTS))
      )
      sel_dept = st.selectbox("Filter Department", depts)
    with f3:
      sems = ["All"] + sorted(df["semester"].unique().tolist())
      sel_sem = st.selectbox("Filter Semester", sems)

    filtered = df.copy()
    if search_q:
      q_low = search_q.lower()
      filtered = filtered[
          filtered["student_name"].str.lower().str.contains(q_low)
          | filtered["student_id"].str.lower().str.contains(q_low)
      ]
    if sel_dept != "All":
      filtered = filtered[filtered["department"] == sel_dept]
    if sel_sem != "All":
      filtered = filtered[filtered["semester"] == sel_sem]

    display_cols = [
        "student_id",
        "student_name",
        "department",
        "semester",
        "attendance_pct",
        "final_exam_marks",
        "support_category",
    ]
    st.dataframe(
        filtered[display_cols], use_container_width=True, hide_index=True
    )

    if not filtered.empty:
      st.markdown("### Inspect Student Profile")
      selected_sid = st.selectbox(
          "Select Student ID to View Full Academic Breakdown",
          filtered["student_id"].tolist(),
          format_func=lambda x: (
              f"{x} —"
              f" {filtered.loc[filtered['student_id']==x, 'student_name'].values[0]}"
          ),
      )
      s_row = filtered[filtered["student_id"] == selected_sid].iloc[0]
      sem_subjects = get_subjects_for_semester(int(s_row["semester"]))

      p1, p2, p3 = st.columns(3)
      p1.metric("Attendance", f"{s_row['attendance_pct']:.1f}%")
      p2.metric("Actual Exam Marks", f"{s_row['final_exam_marks']:.1f}%")
      p3.metric("Academic Status", f"{s_row['support_category']}")

      st.caption(
          f"**Early Warning Assessment ({s_row['support_category']}):**"
          f" {s_row['explanation']}"
      )

      subj_marks = [s_row[SUBJECT_COLS[i]] for i in range(len(sem_subjects))]
      subj_table = pd.DataFrame({
          "Subject": sem_subjects,
          "Marks (out of 100)": subj_marks,
      })
      st.table(subj_table)

      if is_admin:
        if st.button(f"Delete Student {selected_sid}", type="secondary"):
          delete_student(selected_sid)
          st.success(f"Deleted record for {selected_sid}.")
          st.rerun()

  with tab_form:
    st.markdown(
        "Enter an existing Student ID to update, or a new Student ID to create."
    )
    c1, c2, c3, c4 = st.columns(4)
    sid = c1.text_input("Student ID *", value="25ITC59")
    sname = c2.text_input("Student Name *", placeholder="Full Name")
    dept = c3.selectbox("Department", ALL_DEPARTMENTS, key="form_dept")
    sem = c4.selectbox(
        "Semester (Select to load subjects)",
        [1, 2, 3, 4, 5, 6, 7, 8],
        index=0,
        key="form_sem",
    )

    sem_sub_names = get_subjects_for_semester(sem)
    num_subs = len(sem_sub_names)

    with st.form(f"student_upsert_form_sem_{sem}"):
      c5, c6, c7, c8, c9 = st.columns(5)
      att = c5.number_input("Attendance (%)", 0.0, 100.0, 85.0)
      internal = c6.number_input("Internal (50)", 0.0, 50.0, 38.0)
      assign = c7.number_input("Assignment (25)", 0.0, 25.0, 20.0)
      prev_s = c8.number_input("Prev Sem (%)", 0.0, 100.0, 76.0)
      final_e = c9.number_input("Final Exam (%)", 0.0, 100.0, 78.0)

      st.markdown(
          f"**Semester {sem} — {num_subs} Subjects Marks (out of 100):**"
      )

      entered_marks = [75.0] * 6
      row1_cols = st.columns(min(3, num_subs))
      for i in range(min(3, num_subs)):
        entered_marks[i] = row1_cols[i].number_input(
            sem_sub_names[i], 0.0, 100.0, 78.0, key=f"sub_{sem}_{i}"
        )

      if num_subs > 3:
        row2_cols = st.columns(num_subs - 3)
        for j in range(3, num_subs):
          entered_marks[j] = row2_cols[j - 3].number_input(
              sem_sub_names[j], 0.0, 100.0, 76.0, key=f"sub_{sem}_{j}"
          )

      if st.form_submit_button("Save Student Record", type="primary"):
        if not sid.strip() or not sname.strip():
          st.error("Student ID and Student Name are required.")
        else:
          upsert_student({
              "student_id": sid,
              "student_name": sname,
              "department": dept,
              "semester": sem,
              "attendance_pct": att,
              "study_hours": 0.0,
              "internal_marks": internal,
              "assignment_marks": assign,
              "prev_sem_marks": prev_s,
              "final_exam_marks": final_e,
              "mathematics": entered_marks[0],
              "data_structures": entered_marks[1],
              "computer_networks": entered_marks[2],
              "database_systems": entered_marks[3],
              "operating_systems": entered_marks[4],
              "subject_6": entered_marks[5],
          })
          st.success(f"Saved student record for {sname} ({sid.upper()}).")
          st.rerun()

  with tab_csv:
    st.markdown("### Export Academic Dataset")
    export_df = df.drop(
        columns=["study_hours", "predicted_marks"], errors="ignore"
    )
    csv_bytes = export_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Academic Records (CSV)",
        data=csv_bytes,
        file_name="edupulse_academic_records.csv",
        mime="text/csv",
    )

    st.markdown("---")
    st.markdown("### Bulk Import Students via CSV")
    st.caption(
        "Required columns: `student_id, student_name, department, semester,"
        " attendance_pct, internal_marks, assignment_marks, prev_sem_marks,"
        " final_exam_marks, mathematics, data_structures, computer_networks,"
        " database_systems, operating_systems, subject_6`"
    )
    uploaded = st.file_uploader("Upload Student CSV", type=["csv"])
    if uploaded is not None:
      try:
        imp_df = pd.read_csv(uploaded)
        if "study_hours" not in imp_df.columns:
          imp_df["study_hours"] = 0.0
        if "subject_6" not in imp_df.columns:
          imp_df["subject_6"] = 75.0
        count = 0
        for _, r in imp_df.iterrows():
          upsert_student(r.to_dict())
          count += 1
        st.success(f"Successfully imported/updated {count} student records.")
        st.rerun()
      except Exception as e:
        st.error(f"CSV Import Error: {e}")