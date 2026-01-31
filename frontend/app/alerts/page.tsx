"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getHighRiskAlerts, AlertCustomer } from "@/lib/api";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<AlertCustomer[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getHighRiskAlerts()
      .then((data) => {
        setAlerts(data.items);
        setTotal(data.count);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  function exportCSV() {
    const header = "customer_id,churn_probability,risk_band,top_reason";
    const rows = alerts.map(
      (a) =>
        `${a.customer_id},${a.churn_probability.toFixed(4)},${a.risk_band},"${a.top_reason || ""}"`
    );
    const csv = [header, ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "high_risk_customers.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">
          High-Risk Alerts{" "}
          {total > 0 && (
            <span className="text-base font-normal text-gray-500">
              ({total} customers)
            </span>
          )}
        </h1>
        {alerts.length > 0 && (
          <button
            onClick={exportCSV}
            className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 text-sm"
          >
            Export CSV
          </button>
        )}
      </div>

      {loading ? (
        <p className="text-gray-500">Loading...</p>
      ) : alerts.length === 0 ? (
        <p className="text-gray-500">
          No high-risk customers found. Run predictions first.
        </p>
      ) : (
        <div className="bg-white rounded shadow overflow-hidden">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                  Customer ID
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                  Churn Probability
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                  Risk Band
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                  Top Reason
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {alerts.map((a) => (
                <tr key={a.customer_id} className="hover:bg-gray-50">
                  <td className="px-4 py-3">
                    <Link
                      href={`/customers/${a.customer_id}`}
                      className="text-indigo-600 hover:underline"
                    >
                      {a.customer_id}
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <span className="text-red-600 font-medium">
                      {(a.churn_probability * 100).toFixed(1)}%
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-1 rounded text-xs font-medium bg-red-100 text-red-800">
                      {a.risk_band}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm">
                    {a.top_reason || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
