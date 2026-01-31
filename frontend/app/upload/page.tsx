"use client";

import { useCallback, useEffect, useState } from "react";
import {
  generateSample,
  uploadDataset,
  listDatasets,
  trainModel,
  predict,
  DatasetResponse,
  TrainResponse,
} from "@/lib/api";

export default function UploadPage() {
  const [nRows, setNRows] = useState(2000);
  const [datasets, setDatasets] = useState<DatasetResponse[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [genResult, setGenResult] = useState<DatasetResponse | null>(null);
  const [uploadResult, setUploadResult] = useState<DatasetResponse | null>(null);
  const [trainResult, setTrainResult] = useState<TrainResponse | null>(null);
  const [predictCount, setPredictCount] = useState<number | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState("");
  const [error, setError] = useState("");

  const refreshDatasets = useCallback(async () => {
    try {
      const ds = await listDatasets();
      setDatasets(ds);
      if (ds.length > 0 && !selectedDatasetId) {
        setSelectedDatasetId(ds[0].dataset_id);
      }
    } catch {
      // ignore
    }
  }, [selectedDatasetId]);

  useEffect(() => {
    refreshDatasets();
  }, [refreshDatasets]);

  const handleGenerate = async () => {
    setLoading("generate");
    setError("");
    setGenResult(null);
    try {
      const result = await generateSample(nRows);
      setGenResult(result);
      setSelectedDatasetId(result.dataset_id);
      await refreshDatasets();
    } catch (e: any) {
      setError(e.message || "Failed to generate sample data");
    } finally {
      setLoading("");
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    setLoading("upload");
    setError("");
    setUploadResult(null);
    try {
      const result = await uploadDataset(file);
      setUploadResult(result);
      setSelectedDatasetId(result.dataset_id);
      await refreshDatasets();
    } catch (e: any) {
      setError(e.message || "Failed to upload CSV");
    } finally {
      setLoading("");
    }
  };

  const handleTrain = async () => {
    if (!selectedDatasetId) return;
    setLoading("train");
    setError("");
    setTrainResult(null);
    setPredictCount(null);
    try {
      const result = await trainModel(selectedDatasetId);
      setTrainResult(result);
    } catch (e: any) {
      setError(e.message || "Failed to train model");
    } finally {
      setLoading("");
    }
  };

  const handlePredict = async () => {
    if (!trainResult) return;
    setLoading("predict");
    setError("");
    setPredictCount(null);
    try {
      const result = await predict(trainResult.model_run_id);
      setPredictCount(result.count);
    } catch (e: any) {
      setError(e.message || "Failed to run predictions");
    } finally {
      setLoading("");
    }
  };

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold text-gray-900">Upload & Train</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {/* Section A: Generate Sample */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">Generate Sample Dataset</h2>
        <div className="flex items-end gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Number of rows
            </label>
            <input
              type="number"
              min={10}
              max={100000}
              value={nRows}
              onChange={(e) => setNRows(Number(e.target.value))}
              className="w-32 border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>
          <button
            onClick={handleGenerate}
            disabled={loading === "generate"}
            className="bg-indigo-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading === "generate" ? "Generating..." : "Generate Sample Dataset"}
          </button>
        </div>
        {genResult && (
          <div className="mt-4 bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-md text-sm">
            Dataset created: <span className="font-mono">{genResult.dataset_id}</span> ({genResult.row_count} rows)
          </div>
        )}
      </div>

      {/* Section B: Upload CSV */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">Upload CSV Dataset</h2>
        <div className="flex items-end gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">CSV file</label>
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="text-sm text-gray-600"
            />
          </div>
          <button
            onClick={handleUpload}
            disabled={!file || loading === "upload"}
            className="bg-indigo-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading === "upload" ? "Uploading..." : "Upload CSV"}
          </button>
        </div>
        {uploadResult && (
          <div className="mt-4 bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-md text-sm">
            Dataset uploaded: <span className="font-mono">{uploadResult.dataset_id}</span> ({uploadResult.row_count} rows)
          </div>
        )}
      </div>

      {/* Section C: Train & Predict */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">Train Model & Predict</h2>

        <div className="flex items-end gap-4 mb-6">
          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 mb-1">Select Dataset</label>
            <select
              value={selectedDatasetId}
              onChange={(e) => setSelectedDatasetId(e.target.value)}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:ring-indigo-500 focus:border-indigo-500"
            >
              <option value="">-- select a dataset --</option>
              {datasets.map((ds) => (
                <option key={ds.dataset_id} value={ds.dataset_id}>
                  {ds.source_type === "sample" ? "Sample" : ds.filename || "Upload"} - {ds.row_count} rows ({new Date(ds.created_at).toLocaleString()})
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={handleTrain}
            disabled={!selectedDatasetId || loading === "train"}
            className="bg-indigo-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading === "train" ? "Training..." : "Train Model"}
          </button>
          <button
            onClick={handlePredict}
            disabled={!trainResult || loading === "predict"}
            className="bg-emerald-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading === "predict" ? "Predicting..." : "Run Predictions"}
          </button>
        </div>

        {trainResult && (
          <div className="space-y-4">
            <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
              <h3 className="text-sm font-semibold text-blue-800 mb-2">Model Metrics</h3>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                {Object.entries(trainResult.metrics).map(([key, val]) => (
                  <div key={key} className="text-center">
                    <div className="text-lg font-bold text-blue-900">
                      {typeof val === "number" ? val.toFixed(4) : val}
                    </div>
                    <div className="text-xs text-blue-600">{key.replace(/_/g, " ")}</div>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h3 className="text-sm font-semibold text-gray-700 mb-2">Top Features (Permutation Importance)</h3>
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200">
                    <th className="text-left py-2 px-2 font-medium text-gray-600">Feature</th>
                    <th className="text-right py-2 px-2 font-medium text-gray-600">Importance</th>
                  </tr>
                </thead>
                <tbody>
                  {trainResult.top_features.map((f, i) => (
                    <tr key={i} className="border-b border-gray-100">
                      <td className="py-2 px-2">{f.feature}</td>
                      <td className="py-2 px-2 text-right font-mono">{f.importance.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {predictCount !== null && (
          <div className="mt-4 bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-md text-sm">
            Predictions generated for {predictCount} customers. View them on the{" "}
            <a href="/customers" className="underline font-medium">Customers</a> page.
          </div>
        )}
      </div>
    </div>
  );
}
