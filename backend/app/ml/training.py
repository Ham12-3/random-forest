from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


NUMERIC_FEATURES = [
    "tenure_months",
    "monthly_charges",
    "support_tickets_30d",
    "avg_weekly_usage_hours",
    "late_payments_90d",
    "satisfaction_score",
]
CATEGORICAL_FEATURES = ["contract_type", "payment_method"]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def train_model(df: pd.DataFrame, model_path: str) -> tuple[dict, list[dict]]:
    """
    Train a Random Forest pipeline on the provided DataFrame.
    Returns (metrics_dict, feature_importance_list).
    """
    X = df[FEATURE_COLUMNS].copy()
    y = df["churn_30d"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y,
    )

    # Preprocessing pipeline
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
        ]
    )

    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=200,
                    max_depth=10,
                    min_samples_split=5,
                    min_samples_leaf=2,
                    random_state=42,
                    n_jobs=-1,
                    class_weight="balanced",
                ),
            ),
        ]
    )

    pipeline.fit(X_train, y_train)

    # Metrics
    y_pred = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, y_proba)
    report = classification_report(y_test, y_pred, output_dict=True)

    # classification_report uses string keys for class labels
    churn_key = "1"
    if churn_key not in report:
        churn_key = "1.0"
    churn_metrics = report.get(churn_key, {})

    metrics = {
        "roc_auc": round(auc, 4),
        "accuracy": round(report["accuracy"], 4),
        "precision_churn": round(churn_metrics.get("precision", 0), 4),
        "recall_churn": round(churn_metrics.get("recall", 0), 4),
        "f1_churn": round(churn_metrics.get("f1-score", 0), 4),
        "support_total": int(
            report.get("weighted avg", {}).get("support", len(y_test))
        ),
    }

    # Permutation importance
    perm_result = permutation_importance(
        pipeline,
        X_test,
        y_test,
        n_repeats=10,
        random_state=42,
        n_jobs=-1,
    )

    # Map importance back to original feature names
    importances = perm_result.importances_mean
    feature_names = FEATURE_COLUMNS
    importance_list = sorted(
        [
            {"feature": name, "importance": round(float(imp), 4)}
            for name, imp in zip(feature_names, importances)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )[:10]

    # Save pipeline
    joblib.dump(pipeline, model_path)

    return metrics, importance_list
