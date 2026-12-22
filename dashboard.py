from data_analysis import (
    compute_kpis,
    get_department_summary,
    get_semester_summary,
    get_subject_averages,
)
import pandas as pd
import plotly.express as px
from prediction_model import train_and_evaluate_models
import streamlit as st


def render_dashboard(df: pd.DataFrame, user: dict):
  st.title("Executive Academic Analytics Dashboard")
  st.caption(
      f"Logged in as **{user['full_name']}** ({user['role']}) | Authorized"
      f" Scope: **{user['department']}**"
  )

  if df.empty:
    st.warning("No student records found for your authorized scope.")
    return

  # KPI Cards
  kpis = compute_kpis(df)
  c1, c2, c3, c4, c5 = st.columns(5)
  with c1:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Total Students</div>
            <div class="metric-value">{kpis['total_students']}</div>
            <div class="metric-sub">Active Enrolled</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
  with c2:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Average Score</div>
            <div class="metric-value">{kpis['avg_marks']}%</div>
            <div class="metric-sub">Final Exam Mean</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
  with c3:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Avg Attendance</div>
            <div class="metric-value">{kpis['avg_attendance']}%</div>
            <div class="metric-sub">Class Presence</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
  with c4:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Pass Rate</div>
            <div class="metric-value">{kpis['pass_pct']}%</div>
            <div class="metric-sub">≥ 50% Threshold</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
  with c5:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Support Needed</div>
            <div class="metric-value">{kpis['support_needed']}</div>
            <div class="metric-sub">Early Warning Flag</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

  st.markdown("---")

  # Row 1: Department & Semester Trends
  col_a, col_b = st.columns(2)

  with col_a:
    st.subheader("Department Performance Overview")
    dept_df = get_department_summary(df)
    fig_dept = px.bar(
        dept_df,
        x="department",
        y=["Avg_Marks", "Avg_Attendance"],
        barmode="group",
        labels={"value": "Score / %", "department": "Department"},
        color_discrete_sequence=["#4f46e5", "#10b981"],
    )
    fig_dept.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_dept, use_container_width=True)

  with col_b:
    st.subheader("Semester-Wise Performance & Attendance Trend")
    sem_df = get_semester_summary(df)
    fig_sem = px.line(
        sem_df,
        x="semester",
        y=["Avg_Actual_Marks", "Avg_Attendance"],
        markers=True,
        labels={"value": "Score / Percentage", "semester": "Semester"},
        color_discrete_sequence=["#6366f1", "#f59e0b"],
    )
    fig_sem.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_sem, use_container_width=True)

  # Row 2: Subject Difficulty & Early Warning Distribution
  col_c, col_d = st.columns(2)

  with col_c:
    st.subheader("Subject-Wise Average Performance")
    subj_df = get_subject_averages(df)
    fig_subj = px.bar(
        subj_df,
        x="Average Marks",
        y="Subject",
        orientation="h",
        text="Average Marks",
        color="Average Marks",
        color_continuous_scale="Blues",
        range_x=[0, 100],
    )
    fig_subj.update_traces(textposition="outside")
    fig_subj.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_subj, use_container_width=True)

  with col_d:
    st.subheader("Academic Support Category Distribution")
    cat_df = df["support_category"].value_counts().reset_index()
    cat_df.columns = ["Category", "Count"]
    fig_cat = px.pie(
        cat_df,
        names="Category",
        values="Count",
        hole=0.45,
        color="Category",
        color_discrete_map={
            "Excellent Progress": "#10b981",
            "Good Progress": "#3b82f6",
            "Average Progress": "#f59e0b",
            "Needs Improvement": "#ef4444",
        },
    )
    fig_cat.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_cat, use_container_width=True)

  st.markdown("---")

  # ML Model Training & Evaluation Section
  st.subheader("🤖 Machine Learning Model Evaluation & Early Warning Engine")
  m_col1, m_col2 = st.columns([2, 1])
  with m_col1:
    selected_model = st.selectbox(
        "Select Active ML Algorithm for Early Warning Diagnostics",
        ["Random Forest", "Linear Regression", "Decision Tree"],
    )
  with m_col2:
    st.markdown("<br>", unsafe_allow_html=True)
    retrain_btn = st.button(
        "Retrain & Update Diagnostics", type="primary", use_container_width=True
    )

  if retrain_btn or "ml_results" not in st.session_state:
    res, err = train_and_evaluate_models(df, selected_model)
    if err:
      st.warning(err)
    else:
      st.session_state["ml_results"] = res
      if retrain_btn:
        st.success(
            f"Successfully trained {selected_model} and updated student"
            " early-warning profiles!"
        )
        st.rerun()

  if "ml_results" in st.session_state and st.session_state["ml_results"]:
    ml_res = st.session_state["ml_results"]
    r1, r2 = st.columns([1.2, 1])
    with r1:
      st.markdown("**Cross-Validation & Model Accuracy Metrics**")
      st.dataframe(
          ml_res["metrics_df"], use_container_width=True, hide_index=True
      )
    with r2:
      st.markdown("**Key Academic Feature Importance**")
      fig_feat = px.bar(
          ml_res["feature_importance_df"],
          x="Importance",
          y="Feature",
          orientation="h",
          color_discrete_sequence=["#4f46e5"],
      )
      fig_feat.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10))
      st.plotly_chart(fig_feat, use_container_width=True)