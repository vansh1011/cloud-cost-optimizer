
import { useState } from "react";
import { UploadCloud, FileSpreadsheet, CheckCircle, AlertCircle } from "lucide-react";
import api from "../services/api";

const DATASETS = [
  {
    value: "cur",
    label: "Cloud Cost Data (CUR)",
    description: "Upload cloud billing and resource cost records.",
  },
  {
    value: "telemetry",
    label: "Infrastructure Telemetry",
    description: "Upload CPU, memory, latency and error metrics.",
  },
  {
    value: "ai_usage",
    label: "AI Usage Data",
    description: "Upload model usage, tokens, latency and retry records.",
  },
];

function Upload() {
  const [datasetType, setDatasetType] = useState("cur");
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  function handleFileChange(event) {
    setFile(event.target.files[0] || null);
    setError("");
    setResult(null);
  }

  async function handleUpload(event) {
    event.preventDefault();

    if (!file) {
      setError("Please select a CSV file.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setLoading(true);
      setError("");
      setResult(null);

      const response = await api.post(
        `/ingestion/upload/${datasetType}`,
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
        }
      );

      setResult(response.data);
      setFile(null);
      event.target.reset();
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string"
          ? detail
          : detail?.message || "Dataset upload failed."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="p-8">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-white">
          Upload Datasets
        </h2>
        <p className="text-slate-400 mt-1">
          Add your cloud cost, infrastructure and AI usage data.
        </p>
      </div>

      <div className="max-w-3xl bg-slate-900 border border-slate-800 rounded-xl p-6">
        <form onSubmit={handleUpload}>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Dataset Type
          </label>

          <select
            value={datasetType}
            onChange={(event) => {
              setDatasetType(event.target.value);
              setError("");
              setResult(null);
            }}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3 text-white mb-6"
          >
            {DATASETS.map((dataset) => (
              <option key={dataset.value} value={dataset.value}>
                {dataset.label}
              </option>
            ))}
          </select>

          <p className="text-sm text-slate-400 mb-5">
            {DATASETS.find((item) => item.value === datasetType).description}
          </p>

          <label className="block text-sm font-medium text-slate-300 mb-2">
            Select CSV File
          </label>

          <div className="border-2 border-dashed border-slate-700 rounded-xl p-8 text-center hover:border-blue-500 transition">
            <UploadCloud size={40} className="mx-auto text-blue-400 mb-3" />

            <input
              type="file"
              accept=".csv,text/csv"
              onChange={handleFileChange}
              className="block w-full text-sm text-slate-400
                file:mr-4 file:py-2 file:px-4
                file:rounded-lg file:border-0
                file:bg-blue-600 file:text-white
                hover:file:bg-blue-700"
            />

            <p className="text-xs text-slate-500 mt-3">
              CSV files only. Maximum size: 25 MB.
            </p>
          </div>

          {file && (
            <div className="flex items-center gap-3 mt-5 p-3 bg-slate-950 rounded-lg">
              <FileSpreadsheet className="text-green-400" />

              <div className="flex-1 min-w-0">
                <p className="text-sm text-white truncate">
                  {file.name}
                </p>
                <p className="text-xs text-slate-500">
                  {(file.size / 1024).toFixed(2)} KB
                </p>
              </div>
            </div>
          )}

          {error && (
            <div className="mt-5 p-3 rounded-lg bg-red-950 text-red-300 flex gap-2">
              <AlertCircle size={18} />
              <span className="text-sm">{error}</span>
            </div>
          )}

          {result && (
            <div className="mt-5 p-4 rounded-lg bg-green-950 text-green-300">
              <div className="flex items-center gap-2 font-medium">
                <CheckCircle size={18} />
                Upload successful
              </div>

              <p className="text-sm mt-2">
                File: {result.original_filename}
              </p>
              <p className="text-sm">
                Dataset: {result.dataset_type}
              </p>
              <p className="text-sm">
                File ID: {result.file_id}
              </p>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="mt-6 w-full rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-medium py-3"
          >
            {loading ? "Uploading..." : "Upload Dataset"}
          </button>
        </form>
      </div>
    </div>
  );
}

export default Upload;
