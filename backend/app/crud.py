from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, desc
from sqlalchemy.orm import Session

from app.models import Customer, Dataset, ModelRun, Prediction


def upsert_customers(db: Session, rows: list[dict], dataset_id: uuid.UUID) -> int:
    """Insert or update customers from a list of dicts. Returns count."""
    count = 0
    for row in rows:
        cid = str(row["customer_id"])
        existing = db.query(Customer).filter(Customer.customer_id == cid).first()
        if existing:
            for k, v in row.items():
                if k != "customer_id":
                    setattr(existing, k, v)
            existing.dataset_id = dataset_id
        else:
            customer = Customer(
                customer_id=cid,
                dataset_id=dataset_id,
                tenure_months=row.get("tenure_months"),
                monthly_charges=row.get("monthly_charges"),
                contract_type=row.get("contract_type"),
                payment_method=row.get("payment_method"),
                support_tickets_30d=row.get("support_tickets_30d"),
                avg_weekly_usage_hours=row.get("avg_weekly_usage_hours"),
                late_payments_90d=row.get("late_payments_90d"),
                satisfaction_score=row.get("satisfaction_score"),
                churn_30d=row.get("churn_30d"),
            )
            db.add(customer)
        count += 1
    db.commit()
    return count


def create_dataset(db: Session, source_type: str, row_count: int,
                   filename: str | None = None, stored_path: str | None = None) -> Dataset:
    ds = Dataset(
        source_type=source_type,
        filename=filename,
        stored_path=stored_path,
        row_count=row_count,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


def list_datasets(db: Session) -> list[Dataset]:
    return db.query(Dataset).order_by(desc(Dataset.created_at)).all()


def get_dataset(db: Session, dataset_id: uuid.UUID) -> Dataset | None:
    return db.query(Dataset).filter(Dataset.id == dataset_id).first()


def get_customers_by_dataset(db: Session, dataset_id: uuid.UUID) -> list[Customer]:
    return db.query(Customer).filter(Customer.dataset_id == dataset_id).all()


def create_model_run(db: Session, dataset_id: uuid.UUID, metrics: dict,
                     model_path: str, feature_importance: list[dict]) -> ModelRun:
    mr = ModelRun(
        dataset_id=dataset_id,
        metrics_json=metrics,
        model_path=model_path,
        feature_importance_json=feature_importance,
    )
    db.add(mr)
    db.commit()
    db.refresh(mr)
    return mr


def get_model_run(db: Session, model_run_id: uuid.UUID) -> ModelRun | None:
    return db.query(ModelRun).filter(ModelRun.id == model_run_id).first()


def get_latest_model_run(db: Session) -> ModelRun | None:
    return db.query(ModelRun).order_by(desc(ModelRun.created_at)).first()


def upsert_prediction(db: Session, customer_db_id: uuid.UUID, model_run_id: uuid.UUID,
                       churn_probability: float, risk_band: str,
                       reasons: list[str], actions: list[str]) -> Prediction:
    existing = db.query(Prediction).filter(
        Prediction.customer_id == customer_db_id,
        Prediction.model_run_id == model_run_id,
    ).first()
    if existing:
        existing.churn_probability = churn_probability
        existing.risk_band = risk_band
        existing.top_reasons_json = reasons
        existing.suggested_actions_json = actions
        existing.created_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(existing)
        return existing
    pred = Prediction(
        customer_id=customer_db_id,
        model_run_id=model_run_id,
        churn_probability=churn_probability,
        risk_band=risk_band,
        top_reasons_json=reasons,
        suggested_actions_json=actions,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred


def get_customers_paginated(
    db: Session,
    model_run_id: uuid.UUID | None,
    risk: str | None,
    q: str | None,
    page: int,
    page_size: int,
):
    """Return customers with their latest prediction info."""
    # Get model run to filter predictions
    if model_run_id is None:
        mr = get_latest_model_run(db)
        if mr:
            model_run_id = mr.id

    query = db.query(Customer)

    if q:
        query = query.filter(Customer.customer_id.ilike(f"%{q}%"))

    # Join with predictions if we have a model run
    if model_run_id:
        query = query.outerjoin(
            Prediction,
            (Prediction.customer_id == Customer.id) & (Prediction.model_run_id == model_run_id)
        )
        if risk:
            query = query.filter(Prediction.risk_band == risk)
    elif risk:
        # No model run and risk filter requested - return empty
        return [], 0

    total = query.count()
    customers = query.order_by(Customer.customer_id).offset((page - 1) * page_size).limit(page_size).all()

    # Enrich with prediction data
    results = []
    for c in customers:
        pred = None
        if model_run_id:
            pred = db.query(Prediction).filter(
                Prediction.customer_id == c.id,
                Prediction.model_run_id == model_run_id
            ).first()

        results.append({
            "id": c.id,
            "customer_id": c.customer_id,
            "tenure_months": c.tenure_months,
            "monthly_charges": float(c.monthly_charges) if c.monthly_charges is not None else None,
            "contract_type": c.contract_type,
            "payment_method": c.payment_method,
            "support_tickets_30d": c.support_tickets_30d,
            "avg_weekly_usage_hours": float(c.avg_weekly_usage_hours) if c.avg_weekly_usage_hours is not None else None,
            "late_payments_90d": c.late_payments_90d,
            "satisfaction_score": c.satisfaction_score,
            "churn_30d": c.churn_30d,
            "churn_probability": float(pred.churn_probability) if pred else None,
            "risk_band": pred.risk_band if pred else None,
            "top_reason": pred.top_reasons_json[0] if pred and pred.top_reasons_json else None,
            "last_predicted_at": pred.created_at if pred else None,
        })

    return results, total


def get_customer_by_customer_id(db: Session, customer_id: str) -> Customer | None:
    return db.query(Customer).filter(Customer.customer_id == customer_id).first()


def get_prediction_for_customer(db: Session, customer_db_id: uuid.UUID,
                                 model_run_id: uuid.UUID | None = None) -> Prediction | None:
    if model_run_id:
        return db.query(Prediction).filter(
            Prediction.customer_id == customer_db_id,
            Prediction.model_run_id == model_run_id,
        ).first()
    return db.query(Prediction).filter(
        Prediction.customer_id == customer_db_id
    ).order_by(desc(Prediction.created_at)).first()


def get_high_risk_alerts(db: Session, days: int = 7,
                          model_run_id: uuid.UUID | None = None) -> list[dict]:
    if model_run_id is None:
        mr = get_latest_model_run(db)
        if mr:
            model_run_id = mr.id
        else:
            return []

    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    preds = db.query(Prediction).filter(
        Prediction.model_run_id == model_run_id,
        Prediction.risk_band == "High",
        Prediction.created_at >= cutoff,
    ).all()

    results = []
    for p in preds:
        customer = db.query(Customer).filter(Customer.id == p.customer_id).first()
        if customer:
            results.append({
                "customer_id": customer.customer_id,
                "churn_probability": float(p.churn_probability),
                "risk_band": p.risk_band,
                "top_reason": p.top_reasons_json[0] if p.top_reasons_json else None,
                "predicted_at": p.created_at,
            })
    return results
