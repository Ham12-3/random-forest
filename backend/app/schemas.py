from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# --- Datasets ---
class GenerateSampleRequest(BaseModel):
    n_rows: int = Field(default=2000, ge=10, le=100000)
    seed: int = Field(default=42)


class DatasetResponse(BaseModel):
    dataset_id: uuid.UUID
    source_type: str
    filename: Optional[str] = None
    row_count: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Models ---
class TrainRequest(BaseModel):
    dataset_id: uuid.UUID


class FeatureImportance(BaseModel):
    feature: str
    importance: float


class TrainResponse(BaseModel):
    model_run_id: uuid.UUID
    metrics: dict[str, Any]
    top_features: list[FeatureImportance]


class ModelRunResponse(BaseModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    created_at: datetime
    metrics_json: Optional[dict[str, Any]] = None
    model_path: Optional[str] = None
    feature_importance_json: Optional[list[dict[str, Any]]] = None

    class Config:
        from_attributes = True


# --- Predictions ---
class PredictRequest(BaseModel):
    model_run_id: uuid.UUID
    customer_ids: Optional[list[str]] = None


class PredictResponse(BaseModel):
    count: int
    model_run_id: uuid.UUID


# --- Customers ---
class CustomerSummary(BaseModel):
    id: uuid.UUID
    customer_id: str
    tenure_months: Optional[int] = None
    monthly_charges: Optional[float] = None
    contract_type: Optional[str] = None
    payment_method: Optional[str] = None
    support_tickets_30d: Optional[int] = None
    avg_weekly_usage_hours: Optional[float] = None
    late_payments_90d: Optional[int] = None
    satisfaction_score: Optional[int] = None
    churn_30d: Optional[int] = None
    churn_probability: Optional[float] = None
    risk_band: Optional[str] = None
    top_reason: Optional[str] = None
    last_predicted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CustomerListResponse(BaseModel):
    items: list[CustomerSummary]
    total: int
    page: int
    page_size: int


class CustomerDetail(BaseModel):
    id: uuid.UUID
    customer_id: str
    tenure_months: Optional[int] = None
    monthly_charges: Optional[float] = None
    contract_type: Optional[str] = None
    payment_method: Optional[str] = None
    support_tickets_30d: Optional[int] = None
    avg_weekly_usage_hours: Optional[float] = None
    late_payments_90d: Optional[int] = None
    satisfaction_score: Optional[int] = None
    churn_30d: Optional[int] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class PredictionDetail(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    model_run_id: uuid.UUID
    churn_probability: float
    risk_band: str
    top_reasons_json: Optional[list[str]] = None
    suggested_actions_json: Optional[list[str]] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Alerts ---
class AlertCustomer(BaseModel):
    customer_id: str
    churn_probability: float
    risk_band: str
    top_reason: Optional[str] = None
    predicted_at: datetime

    class Config:
        from_attributes = True


class AlertsResponse(BaseModel):
    items: list[AlertCustomer]
    count: int
