const BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json();
}

/* ---------- Types ---------- */

export interface DatasetResponse {
  dataset_id: string;
  source_type: string;
  filename: string | null;
  row_count: number;
  created_at: string;
}

export interface FeatureImportance {
  feature: string;
  importance: number;
}

export interface TrainResponse {
  model_run_id: string;
  metrics: Record<string, number>;
  top_features: FeatureImportance[];
}

export interface PredictResponse {
  count: number;
  model_run_id: string;
}

export interface CustomerSummary {
  id: string;
  customer_id: string;
  tenure_months: number | null;
  monthly_charges: number | null;
  contract_type: string | null;
  payment_method: string | null;
  support_tickets_30d: number | null;
  avg_weekly_usage_hours: number | null;
  late_payments_90d: number | null;
  satisfaction_score: number | null;
  churn_30d: number | null;
  churn_probability: number | null;
  risk_band: string | null;
  top_reason: string | null;
  last_predicted_at: string | null;
}

export interface CustomerListResponse {
  items: CustomerSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface CustomerDetail {
  id: string;
  customer_id: string;
  tenure_months: number | null;
  monthly_charges: number | null;
  contract_type: string | null;
  payment_method: string | null;
  support_tickets_30d: number | null;
  avg_weekly_usage_hours: number | null;
  late_payments_90d: number | null;
  satisfaction_score: number | null;
  churn_30d: number | null;
  created_at: string | null;
}

export interface PredictionDetail {
  id: string;
  customer_id: string;
  model_run_id: string;
  churn_probability: number;
  risk_band: string;
  top_reasons_json: string[] | null;
  suggested_actions_json: string[] | null;
  created_at: string;
}

export interface AlertCustomer {
  customer_id: string;
  churn_probability: number;
  risk_band: string;
  top_reason: string | null;
  predicted_at: string;
}

export interface AlertsResponse {
  items: AlertCustomer[];
  count: number;
}

export interface ModelRunResponse {
  id: string;
  dataset_id: string;
  created_at: string;
  metrics_json: Record<string, unknown> | null;
  model_path: string | null;
  feature_importance_json: Record<string, unknown>[] | null;
}

/* ---------- API functions ---------- */

export function listDatasets() {
  return request<DatasetResponse[]>("/datasets");
}

export function uploadDataset(file: File) {
  const form = new FormData();
  form.append("file", file);
  return request<DatasetResponse>("/datasets/upload", {
    method: "POST",
    body: form,
  });
}

export function generateSample(nRows: number) {
  return request<DatasetResponse>("/datasets/generate-sample", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ n_rows: nRows }),
  });
}

export function trainModel(datasetId: string) {
  return request<TrainResponse>("/models/train", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id: datasetId }),
  });
}

export function getLatestModel() {
  return request<ModelRunResponse>("/models/latest");
}

export function predict(modelRunId: string, customerIds?: string[]) {
  return request<PredictResponse>("/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      model_run_id: modelRunId,
      customer_ids: customerIds,
    }),
  });
}

export function getCustomers(
  page: number,
  pageSize: number,
  q?: string,
  risk?: string
) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (q) params.set("q", q);
  if (risk) params.set("risk", risk);
  return request<CustomerListResponse>(`/customers?${params}`);
}

export function getCustomer(customerId: string) {
  return request<CustomerDetail>(`/customers/${customerId}`);
}

export function getCustomerPrediction(customerId: string) {
  return request<PredictionDetail>(`/customers/${customerId}/prediction`);
}

export function getHighRiskAlerts() {
  return request<AlertsResponse>("/alerts/high-risk");
}
