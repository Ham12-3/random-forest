from __future__ import annotations

import csv
import io
import os
import uuid
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, Depends, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.db import engine, get_db, Base
from app.models import Customer, Dataset, ModelRun, Prediction
from app import crud, schemas
from app.ml.sample_data import generate_sample_data
from app.ml.training import train_model
from app.ml.explain import compute_customer_reasons
from app.ml.actions import suggest_actions

DATA_DIR = os.getenv("DATA_DIR", "/data")
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
MODELS_DIR = os.path.join(DATA_DIR, "models")

os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)

app = FastAPI(title="Churn Early Warning System", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REQUIRED_COLUMNS = {
    "customer_id", "tenure_months", "monthly_charges", "contract_type",
    "payment_method", "support_tickets_30d", "avg_weekly_usage_hours",
    "late_payments_90d", "satisfaction_score",
}


@app.get("/health")
def health():
    return {"status": "ok"}


# ── Datasets ─────────────────────────────────────────────────────────
@app.get("/datasets", response_model=list[schemas.DatasetResponse])
def list_datasets(db: Session = Depends(get_db)):
    datasets = crud.list_datasets(db)
    return [
        schemas.DatasetResponse(
            dataset_id=d.id,
            source_type=d.source_type,
            filename=d.filename,
            row_count=d.row_count,
            created_at=d.created_at,
        )
        for d in datasets
    ]


@app.post("/datasets/upload", response_model=schemas.DatasetResponse)
def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(400, "File must be a .csv")

    content = file.file.read().decode("utf-8")
    reader = csv.DictReader(io.StringIO(content))
    fieldnames = set(reader.fieldnames or [])

    missing = REQUIRED_COLUMNS - fieldnames
    if missing:
        raise HTTPException(400, f"Missing columns: {', '.join(sorted(missing))}")

    rows = list(reader)
    if not rows:
        raise HTTPException(400, "CSV file is empty")

    # Create dataset first to get ID
    ds = crud.create_dataset(db, source_type="upload", row_count=len(rows),
                             filename=file.filename)

    # Save file
    save_path = os.path.join(UPLOADS_DIR, f"{ds.id}_{file.filename}")
    with open(save_path, "w") as f:
        f.write(content)
    ds.stored_path = save_path
    db.commit()

    # Parse rows
    parsed = []
    for row in rows:
        parsed.append({
            "customer_id": row["customer_id"],
            "tenure_months": int(row["tenure_months"]) if row.get("tenure_months") else None,
            "monthly_charges": float(row["monthly_charges"]) if row.get("monthly_charges") else None,
            "contract_type": row.get("contract_type"),
            "payment_method": row.get("payment_method"),
            "support_tickets_30d": int(row["support_tickets_30d"]) if row.get("support_tickets_30d") else None,
            "avg_weekly_usage_hours": float(row["avg_weekly_usage_hours"]) if row.get("avg_weekly_usage_hours") else None,
            "late_payments_90d": int(row["late_payments_90d"]) if row.get("late_payments_90d") else None,
            "satisfaction_score": int(row["satisfaction_score"]) if row.get("satisfaction_score") else None,
            "churn_30d": int(row["churn_30d"]) if row.get("churn_30d") else None,
        })

    crud.upsert_customers(db, parsed, ds.id)

    return schemas.DatasetResponse(
        dataset_id=ds.id,
        source_type=ds.source_type,
        filename=ds.filename,
        row_count=ds.row_count,
        created_at=ds.created_at,
    )


@app.post("/datasets/generate-sample", response_model=schemas.DatasetResponse)
def generate_sample(req: schemas.GenerateSampleRequest, db: Session = Depends(get_db)):
    df = generate_sample_data(n_rows=req.n_rows, seed=req.seed)

    # Create dataset
    ds = crud.create_dataset(db, source_type="sample", row_count=len(df))

    # Save CSV
    filename = f"sample_{ds.id}.csv"
    save_path = os.path.join(UPLOADS_DIR, filename)
    df.to_csv(save_path, index=False)
    ds.filename = filename
    ds.stored_path = save_path
    db.commit()

    # Upsert customers
    rows = df.to_dict("records")
    crud.upsert_customers(db, rows, ds.id)

    return schemas.DatasetResponse(
        dataset_id=ds.id,
        source_type=ds.source_type,
        filename=ds.filename,
        row_count=ds.row_count,
        created_at=ds.created_at,
    )


# ── Models ───────────────────────────────────────────────────────────
@app.post("/models/train", response_model=schemas.TrainResponse)
def train(req: schemas.TrainRequest, db: Session = Depends(get_db)):
    dataset = crud.get_dataset(db, req.dataset_id)
    if not dataset:
        raise HTTPException(404, "Dataset not found")

    customers = crud.get_customers_by_dataset(db, req.dataset_id)
    if not customers:
        raise HTTPException(400, "No customers found for this dataset")

    # Build dataframe
    records = []
    for c in customers:
        records.append({
            "customer_id": c.customer_id,
            "tenure_months": int(c.tenure_months) if c.tenure_months is not None else None,
            "monthly_charges": float(c.monthly_charges) if c.monthly_charges is not None else None,
            "contract_type": c.contract_type,
            "payment_method": c.payment_method,
            "support_tickets_30d": int(c.support_tickets_30d) if c.support_tickets_30d is not None else None,
            "avg_weekly_usage_hours": float(c.avg_weekly_usage_hours) if c.avg_weekly_usage_hours is not None else None,
            "late_payments_90d": int(c.late_payments_90d) if c.late_payments_90d is not None else None,
            "satisfaction_score": int(c.satisfaction_score) if c.satisfaction_score is not None else None,
            "churn_30d": int(c.churn_30d) if c.churn_30d is not None else None,
        })

    df = pd.DataFrame(records)

    if "churn_30d" not in df.columns or df["churn_30d"].isna().all():
        raise HTTPException(400, "Dataset has no churn_30d labels for training")

    # Filter rows with labels
    df_labeled = df.dropna(subset=["churn_30d"]).copy()
    if len(df_labeled) < 10:
        raise HTTPException(400, "Need at least 10 labeled rows to train")

    model_run_id = uuid.uuid4()
    model_path = os.path.join(MODELS_DIR, f"{model_run_id}.joblib")

    metrics, feature_importance = train_model(df_labeled, model_path)

    mr = crud.create_model_run(
        db,
        dataset_id=req.dataset_id,
        metrics=metrics,
        model_path=model_path,
        feature_importance=feature_importance,
    )

    return schemas.TrainResponse(
        model_run_id=mr.id,
        metrics=metrics,
        top_features=[schemas.FeatureImportance(**f) for f in feature_importance],
    )


@app.get("/models/latest", response_model=schemas.ModelRunResponse)
def latest_model(db: Session = Depends(get_db)):
    mr = crud.get_latest_model_run(db)
    if not mr:
        raise HTTPException(404, "No model runs found")
    return mr


# ── Predictions ──────────────────────────────────────────────────────
@app.post("/predict", response_model=schemas.PredictResponse)
def predict(req: schemas.PredictRequest, db: Session = Depends(get_db)):
    import joblib

    mr = crud.get_model_run(db, req.model_run_id)
    if not mr:
        raise HTTPException(404, "Model run not found")

    pipeline = joblib.load(mr.model_path)

    # Get customers
    if req.customer_ids:
        customers = [
            c for c in db.query(Customer).filter(Customer.customer_id.in_(req.customer_ids)).all()
        ]
    else:
        customers = crud.get_customers_by_dataset(db, mr.dataset_id)

    if not customers:
        raise HTTPException(400, "No customers to predict")

    # Build features dataframe
    feature_cols = [
        "tenure_months", "monthly_charges", "contract_type", "payment_method",
        "support_tickets_30d", "avg_weekly_usage_hours", "late_payments_90d",
        "satisfaction_score",
    ]
    records = []
    for c in customers:
        records.append({
            "tenure_months": int(c.tenure_months) if c.tenure_months is not None else None,
            "monthly_charges": float(c.monthly_charges) if c.monthly_charges is not None else None,
            "contract_type": c.contract_type,
            "payment_method": c.payment_method,
            "support_tickets_30d": int(c.support_tickets_30d) if c.support_tickets_30d is not None else None,
            "avg_weekly_usage_hours": float(c.avg_weekly_usage_hours) if c.avg_weekly_usage_hours is not None else None,
            "late_payments_90d": int(c.late_payments_90d) if c.late_payments_90d is not None else None,
            "satisfaction_score": int(c.satisfaction_score) if c.satisfaction_score is not None else None,
        })

    df = pd.DataFrame(records, columns=feature_cols)

    # Compute dataset medians/modes for explanation
    all_customers = crud.get_customers_by_dataset(db, mr.dataset_id)
    all_records = []
    for c in all_customers:
        all_records.append({
            "tenure_months": int(c.tenure_months) if c.tenure_months is not None else None,
            "monthly_charges": float(c.monthly_charges) if c.monthly_charges is not None else None,
            "contract_type": c.contract_type,
            "payment_method": c.payment_method,
            "support_tickets_30d": int(c.support_tickets_30d) if c.support_tickets_30d is not None else None,
            "avg_weekly_usage_hours": float(c.avg_weekly_usage_hours) if c.avg_weekly_usage_hours is not None else None,
            "late_payments_90d": int(c.late_payments_90d) if c.late_payments_90d is not None else None,
            "satisfaction_score": int(c.satisfaction_score) if c.satisfaction_score is not None else None,
        })
    df_all = pd.DataFrame(all_records, columns=feature_cols)

    # Predict probabilities
    probas = pipeline.predict_proba(df)[:, 1]

    count = 0
    for i, c in enumerate(customers):
        prob = float(probas[i])
        if prob > 0.60:
            band = "High"
        elif prob >= 0.30:
            band = "Medium"
        else:
            band = "Low"

        reasons = compute_customer_reasons(records[i], df_all)
        actions = suggest_actions(records[i], reasons)

        crud.upsert_prediction(
            db,
            customer_db_id=c.id,
            model_run_id=req.model_run_id,
            churn_probability=prob,
            risk_band=band,
            reasons=reasons,
            actions=actions,
        )
        count += 1

    return schemas.PredictResponse(count=count, model_run_id=req.model_run_id)


# ── Customers ────────────────────────────────────────────────────────
@app.get("/customers", response_model=schemas.CustomerListResponse)
def list_customers(
    risk: str | None = Query(None),
    q: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    model_run_id: uuid.UUID | None = Query(None),
    db: Session = Depends(get_db),
):
    items, total = crud.get_customers_paginated(db, model_run_id, risk, q, page, page_size)
    return schemas.CustomerListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@app.get("/customers/{customer_id}", response_model=schemas.CustomerDetail)
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    c = crud.get_customer_by_customer_id(db, customer_id)
    if not c:
        raise HTTPException(404, "Customer not found")
    return schemas.CustomerDetail(
        id=c.id,
        customer_id=c.customer_id,
        tenure_months=int(c.tenure_months) if c.tenure_months is not None else None,
        monthly_charges=float(c.monthly_charges) if c.monthly_charges is not None else None,
        contract_type=c.contract_type,
        payment_method=c.payment_method,
        support_tickets_30d=int(c.support_tickets_30d) if c.support_tickets_30d is not None else None,
        avg_weekly_usage_hours=float(c.avg_weekly_usage_hours) if c.avg_weekly_usage_hours is not None else None,
        late_payments_90d=int(c.late_payments_90d) if c.late_payments_90d is not None else None,
        satisfaction_score=int(c.satisfaction_score) if c.satisfaction_score is not None else None,
        churn_30d=int(c.churn_30d) if c.churn_30d is not None else None,
        created_at=c.created_at,
    )


@app.get("/customers/{customer_id}/prediction", response_model=schemas.PredictionDetail)
def get_customer_prediction(
    customer_id: str,
    model_run_id: uuid.UUID | None = Query(None),
    db: Session = Depends(get_db),
):
    c = crud.get_customer_by_customer_id(db, customer_id)
    if not c:
        raise HTTPException(404, "Customer not found")
    pred = crud.get_prediction_for_customer(db, c.id, model_run_id)
    if not pred:
        raise HTTPException(404, "No prediction found for this customer")
    return pred


# ── Alerts ───────────────────────────────────────────────────────────
@app.get("/alerts/high-risk", response_model=schemas.AlertsResponse)
def high_risk_alerts(
    days: int = Query(7, ge=1),
    model_run_id: uuid.UUID | None = Query(None),
    db: Session = Depends(get_db),
):
    items = crud.get_high_risk_alerts(db, days, model_run_id)
    return schemas.AlertsResponse(items=items, count=len(items))
