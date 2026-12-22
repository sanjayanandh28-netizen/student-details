from database import get_connection, hash_password, register_user
import streamlit as st

ROLE_ACCESS_CODES = {
    "Teacher": "pushpa01",
    "Admin": "pushpa02",
}


def authenticate_user(username: str, password: str):
  conn = get_connection()
  cur = conn.cursor()
  cur.execute(
      "SELECT user_id, username, full_name, role, department FROM users WHERE"
      " username = ? AND password_hash = ?",
      (username.strip(), hash_password(password)),
  )
  row = cur.fetchone()
  conn.close()
  if row:
    return dict(row)
  return None


def authenticate_student(student_name: str, roll_no: str):
  conn = get_connection()
  cur = conn.cursor()
  cur.execute(
      "SELECT student_id, student_name, department FROM students WHERE"
      " LOWER(TRIM(student_name)) = LOWER(?) AND UPPER(TRIM(student_id)) ="
      " UPPER(?)",
      (student_name.strip(), roll_no.strip()),
  )
  row = cur.fetchone()
  conn.close()
  if row:
    return {
        "user_id": row["student_id"],
        "username": row["student_id"],
        "full_name": row["student_name"],
        "role": "Student",
        "department": row["department"],
        "student_id": row["student_id"],
    }
  return None


def render_login_page():
  st.markdown(
      """
        <div style="max-width: 480px; margin: 40px auto 10px auto; text-align: center;">
            <h1 style="margin-bottom: 4px; color: #1e1b4b;">Student <span style="color:#4f46e5;">Details</span></h1>
            <p style="color: #64748b; font-size: 0.95rem;">Student Performance & Academic Analytics Platform</p>
        </div>
    """,
      unsafe_allow_html=True,
  )

  col1, col2, col3 = st.columns([1, 1.4, 1])
  with col2:
    tab1, tab2, tab3 = st.tabs(
        ["Student Login", "Faculty / Admin Login", "Create Faculty Account"]
    )

    with tab1:
      with st.form("student_login_form"):
        st.subheader("Student Portal Sign In")
        st.caption(
            "Enter your Name and Roll Number registered by your Faculty/Admin."
        )
        s_name = st.text_input("Student Name", placeholder="e.g. AKSHAYA S")
        roll_no = st.text_input(
            "Roll Number (Student ID)", placeholder="e.g. 25ITC01"
        )
        s_submitted = st.form_submit_button(
            "View My Academic Profile", use_container_width=True, type="primary"
        )

        if s_submitted:
          if not s_name or not roll_no:
            st.warning("Please enter both your Name and Roll Number.")
          else:
            student_user = authenticate_student(s_name, roll_no)
            if student_user:
              st.session_state["user"] = student_user
              st.session_state["chat_messages"] = []
              st.rerun()
            else:
              st.error(
                  "Student record not found. Check your Name and Roll Number"
                  " or contact your Teacher."
              )

    with tab2:
      with st.form("login_form"):
        st.subheader("Faculty / Admin Sign In")
        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input(
            "Password",
            type="password",
            value="",
            placeholder="Enter your password",
        )
        submitted = st.form_submit_button(
            "Sign In", use_container_width=True, type="primary"
        )

        if submitted:
          if not username or not password:
            st.warning("Please enter both username and password.")
          else:
            user = authenticate_user(username, password)
            if user:
              st.session_state["user"] = user
              st.session_state["chat_messages"] = []
              st.rerun()
            else:
              st.error("Invalid username or password. Please try again.")

    with tab3:
      with st.form("register_form"):
        st.subheader("Create Faculty / Admin Account")
        full_name = st.text_input("Full Name", placeholder="e.g. Prof. A. Kumar")
        new_username = st.text_input(
            "Username", placeholder="Choose a unique username"
        )
        role = st.selectbox("Role", ["Teacher", "Admin"])
        department = st.selectbox(
            "Department (Applicable for Teachers)",
            [
                "Information Technology",
                "Computer Science",
                "VLSI",
                "Electronics & Communication (ECE)",
                "Electrical & Electronics (EEE)",
                "Mechanical",
                "Civil",
            ],
        )
        access_code = st.text_input(
            "Authorization Access Keyword",
            type="password",
            value="",
            placeholder="Enter Teacher / Admin secret keyword",
        )
        new_password = st.text_input(
            "Password", type="password", value="", placeholder="Create password"
        )
        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            value="",
            placeholder="Re-enter password",
        )

        reg_submitted = st.form_submit_button(
            "Create Account", use_container_width=True, type="primary"
        )

        if reg_submitted:
          expected_code = ROLE_ACCESS_CODES.get(role, "")
          if (
              not full_name
              or not new_username
              or not new_password
              or not access_code
          ):
            st.warning("Please fill in all required fields.")
          elif access_code.strip() != expected_code:
            st.error(
                f"Invalid Authorization Keyword for {role} role. Access denied."
            )
          elif new_password != confirm_password:
            st.error("Passwords do not match.")
          else:
            success, msg = register_user(
                new_username, new_password, full_name, role, department
            )
            if success:
              st.success(msg)
            else:
              st.error(msg)


def get_authorized_department_filter(user: dict) -> str:
  if user["role"] == "Admin" or user.get("department") == "All":
    return "All"
  return user["department"]