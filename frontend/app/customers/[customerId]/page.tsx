"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { getCustomer, getCustomerPrediction, CustomerDetail, PredictionDetail } from "@/lib/api";

const RISK_COLORS: Record<string, string> = {
  Low: "bg-green-100 text-green-800 border-green-200",
  Medium: "bg-yellow-100 text-yellow-800 border-yellow-200",
  High: "bg-red-100 text-red-800 border-red-200",
};

export default function CustomerDetailPage() {
  const params = useParams();
  const customerId = params.customerId as string;

  const [customer, setCustomer] = useState<CustomerDetail | null>(null);
  const [prediction, setPrediction] = useState<PredictionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const c = await getCustomer(customerId);
        setCustomer(c);
        try {
          const p = await getCustomerPrediction(customerId);
          setPrediction(p);
        } catch {
          // No prediction yet - that's OK
        }
      } catch (e: any) {
        setError(e.message || "Failed to load customer");
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [customerId]);

  if (loading) {
    return <div className="text-gray-500 py-12 text-center">Loading customer details...</div>;
  }

  if (error || !customer) {
    return (
      <div className="space-y-4">
        <Link href="/customers" className="text-indigo-600 hover:text-indigo-800 text-sm">&larr; Back to Customers</Link>
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
          {error || "Customer not found"}
        </div>
      </div>
    );
  }

  const fields = [
    { label: "Customer ID", value: customer.customer_id },
    { label: "Tenure", value: customer.tenure_months !== null ? `${customer.tenure_months} months` : "-" },
    { label: "Monthly Charges", value: customer.monthly_charges !== null ? `$${customer.monthly_charges.toFixed(2)}` : "-" },
    { label: "Contract Type", value: customer.contract_type || "-" },
    { label: "Payment Method", value: customer.payment_method || "-" },
    { label: "Support Tickets (30d)", value: customer.support_tickets_30d !== null ? String(customer.support_tickets_30d) : "-" },
    { label: "Avg Weekly Usage", value: customer.avg_weekly_usage_hours !== null ? `${customer.avg_weekly_usage_hours.toFixed(1)} hours` : "-" },
    { label: "Late Payments (90d)", value: customer.late_payments_90d !== null ? String(customer.late_payments_90d) : "-" },
    { label: "Satisfaction Score", value: customer.satisfaction_score !== null ? `${customer.satisfaction_score}/5` : "-" },
    { label: "Churned (30d)", value: customer.churn_30d !== null ? (customer.churn_30d === 1 ? "Yes" : "No") : "-" },
  ];

  return (
    <div className="space-y-6">
      <Link href="/customers" className="text-indigo-600 hover:text-indigo-800 text-sm">&larr; Back to Customers</Link>

      <h1 className="text-2xl font-bold text-gray-900">{customer.customer_id}</h1>

      {/* Customer Info */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">Customer Information</h2>
        <dl className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
          {fields.map((f) => (
            <div key={f.label}>
              <dt className="text-xs text-gray-500 uppercase">{f.label}</dt>
              <dd className="text-sm font-medium text-gray-900 mt-1">{f.value}</dd>
            </div>
          ))}
        </dl>
      </div>

      {/* Prediction */}
      {prediction ? (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Churn Prediction</h2>

          <div className="flex items-center gap-6 mb-6">
            <div className="text-center">
              <div className="text-3xl font-bold text-gray-900">
                {(prediction.churn_probability * 100).toFixed(1)}%
              </div>
              <div className="text-xs text-gray-500 mt-1">Churn Probability</div>
            </div>
            <div>
              <span className={`inline-flex px-3 py-1 rounded-full text-sm font-semibold border ${RISK_COLORS[prediction.risk_band] || "bg-gray-100 text-gray-800"}`}>
                {prediction.risk_band} Risk
              </span>
            </div>
            <div className="text-xs text-gray-400">
              Predicted: {new Date(prediction.created_at).toLocaleString()}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Reasons */}
            <div>
              <h3 className="text-sm font-semibold text-gray-700 mb-2">Top Risk Reasons</h3>
              <ul className="space-y-2">
                {(prediction.top_reasons_json || []).map((reason, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm">
                    <span className="text-red-500 mt-0.5 flex-shrink-0">&#9679;</span>
                    <span className="text-gray-700">{reason}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Actions */}
            <div>
              <h3 className="text-sm font-semibold text-gray-700 mb-2">Suggested Actions</h3>
              <ul className="space-y-2">
                {(prediction.suggested_actions_json || []).map((action, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm">
                    <span className="text-indigo-500 mt-0.5 flex-shrink-0">&#10003;</span>
                    <span className="text-gray-700">{action}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      ) : (
        <div className="bg-gray-50 border border-gray-200 text-gray-600 px-4 py-6 rounded-lg text-center">
          No prediction available for this customer. Train a model and run predictions first.
        </div>
      )}
    </div>
  );
}
