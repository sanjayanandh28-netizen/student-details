import os
import re
import pandas as pd
from data_analysis import compute_kpis, get_department_summary, get_subject_averages, SUBJECT_COLS, SUBJECT_LABELS


def _find_students_in_query(query: str, df: pd.DataFrame) -> pd.DataFrame:
    q_low = query.lower()
    matched_indices = []
    for idx, row in df.iterrows():
        sid = str(row["student_id"]).lower()
        name = str(row["student_name"]).lower()
        first_name = name.split()[0]
        if sid in q_low or name in q_low or (len(first_name) >= 3 and re.search(rf"\b{re.escape(first_name)}\b", q_low)):
            matched_indices.append(idx)
    return df.loc[matched_indices] if matched_indices else pd.DataFrame()


def _format_student_profile(row: pd.Series) -> str:
    subj_scores = {SUBJECT_LABELS[c]: row[c] for c in SUBJECT_COLS}
    weakest_subj = min(subj_scores, key=subj_scores.get)
    strongest_subj = max(subj_scores, key=subj_scores.get)
    trend_diff = row["final_exam_marks"] - row["prev_sem_marks"]
    trend_str = f"+{trend_diff:.1f}" if trend_diff >= 0 else f"{trend_diff:.1f}"

    return (
        f"**{row['student_name']} ({row['student_id']})** — {row['department']} (Sem {row['semester']})\n"
        f"- **Actual Exam Marks:** {row['final_exam_marks']:.1f}% | **ML Predicted:** {row['predicted_marks']:.1f}%\n"
        f"- **Previous Sem:** {row['prev_sem_marks']:.1f}% (Trend: {trend_str}%)\n"
        f"- **Attendance:** {row['attendance_pct']:.1f}% | **Study Hours:** {row['study_hours']:.1f} hrs/day\n"
        f"- **Strongest Subject:** {strongest_subj} ({subj_scores[strongest_subj]:.0f}) | "
        f"**Needs Focus:** {weakest_subj} ({subj_scores[weakest_subj]:.0f})\n"
        f"- **Early Warning Status:** {row['support_category']} — _{row['explanation']}_"
    )


def generate_qn_ai_response(user_query: str, authorized_df: pd.DataFrame, user: dict, api_key: str = "", model_name: str = "gpt-4o-mini") -> str:
    """
    Controlled Data Retrieval & Reasoning Pipeline for qn AI:
    1. Enforces role-based authorized_df (Teachers only access their department; Admins access all).
    2. Detects intent and retrieves exact database records.
    3. Synthesizes grounded analytics without fabricating numbers.
    4. Optionally enhances natural-language phrasing if a valid LLM API key is configured.
    """
    if authorized_df.empty:
        return "No authorized student records are currently available in your scope to analyze."

    q = user_query.strip()
    q_low = q.lower()
    kpis = compute_kpis(authorized_df)
    dept_df = get_department_summary(authorized_df)
    subj_df = get_subject_averages(authorized_df)
    matched_students = _find_students_in_query(q, authorized_df)

    # Step 1: Build deterministic, database-grounded retrieval context
    retrieved_facts = []

    # Intent A: Compare two students
    if ("compare" in q_low or "vs" in q_low or "versus" in q_low) and len(matched_students) >= 2:
        s1, s2 = matched_students.iloc[0], matched_students.iloc[1]
        retrieved_facts.append(
            f"### Side-by-Side Comparison: {s1['student_name']} vs {s2['student_name']}\n\n"
            f"| Metric | {s1['student_name']} ({s1['student_id']}) | {s2['student_name']} ({s2['student_id']}) |\n"
            f"|---|---|---|\n"
            f"| Department / Sem | {s1['department']} (S{s1['semester']}) | {s2['department']} (S{s2['semester']}) |\n"
            f"| Actual Exam Marks | {s1['final_exam_marks']:.1f}% | {s2['final_exam_marks']:.1f}% |\n"
            f"| ML Predicted Marks | {s1['predicted_marks']:.1f}% | {s2['predicted_marks']:.1f}% |\n"
            f"| Attendance | {s1['attendance_pct']:.1f}% | {s2['attendance_pct']:.1f}% |\n"
            f"| Study Hours / Day | {s1['study_hours']:.1f} hrs | {s2['study_hours']:.1f} hrs |\n"
            f"| Support Status | {s1['support_category']} | {s2['support_category']} |"
        )

    # Intent B: Specific student query
    elif len(matched_students) >= 1:
        for _, row in matched_students.iterrows():
            retrieved_facts.append(_format_student_profile(row))

    # Intent C: Support / At-risk / Weak students
    elif any(w in q_low for w in ["support", "risk", "weak", "failing", "low", "improve", "warning", "attention"]):
        at_risk = authorized_df[
            (authorized_df["final_exam_marks"] < 60.0)
            | (authorized_df["attendance_pct"] < 75.0)
            | (authorized_df["support_category"] == "Needs Improvement")
        ].sort_values("final_exam_marks")

        weakest_row = subj_df.iloc[0]
        retrieved_facts.append(
            f"### Academic Support & Subject Attention Analysis\n"
            f"- **Students Flagged for Support:** {len(at_risk)} out of {kpis['total_students']} authorized students.\n"
            f"- **Lowest-Scoring Subject Overall:** **{weakest_row['Subject']}** (Class Avg: {weakest_row['Average Marks']}%)."
        )
        if not at_risk.empty:
            lines = ["\n**Students Requiring Priority Mentoring:**"]
            for _, r in at_risk.head(6).iterrows():
                lines.append(
                    f"- **{r['student_name']} ({r['student_id']})**: Exam {r['final_exam_marks']:.1f}%, "
                    f"Attendance {r['attendance_pct']:.1f}%, Study {r['study_hours']:.1f} hrs/day ({r['support_category']})"
                )
            retrieved_facts.append("\n".join(lines))

    # Intent D: Department comparison
    elif any(w in q_low for w in ["department", "dept", "branch", "highest"]):
        top_dept = dept_df.sort_values("Avg_Marks", ascending=False).iloc[0]
        lines = [
            f"### Department-Wise Academic Comparison\n"
            f"**{top_dept['department']}** leads with an average score of **{top_dept['Avg_Marks']}%** "
            f"and **{top_dept['Avg_Attendance']}%** attendance.\n"
        ]
        for _, d in dept_df.sort_values("Avg_Marks", ascending=False).iterrows():
            lines.append(
                f"- **{d['department']}** ({int(d['Students'])} students): Avg Marks **{d['Avg_Marks']}%**, "
                f"Attendance **{d['Avg_Attendance']}%**, Study **{d['Avg_Study_Hours']} hrs/day**"
            )
        retrieved_facts.append("\n".join(lines))

    # Intent E: Subject-wise analysis
    elif any(w in q_low for w in ["subject", "math", "data structure", "network", "database", "operating"]):
        lines = ["### Subject-Wise Performance Breakdown (Lowest to Highest Average)"]
        for _, s in subj_df.iterrows():
            lines.append(
                f"- **{s['Subject']}**: Avg **{s['Average Marks']}%** (Range: {s['Lowest Score']}% – {s['Highest Score']}%)"
            )
        retrieved_facts.append("\n".join(lines))

    # Intent F: General class average / dashboard summary / trends
    else:
        top_dept = dept_df.sort_values("Avg_Marks", ascending=False).iloc[0]
        weakest_subj = subj_df.iloc[0]
        corr = authorized_df["attendance_pct"].corr(authorized_df["final_exam_marks"])
        retrieved_facts.append(
            f"### Authorized Academic Summary ({user['department']} Scope)\n"
            f"- **Total Students Analyzed:** {kpis['total_students']}\n"
            f"- **Class Average Marks:** **{kpis['avg_marks']}%** | **Overall Pass Rate:** **{kpis['pass_pct']}%**\n"
            f"- **Average Attendance:** **{kpis['avg_attendance']}%** (Attendance-Marks Correlation: **r = {corr:.2f}**)\n"
            f"- **High Performers (≥80%):** {kpis['high_performers']} | **Needing Support:** {kpis['support_needed']}\n"
            f"- **Top Performing Department:** {top_dept['department']} ({top_dept['Avg_Marks']}%)\n"
            f"- **Subject Needing Most Attention:** {weakest_subj['Subject']} (Avg {weakest_subj['Average Marks']}%)"
        )

    grounded_response = "\n\n".join(retrieved_facts)

    # Step 2: Optional external LLM refinement using ONLY retrieved_facts (prevents hallucination)
    effective_key = api_key.strip() or os.getenv("OPENAI_API_KEY", "").strip()
    if effective_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=effective_key)
            system_prompt = (
                "You are qn AI, an academic analytics assistant for EduPulse. "
                "Answer the user's question strictly using ONLY the verified database facts provided below. "
                "Never invent student names, marks, or statistics not present in the context. "
                "Distinguish ML predictions from actual exam results clearly."
            )
            completion = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Verified Database Context:\n{grounded_response}\n\nUser Question: {q}"},
                ],
                temperature=0.2,
                max_tokens=450,
            )
            return completion.choices[0].message.content
        except Exception as e:
            return f"{grounded_response}\n\n*(Note: External LLM API fallback active — {str(e)})*"

    return grounded_response
