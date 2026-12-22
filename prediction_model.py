from database import save_predictions_batch
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import KFold, cross_val_score
from sklearn.tree import DecisionTreeRegressor

FEATURE_COLS = [
    "attendance_pct",
    "internal_marks",
    "assignment_marks",
    "prev_sem_marks",
    "mathematics",
    "data_structures",
    "computer_networks",
    "database_systems",
    "operating_systems",
    "subject_6",
]
TARGET_COL = "final_exam_marks"


def classify_early_warning(row: pd.Series, pred_mark: float) -> tuple[str, str]:
  reasons = []
  att = row["attendance_pct"]
  internal = row["internal_marks"]
  prev_s = row["prev_sem_marks"]

  if att < 75.0:
    reasons.append(f"attendance is {att:.1f}% (below 75% threshold)")
  if internal < 30.0:
    reasons.append(f"internal assessment score is {internal:.1f}/50")
  if pred_mark < prev_s - 4.0:
    reasons.append(
        f"projected score ({pred_mark:.1f}) dips below previous semester"
        f" ({prev_s:.1f})"
    )

  if pred_mark >= 80.0 and att >= 85.0:
    category = "Excellent Progress"
    expl = (
        f"Strong indicators across attendance ({att:.1f}%), internal marks"
        f" ({internal:.1f}/50), and subject scores."
    )
  elif pred_mark >= 68.0 and att >= 75.0:
    category = "Good Progress"
    expl = (
        f"Steady academic trajectory with {att:.1f}% attendance and"
        f" {pred_mark:.1f} projected score."
    )
  elif pred_mark >= 55.0:
    category = "Average Progress"
    detail = (
        "; ".join(reasons)
        if reasons
        else "moderate internal and assignment scores"
    )
    expl = f"Moderate standing; potential upside by addressing: {detail}."
  else:
    category = "Needs Improvement"
    detail = (
        "; ".join(reasons)
        if reasons
        else "low cumulative internal, assignment, and subject scores"
    )
    expl = f"Recommended for academic mentoring because {detail}."

  return category, expl


def train_and_evaluate_models(
    df: pd.DataFrame, selected_model_name: str = "Random Forest"
):
  if len(df) < 6:
    return (
        None,
        (
            "At least 6 student records are required to train and"
            " cross-validate ML models."
        ),
    )

  X = df[FEATURE_COLS].astype(float)
  y = df[TARGET_COL].astype(float)

  models = {
      "Linear Regression": LinearRegression(),
      "Random Forest": RandomForestRegressor(
          n_estimators=120, random_state=42, max_depth=6
      ),
      "Decision Tree": DecisionTreeRegressor(random_state=42, max_depth=5),
  }

  n_splits = min(5, len(df))
  kf = KFold(n_splits=n_splits, shuffle=True, random_state=42)

  metrics_summary = []
  trained_models = {}

  for name, model in models.items():
    cv_r2 = cross_val_score(model, X, y, cv=kf, scoring="r2")
    cv_mae = -cross_val_score(
        model, X, y, cv=kf, scoring="neg_mean_absolute_error"
    )

    model.fit(X, y)
    preds = model.predict(X)

    train_mae = mean_absolute_error(y, preds)
    train_rmse = root_mean_squared_error(y, preds)
    train_r2 = r2_score(y, preds)

    trained_models[name] = model
    metrics_summary.append({
        "Model": name,
        "CV R² (Mean)": round(float(np.mean(cv_r2)), 4),
        "CV MAE": round(float(np.mean(cv_mae)), 2),
        "In-Sample R²": round(float(train_r2), 4),
        "In-Sample MAE": round(float(train_mae), 2),
        "In-Sample RMSE": round(float(train_rmse), 2),
    })

  active_model = trained_models.get(
      selected_model_name, trained_models["Random Forest"]
  )
  final_preds = np.clip(active_model.predict(X), 0.0, 100.0)

  pred_records = []
  for idx, row in df.iterrows():
    p_val = round(float(final_preds[list(df.index).index(idx)]), 2)
    cat, expl = classify_early_warning(row, p_val)
    pred_records.append({
        "student_id": row["student_id"],
        "predicted_marks": p_val,
        "support_category": cat,
        "explanation": expl,
        "model_used": selected_model_name,
    })

  save_predictions_batch(pred_records)

  if hasattr(active_model, "feature_importances_"):
    importances = active_model.feature_importances_
  else:
    importances = np.abs(active_model.coef_) / np.sum(
        np.abs(active_model.coef_)
    )

  feat_df = pd.DataFrame({
      "Feature": [c.replace("_", " ").title() for c in FEATURE_COLS],
      "Importance": np.round(importances, 4),
  }).sort_values("Importance", ascending=True)

  return {
      "metrics_df": pd.DataFrame(metrics_summary),
      "feature_importance_df": feat_df,
      "selected_model": selected_model_name,
  }, None