import os
from authentication import get_authorized_department_filter, render_login_page
from dashboard import render_dashboard
from data_analysis import SUBJECT_COLS, get_subjects_for_semester
from database import clear_ai_history, fetch_all_students_df, init_db, log_ai_message
import pandas as pd
import plotly.express as px
from prediction_model import train_and_evaluate_models
from qn_ai import generate_qn_ai_response
from reports import render_reports_page
import streamlit as st
from student_management import render_student_management

# Ensure Streamlit defaults to clean Light theme for Normal Mode
os.makedirs(".streamlit", exist_ok=True)
config_path = os.path.join(".streamlit", "config.toml")
if not os.path.exists(config_path):
  with open(config_path, "w", encoding="utf-8") as cf:
    cf.write(
        '[theme]\nbase = "light"\nprimaryColor = "#4f46e5"\nbackgroundColor ='
        ' "#ffffff"\nsecondaryBackgroundColor = "#f8fafc"\ntextColor ='
        ' "#0f172a"\n'
    )

st.set_page_config(
    page_title="Student Details",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load custom SaaS CSS (Normal Mode uses this untouched!)
try:
  with open("styles.css", "r", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
  pass

# =====================================================================
# THEME TOGGLE (Normal Mode / Dark Mode) — Compact near 'Deploy'
# =====================================================================
if "theme" not in st.session_state:
  st.session_state["theme"] = "normal"


def toggle_theme():
  st.session_state["theme"] = (
      "dark" if st.session_state["theme"] == "normal" else "normal"
  )


# Borderless button near 'Deploy' + Modern Sidebar Styling + Top Spacing Fix
st.markdown(
    """
    <style>
    [data-testid="stMainMenu"] {
        display: none !important;
    }
    .block-container {
        padding-top: 2.8rem !important;
    }
    div[data-testid="stVerticalBlock"]:has(> div.element-container span#theme-btn-marker) {
        position: fixed;
        top: 0.72rem;
        right: 5.5rem;
        z-index: 999999;
        width: auto !important;
    }
    div[data-testid="stVerticalBlock"]:has(> div.element-container span#theme-btn-marker) button,
    div[data-testid="stVerticalBlock"]:has(> div.element-container span#theme-btn-marker) button[kind="secondary"],
    div[data-testid="stVerticalBlock"]:has(> div.element-container span#theme-btn-marker) [data-testid="baseButton-secondary"] {
        background-color: transparent !important;
        background: transparent !important;
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
        padding: 0.15rem 0.45rem !important;
        min-height: 0px !important;
        height: auto !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        line-height: 1.2 !important;
        border-radius: 6px !important;
    }
    div[data-testid="stVerticalBlock"]:has(> div.element-container span#theme-btn-marker) button:hover {
        background-color: rgba(128, 128, 128, 0.18) !important;
    }

    /* --- MODERN SIDEBAR DESIGN --- */
    .sb-brand-card {
        background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%);
        padding: 16px 18px;
        border-radius: 14px;
        color: #ffffff !important;
        margin-bottom: 14px;
        box-shadow: 0 6px 16px rgba(79, 70, 229, 0.25);
    }
    .sb-brand-title {
        font-size: 1.2rem;
        font-weight: 700;
        color: #ffffff !important;
        margin: 0;
        letter-spacing: -0.01em;
    }
    .sb-brand-sub {
        font-size: 0.78rem;
        color: #e0e7ff !important;
        margin-top: 3px;
    }
    .sb-profile-box {
        background: rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.22);
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 16px;
    }
    .sb-profile-name {
        font-weight: 600;
        font-size: 0.92rem;
        margin-bottom: 4px;
    }
    .sb-profile-meta {
        font-size: 0.76rem;
        opacity: 0.85;
    }
    .sb-nav-label {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        opacity: 0.65;
        margin: 8px 0 8px 4px;
    }
    [data-testid="stSidebar"] .stButton > button {
        justify-content: flex-start !important;
        text-align: left !important;
        border-radius: 10px !important;
        padding: 0.55rem 0.9rem !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
        margin-bottom: 2px !important;
        transition: all 0.18s ease !important;
    }
    [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
        background: transparent !important;
        border: 1px solid transparent !important;
    }
    [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
        background: rgba(99, 102, 241, 0.12) !important;
        border-color: rgba(99, 102, 241, 0.25) !important;
        transform: translateX(3px);
    }
    [data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%) !important;
        color: #ffffff !important;
        border: none !important;
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3) !important;
        font-weight: 600 !important;
    }
    </style>
""",
    unsafe_allow_html=True,
)

with st.container():
  st.markdown('<span id="theme-btn-marker"></span>', unsafe_allow_html=True)
  theme_label = (
      "🌙 Dark Mode"
      if st.session_state["theme"] == "normal"
      else "☀️ Normal Mode"
  )
  st.button(theme_label, key="global_theme_toggle", on_click=toggle_theme)

# Inject Dark Mode CSS ONLY when Dark Mode is active
if st.session_state["theme"] == "dark":
  st.markdown(
      """
        <style>
        :root, .stApp {
            color-scheme: dark !important;
        }

        /* 1. Main App, Header & Sidebar */
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stMain"] .block-container {
            background-color: #0e1117 !important;
            color: #fafafa !important;
        }
        [data-testid="stSidebar"], [data-testid="stSidebar"] > div:first-child {
            background-color: #161b22 !important;
            border-right: 1px solid #30363d !important;
        }

        /* 2. Exact KPI Metric Cards from styles.css */
        .metric-card {
            background: linear-gradient(135deg, #161b22 0%, #1c2128 100%) !important;
            border: 1px solid #30363d !important;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3) !important;
        }
        .metric-title {
            color: #94a3b8 !important;
        }
        .metric-value {
            color: #ffffff !important;
        }
        .metric-sub {
            color: #34d399 !important;
        }

        /* 3. Login Page Title & All Headings/Labels */
        h1, h1 span, h2, h3, h4, h5, h6, p, label, li, td, th, strong, b,
        .stMarkdown, [data-testid="stCaptionContainer"],
        [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
            color: #fafafa !important;
            -webkit-text-fill-color: #fafafa !important;
        }

        /* 4. Sidebar Profile Box & Nav Buttons in Dark Mode */
        .sb-profile-box {
            background: #21262d !important;
            border: 1px solid #30363d !important;
        }
        [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background: transparent !important;
            color: #e2e8f0 !important;
            -webkit-text-fill-color: #e2e8f0 !important;
            border: 1px solid transparent !important;
        }
        [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
            background: #21262d !important;
            border: 1px solid #30363d !important;
        }
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%) !important;
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
        }

        /* 5. ALL Buttons (Suggested Questions, Clear Chat, Download Report) */
        div[data-testid="stButton"]:not(:has(span#theme-btn-marker)) > button,
        div[data-testid="stDownloadButton"] > button,
        button[data-testid="baseButton-secondary"],
        button[data-testid="stBaseButton-secondary"] {
            background-color: #21262d !important;
            background: #21262d !important;
            color: #fafafa !important;
            -webkit-text-fill-color: #fafafa !important;
            border: 1px solid #3b4252 !important;
            border-radius: 8px !important;
        }
        div[data-testid="stButton"]:not(:has(span#theme-btn-marker)) > button:hover,
        div[data-testid="stDownloadButton"] > button:hover {
            background-color: #30363d !important;
            border-color: #6366f1 !important;
        }
        div[data-testid="stVerticalBlock"]:has(> div.element-container span#theme-btn-marker) button {
            background: transparent !important;
            border: none !important;
        }
        [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background: transparent !important;
            border: 1px solid transparent !important;
        }
        button[kind="primary"],
        button[data-testid="stBaseButton-primaryFormSubmit"] {
            background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%) !important;
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
            border: none !important;
        }

        /* 6. DataFrame / Table Container Dark Fix */
        [data-testid="stDataFrame"] {
            background-color: #161b22 !important;
            border: 1px solid #30363d !important;
            border-radius: 10px !important;
            padding: 4px !important;
        }
        [data-testid="stDataFrame"] canvas {
            filter: invert(0.92) hue-rotate(180deg) contrast(0.95) !important;
        }

        /* 7. Disclaimer Box, Alerts & Native Metrics */
        .disclaimer-box, [data-testid="stMetric"], [data-testid="stAlert"] {
            background-color: #161b22 !important;
            border: 1px solid #30363d !important;
            color: #e2e8f0 !important;
        }

        /* 8. Plotly Charts Dark Mode */
        [data-testid="stPlotlyChart"],
        .js-plotly-plot,
        .plot-container {
            background-color: #161b22 !important;
            border: 1px solid #30363d !important;
            border-radius: 12px !important;
            padding: 4px !important;
        }
        .js-plotly-plot .plotly .main-svg,
        .js-plotly-plot .plotly .bg {
            background: transparent !important;
            fill: transparent !important;
        }
        .js-plotly-plot .plotly text {
            fill: #e2e8f0 !important;
        }
        .js-plotly-plot .plotly .gridlayer path {
            stroke: #30363d !important;
        }

        /* 9. 'Ask qn AI' Popover Button & Body */
        [data-testid="stPopover"] button,
        [data-testid="stPopover"] > div > button {
            background-color: #21262d !important;
            color: #fafafa !important;
            border: 1px solid #30363d !important;
        }
        [data-testid="stPopover"] button p,
        [data-testid="stPopover"] button span {
            color: #fafafa !important;
            -webkit-text-fill-color: #fafafa !important;
        }
        div[data-baseweb="popover"] > div,
        [data-testid="stPopoverBody"] {
            background-color: #161b22 !important;
            color: #fafafa !important;
            border: 1px solid #30363d !important;
        }

        /* 10. Text Inputs, Number Inputs, Selectboxes, Chat Input */
        .stTextInput > div > div,
        .stNumberInput > div > div,
        [data-testid="stNumberInput"] > div,
        .stSelectbox > div > div,
        [data-baseweb="select"] > div,
        [data-testid="stChatInput"] > div {
            background-color: #21262d !important;
            border: 1px solid #3b4252 !important;
            border-radius: 8px !important;
        }
        .stTextInput input,
        .stNumberInput input,
        [data-testid="stNumberInput"] input,
        [data-testid="stChatInput"] textarea,
        [data-testid="stSelectbox"] *,
        [data-baseweb="select"] *,
        [data-baseweb="select"] span,
        [data-baseweb="select"] div,
        [data-baseweb="select"] input,
        [data-baseweb="select"] svg {
            background-color: transparent !important;
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
            fill: #ffffff !important;
            opacity: 1 !important;
        }
        [data-testid="stNumberInput"] button,
        .stNumberInput button {
            background-color: #30363d !important;
            color: #ffffff !important;
            border: none !important;
        }
        [data-testid="stNumberInput"] button svg,
        .stNumberInput button svg {
            fill: #ffffff !important;
        }
        ul[data-baseweb="menu"],
        ul[data-baseweb="menu"] li {
            background-color: #161b22 !important;
            color: #ffffff !important;
        }
        ul[data-baseweb="menu"] li:hover {
            background-color: #30363d !important;
        }
        .stTextInput input::placeholder,
        [data-testid="stChatInput"] textarea::placeholder {
            color: #9ca3af !important;
            -webkit-text-fill-color: #9ca3af !important;
            opacity: 1 !important;
        }
        .stTextInput button {
            background-color: transparent !important;
            color: #d1d5db !important;
            border: none !important;
        }

        /* 11. Tabs, Forms & Expanders */
        button[data-baseweb="tab"] p {
            color: #d1d5db !important;
            -webkit-text-fill-color: #d1d5db !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] p {
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
            font-weight: 600 !important;
        }
        [data-testid="stExpander"],
        [data-testid="stForm"] {
            background-color: #161b22 !important;
            color: #ffffff !important;
            border: 1px solid #30363d !important;
        }
        </style>
    """,
      unsafe_allow_html=True,
  )

# Initialize SQLite database & seed data on first run
init_db()

if "user" not in st.session_state:
  st.session_state["user"] = None

if st.session_state["user"] is None:
  render_login_page()
  st.stop()

user = st.session_state["user"]
dept_scope = get_authorized_department_filter(user)

# Ensure ML predictions are initialized on startup
df_initial = fetch_all_students_df(dept_scope)
if (
    not df_initial.empty
    and (df_initial["support_category"] == "Not Evaluated").any()
):
  full_df = fetch_all_students_df("All")
  train_and_evaluate_models(full_df, "Random Forest")

df = fetch_all_students_df(dept_scope)

# =====================================================================
# STUDENT VIEW (Shows ONLY the logged-in student's complete details)
# =====================================================================
if user["role"] == "Student":
  my_df = df[df["student_id"] == user["student_id"]]

  with st.sidebar:
    st.markdown(
        """
            <div class="sb-brand-card">
                <div class="sb-brand-title">🎓 Student Portal</div>
                <div class="sb-brand-sub">Department of IT — Section C</div>
            </div>
            <div class="sb-profile-box">
                <div class="sb-profile-name">👤 {name}</div>
                <div class="sb-profile-meta">ID: {sid} • {dept}</div>
            </div>
        """.format(
            name=user["full_name"],
            sid=user["student_id"],
            dept=user["department"],
        ),
        unsafe_allow_html=True,
    )
    st.info("You are viewing your personal academic & ML performance profile.")
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🚪 Sign Out", use_container_width=True):
      st.session_state["user"] = None
      st.session_state["chat_messages"] = []
      st.rerun()

  if my_df.empty:
    st.error("Student record not found. Please contact your department admin.")
    st.stop()

  s = my_df.iloc[0]
  sem_subjects = get_subjects_for_semester(int(s["semester"]))
  sem_marks = [s[SUBJECT_COLS[i]] for i in range(len(sem_subjects))]

  st.title(f"Welcome, {s['student_name']} ({s['student_id']})")
  st.caption(f"Department: **{s['department']}** | Semester: **{s['semester']}**")
  st.markdown("---")

  m1, m2, m3, m4 = st.columns(4)
  m1.metric("Attendance", f"{s['attendance_pct']:.1f}%")
  m2.metric("Internal Marks", f"{s['internal_marks']:.1f} / 50")
  m3.metric("Final Exam Marks", f"{s['final_exam_marks']:.1f}%")
  m4.metric("Academic Status", f"{s['support_category']}")

  st.markdown("---")

  c_left, c_right = st.columns([1.2, 1])

  with c_left:
    st.subheader(f"Semester {s['semester']} — Subject-Wise Performance")
    subj_df = pd.DataFrame({
        "Subject": sem_subjects,
        "Marks": sem_marks,
    })
    fig_subj = px.bar(
        subj_df,
        x="Subject",
        y="Marks",
        text="Marks",
        color="Marks",
        color_continuous_scale="Blues",
        range_y=[0, 100],
    )
    fig_subj.update_traces(textposition="outside")
    fig_subj.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_subj, use_container_width=True)

  with c_right:
    st.subheader("Complete Academic Summary")
    summary_table = pd.DataFrame({
        "Parameter": [
            "Roll Number / ID",
            "Full Name",
            "Department",
            "Semester",
            "Attendance (%)",
            "Internal Marks",
            "Assignment Marks",
            "Previous Semester Marks",
            "Current Final Exam Marks",
            "Academic Status",
        ],
        "Details": [
            s["student_id"],
            s["student_name"],
            s["department"],
            str(s["semester"]),
            f"{s['attendance_pct']:.1f}%",
            f"{s['internal_marks']:.1f}",
            f"{s['assignment_marks']:.1f}",
            f"{s['prev_sem_marks']:.1f}%",
            f"{s['final_exam_marks']:.1f}%",
            s["support_category"],
        ],
    })
    st.dataframe(summary_table, use_container_width=True, hide_index=True)

  st.info(
      f"**AI Academic Diagnostic ({s['support_category']}):**"
      f" {s['explanation']}"
  )

  st.markdown("---")
  st.subheader("✨ Ask qn AI About Your Performance")
  student_q = st.text_input(
      "Ask how to improve your marks, weak subjects, or attendance:",
      placeholder="e.g. Which subject should I focus on to improve my score?",
  )
  if st.button("Ask qn AI", type="primary"):
    if student_q.strip():
      ans = generate_qn_ai_response(student_q, my_df, user, "", "gpt-4o-mini")
      st.markdown(ans)

  st.stop()


# =====================================================================
# TEACHER & ADMIN VIEW (Modern Pill Sidebar)
# =====================================================================
if "active_page" not in st.session_state:
  st.session_state["active_page"] = "Executive Dashboard"

nav_items = [
    ("Executive Dashboard", "📊"),
    ("Student Management", "👨‍🎓"),
    ("qn AI Assistant", "✨"),
    ("Academic Reports", "📑"),
]

with st.sidebar:
  st.markdown(
      f"""
        <div class="sb-brand-card">
            <div class="sb-brand-title">🎓 Student Details</div>
            <div class="sb-brand-sub">Academic Analytics Suite</div>
        </div>
        <div class="sb-profile-box">
            <div class="sb-profile-name">👤 {user['full_name']}</div>
            <div class="sb-profile-meta">Role: <b>{user['role']}</b> • {user['department']}</div>
        </div>
        <div class="sb-nav-label">Main Menu</div>
    """,
      unsafe_allow_html=True,
  )

  for label, icon in nav_items:
    is_active = st.session_state["active_page"] == label
    if st.button(
        f"{icon}  {label}",
        key=f"nav_{label}",
        use_container_width=True,
        type="primary" if is_active else "secondary",
    ):
      st.session_state["active_page"] = label
      st.rerun()

  st.markdown("---")
  with st.expander("⚙️ qn AI LLM Config"):
    api_key = st.text_input(
        "OpenAI-Compatible API Key",
        type="password",
        help="Leave blank to use built-in deterministic analytics engine.",
    )
    model_choice = st.selectbox(
        "Provider Model", ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
    )

  st.markdown("<br>", unsafe_allow_html=True)
  if st.button("🚪 Sign Out", key="admin_signout", use_container_width=True):
    st.session_state["user"] = None
    st.session_state["chat_messages"] = []
    st.session_state["active_page"] = "Executive Dashboard"
    st.rerun()

page = st.session_state["active_page"]

# Floating Quick-Access qn AI Expander at Top Right
top_l, top_r = st.columns([3, 1])
with top_r:
  with st.popover("✨ Ask qn AI", use_container_width=True):
    st.markdown("**qn AI Quick Assistant**")
    quick_q = st.text_input(
        "Ask about students, marks, or trends:", key="quick_qn_input"
    )
    if st.button("Ask", key="quick_qn_btn", type="primary"):
      if quick_q.strip():
        ans = generate_qn_ai_response(quick_q, df, user, api_key, model_choice)
        st.markdown(ans)

# Page Routing
if page == "Executive Dashboard":
  render_dashboard(df, user)

elif page == "Student Management":
  render_student_management(df, user)

elif page == "qn AI Assistant":
  st.markdown(
      """
        <div class="qn-banner">
            <h3>✨ qn AI — Intelligent Academic Analytics Assistant</h3>
            <p>Connected directly to your authorized SQLite student database. Zero fabricated statistics.</p>
        </div>
    """,
      unsafe_allow_html=True,
  )

  if "chat_messages" not in st.session_state:
    st.session_state["chat_messages"] = []

  st.markdown("**Suggested Questions:**")
  sq_cols = st.columns(4)
  suggestions = [
      "What is the average performance of the class?",
      "Which department has the highest average marks?",
      "Which students need academic support?",
      "Compare AKSHAYA S and DHAYA S",
  ]
  for idx, sug in enumerate(suggestions):
    if sq_cols[idx].button(sug, use_container_width=True):
      st.session_state["pending_prompt"] = sug

  h_col1, h_col2 = st.columns([5, 1])
  with h_col2:
    if st.button("Clear Chat", use_container_width=True):
      st.session_state["chat_messages"] = []
      clear_ai_history(user["username"])
      st.rerun()

  for msg in st.session_state["chat_messages"]:
    with st.chat_message(msg["role"]):
      st.markdown(msg["content"])

  prompt = st.chat_input(
      "Ask qn AI about student performance, subjects, attendance, or"
      " comparisons..."
  )
  if "pending_prompt" in st.session_state and st.session_state["pending_prompt"]:
    prompt = st.session_state.pop("pending_prompt")

  if prompt:
    st.session_state["chat_messages"].append(
        {"role": "user", "content": prompt}
    )
    log_ai_message(user["username"], "user", prompt)
    with st.chat_message("user"):
      st.markdown(prompt)

    with st.chat_message("assistant"):
      with st.spinner("qn AI is retrieving and analyzing authorized records..."):
        reply = generate_qn_ai_response(prompt, df, user, api_key, model_choice)
        st.markdown(reply)

    st.session_state["chat_messages"].append(
        {"role": "assistant", "content": reply}
    )
    log_ai_message(user["username"], "assistant", reply)

elif page == "Academic Reports":
  render_reports_page(df, user)