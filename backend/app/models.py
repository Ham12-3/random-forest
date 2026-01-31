import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Numeric, Text, DateTime, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.db import Base


def utcnow():
    return datetime.now(timezone.utc)


class Customer(Base):
    __tablename__ = "customers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(Text, unique=True, nullable=False, index=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=True)
    tenure_months = Column(Integer, nullable=True)
    monthly_charges = Column(Numeric, nullable=True)
    contract_type = Column(Text, nullable=True)
    payment_method = Column(Text, nullable=True)
    support_tickets_30d = Column(Integer, nullable=True)
    avg_weekly_usage_hours = Column(Numeric, nullable=True)
    late_payments_90d = Column(Integer, nullable=True)
    satisfaction_score = Column(Integer, nullable=True)
    churn_30d = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    predictions = relationship("Prediction", back_populates="customer")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_type = Column(Text, nullable=False)  # "upload" or "sample"
    filename = Column(Text, nullable=True)
    stored_path = Column(Text, nullable=True)
    row_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    customers = relationship("Customer", backref="dataset")
    model_runs = relationship("ModelRun", back_populates="dataset")


class ModelRun(Base):
    __tablename__ = "model_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    metrics_json = Column(JSONB, nullable=True)
    model_path = Column(Text, nullable=True)
    feature_importance_json = Column(JSONB, nullable=True)

    dataset = relationship("Dataset", back_populates="model_runs")
    predictions = relationship("Prediction", back_populates="model_run")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    model_run_id = Column(UUID(as_uuid=True), ForeignKey("model_runs.id"), nullable=False)
    churn_probability = Column(Numeric, nullable=False)
    risk_band = Column(Text, nullable=False)
    top_reasons_json = Column(JSONB, nullable=True)
    suggested_actions_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    customer = relationship("Customer", back_populates="predictions")
    model_run = relationship("ModelRun", back_populates="predictions")
