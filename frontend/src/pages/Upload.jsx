
import { useState } from "react";
import {
  UploadCloud,
  FileText,
  CheckCircle2,
  AlertCircle,
  X,
  Play,
  Loader2,
  Workflow,
} from "lucide-react";

import api from "../services/api";

function Upload() {
  const [datasetType, setDatasetType] = useState("cur");
  const [file, setFile] = useState(null);

  const [loading, setLoading] = useState(false);
  const [pipelineLoading, setPipelineLoading] = useState(false);

  const [error, setError] = useState("");
  const [pipelineError, setPipelineError] = useState("");

  const [result, setResult] = useState(null);
  const [pipelineResult, setPipelineResult] = useState(null);

  const datasetOptions = [
    {
      value: "cur",
      label: "Cloud Cost Data",
      description: "AWS Cost and Usage Report (CUR)",
    },
    {
      value: "telemetry",
      label: "Infrastructure Telemetry",
      description: "CPU, memory and infrastructure metrics",
    },
    {
      value: "ai_usage",
      label: "AI Usage Data",
      description: "AI model and token usage records",
    },
  ];

  const handleFileChange = (event) => {
    const selectedFile = event.target.files?.[0];

    setError("");
    setResult(null);

    if (!selectedFile) {
      setFile(null);
      return;
    }

    if (!selectedFile.name.toLowerCase().endsWith(".csv")) {
      setError("Please select a CSV file.");
      setFile(null);
      event.target.value = "";
      return;
    }

    if (selectedFile.size > 25 * 1024 * 1024) {
      setError("File size must not exceed 25 MB.");
      setFile(null);
      event.target.value = "";
      return;
    }

    setFile(selectedFile);
  };

  const handleUpload = async (event) => {
    event.preventDefault();

    if (!file) {
      setError("Please select a CSV file first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setResult(null);

      const formData = new FormData();
      formData.append("file", file);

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
      setError(
        err.response?.data?.detail ||
          "Upload failed. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  // Execute the backend processing pipeline
  const handleRunPipeline = async () => {
    try {
      setPipelineLoading(true);
      setPipelineError("");
      setPipelineResult(null);

      const response = await api.post("/pipeline/run");

      setPipelineResult(response.data);
    } catch (err) {
      setPipelineError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Pipeline execution failed. Please check the backend logs."
      );
    } finally {
      setPipelineLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f7f6f2] p-6 md:p-8">
      <div className="mx-auto max-w-5xl">

        {/* Page heading */}
        <div className="mb-9">
          <p className="mb-2 text-sm text-stone-500">
            Data Management
          </p>

          <h2 className="text-3xl font-semibold tracking-tight text-stone-900">
            Upload Data
          </h2>

          <p className="mt-2 text-sm text-stone-500">
            Import your cloud infrastructure and usage datasets.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">

          {/* Upload form */}
          <div className="lg:col-span-2">
            <form
              onSubmit={handleUpload}
              className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm md:p-8"
            >
              <div className="mb-7">
                <h3 className="text-lg font-semibold text-stone-900">
                  Import a dataset
                </h3>

                <p className="mt-1 text-sm text-stone-500">
                  Choose the dataset category and select your CSV file.
                </p>
              </div>

              {/* Dataset type */}
              <div className="mb-7">
                <label className="mb-2 block text-sm font-medium text-stone-700">
                  Dataset category
                </label>

                <div className="space-y-3">
                  {datasetOptions.map((option) => (
                    <label
                      key={option.value}
                      className={`flex cursor-pointer items-start gap-3 rounded-lg border p-4 transition ${
                        datasetType === option.value
                          ? "border-emerald-600 bg-emerald-50/50"
                          : "border-stone-200 hover:border-stone-300"
                      }`}
                    >
                      <input
                        type="radio"
                        name="datasetType"
                        value={option.value}
                        checked={datasetType === option.value}
                        onChange={(event) =>
                          setDatasetType(event.target.value)
                        }
                        className="mt-1 accent-emerald-700"
                      />

                      <div>
                        <p className="text-sm font-medium text-stone-800">
                          {option.label}
                        </p>

                        <p className="mt-1 text-xs text-stone-500">
                          {option.description}
                        </p>
                      </div>
                    </label>
                  ))}
                </div>
              </div>

              {/* File input */}
              <div className="mb-6">
                <label className="mb-2 block text-sm font-medium text-stone-700">
                  Select CSV file
                </label>

                <label className="flex min-h-44 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-stone-300 bg-stone-50/70 px-5 py-8 text-center transition hover:border-emerald-500 hover:bg-emerald-50/30">
                  <UploadCloud size={32} className="mb-3 text-stone-500" />

                  <span className="text-sm font-medium text-stone-800">
                    Click to browse your files
                  </span>

                  <span className="mt-1 text-xs text-stone-500">
                    CSV files only · Maximum size 25 MB
                  </span>

                  <input
                    type="file"
                    accept=".csv,text/csv"
                    onChange={handleFileChange}
                    className="hidden"
                  />
                </label>

                {file && (
                  <div className="mt-4 flex items-center justify-between rounded-lg border border-stone-200 bg-white p-3">
                    <div className="flex min-w-0 items-center gap-3">
                      <FileText
                        className="shrink-0 text-emerald-700"
                        size={20}
                      />

                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-stone-800">
                          {file.name}
                        </p>

                        <p className="text-xs text-stone-400">
                          {(file.size / (1024 * 1024)).toFixed(2)} MB
                        </p>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => setFile(null)}
                      className="rounded-md p-2 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
                      aria-label="Remove selected file"
                    >
                      <X size={17} />
                    </button>
                  </div>
                )}
              </div>

              {/* Upload error */}
              {error && (
                <div className="mb-5 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
                  <AlertCircle size={18} className="mt-0.5 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              {/* Upload success */}
              {result && (
                <div className="mb-5 rounded-lg border border-emerald-200 bg-emerald-50 p-4">
                  <div className="flex items-center gap-2 font-medium text-emerald-800">
                    <CheckCircle2 size={19} />
                    Upload successful
                  </div>

                  <p className="mt-2 break-all text-sm text-emerald-700">
                    {result.original_filename}
                  </p>

                  <p className="mt-1 text-xs text-emerald-600">
                    Dataset: {result.dataset_type}
                  </p>

                  <p className="mt-1 break-all text-xs text-emerald-600">
                    File ID: {result.file_id}
                  </p>
                </div>
              )}

              {/* Upload button */}
              <button
                type="submit"
                disabled={!file || loading}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-stone-900 px-5 py-3 text-sm font-medium text-white transition hover:bg-stone-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {loading ? (
                  <Loader2 size={17} className="animate-spin" />
                ) : (
                  <UploadCloud size={17} />
                )}

                {loading ? "Uploading..." : "Upload Dataset"}
              </button>
            </form>

            {/* Pipeline execution panel */}
            <div className="mt-6 rounded-xl border border-stone-200 bg-white p-6 shadow-sm md:p-8">
              <div className="flex items-start gap-3">
                <div className="rounded-lg bg-violet-50 p-3">
                  <Workflow size={22} className="text-violet-700" />
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-stone-900">
                    Process Your Data
                  </h3>

                  <p className="mt-1 text-sm leading-relaxed text-stone-500">
                    Once all three datasets have been uploaded, execute
                    the pipeline to analyze cloud costs and generate
                    optimization recommendations.
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={handleRunPipeline}
                disabled={pipelineLoading || loading}
                className="mt-6 flex w-full items-center justify-center gap-2 rounded-lg bg-violet-700 px-5 py-3 text-sm font-medium text-white transition hover:bg-violet-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {pipelineLoading ? (
                  <Loader2 size={18} className="animate-spin" />
                ) : (
                  <Play size={17} />
                )}

                {pipelineLoading
                  ? "Running Pipeline..."
                  : "Run Optimization Pipeline"}
              </button>

              <p className="mt-3 text-center text-xs text-stone-400">
                This may take some time depending on dataset size.
              </p>

              {/* Pipeline error */}
              {pipelineError && (
                <div className="mt-5 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
                  <AlertCircle
                    size={19}
                    className="mt-0.5 shrink-0"
                  />

                  <div>
                    <p className="font-medium">
                      Pipeline execution failed
                    </p>

                    <p className="mt-1 break-words">
                      {pipelineError}
                    </p>
                  </div>
                </div>
              )}

              {/* Pipeline success */}
              {pipelineResult && (
                <div className="mt-5 rounded-lg border border-emerald-200 bg-emerald-50 p-4">
                  <div className="flex items-center gap-2 font-medium text-emerald-800">
                    <CheckCircle2 size={19} />
                    Pipeline completed successfully
                  </div>

                  <p className="mt-2 text-sm text-emerald-700">
                    {pipelineResult.message ||
                      "Your datasets have been processed successfully."}
                  </p>

                  {pipelineResult.steps !== undefined && (
                    <p className="mt-2 text-xs text-emerald-700">
                      Processing steps: {pipelineResult.steps}
                    </p>
                  )}

                  <p className="mt-3 text-xs text-emerald-700">
                    Refresh Dashboard and Recommendations to view
                    the latest results.
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Information panel */}
          <div className="space-y-5">
            <div className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm">
              <h3 className="font-semibold text-stone-900">
                Before uploading
              </h3>

              <ul className="mt-4 space-y-4 text-sm text-stone-600">
                <li className="flex gap-3">
                  <CheckCircle2
                    size={17}
                    className="mt-0.5 shrink-0 text-emerald-700"
                  />
                  Upload CSV files only.
                </li>

                <li className="flex gap-3">
                  <CheckCircle2
                    size={17}
                    className="mt-0.5 shrink-0 text-emerald-700"
                  />
                  Maximum file size is 25 MB.
                </li>

                <li className="flex gap-3">
                  <CheckCircle2
                    size={17}
                    className="mt-0.5 shrink-0 text-emerald-700"
                  />
                  Choose the correct dataset category.
                </li>
              </ul>
            </div>

            <div className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm">
              <h3 className="font-semibold text-stone-900">
                Supported datasets
              </h3>

              <div className="mt-4 space-y-4">
                {datasetOptions.map((option) => (
                  <div key={option.value}>
                    <p className="text-sm font-medium text-stone-800">
                      {option.label}
                    </p>

                    <p className="mt-1 text-xs leading-relaxed text-stone-500">
                      {option.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}

export default Upload;
