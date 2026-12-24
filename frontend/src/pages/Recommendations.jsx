
import { useEffect, useState, useCallback } from "react";
import {
  Filter,
  RefreshCw,
  X,
  CheckCircle2,
  AlertCircle,
  ClipboardList,
  TrendingDown,
} from "lucide-react";

import api from "../services/api";
import RecommendationTable from "../components/recommendations/RecommendationTable";

function Recommendations() {
  const [recommendations, setRecommendations] = useState([]);
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [selected, setSelected] = useState(null);

  const fetchRecommendations = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("/recommendations/", {
        params: {
          status: status || undefined,
          priority: priority || undefined,
        },
      });

      setRecommendations(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to load recommendations."
      );
    } finally {
      setLoading(false);
    }
  }, [status, priority]);

  useEffect(() => {
    fetchRecommendations();
  }, [fetchRecommendations]);

  async function handleAccept(id) {
    try {
      setError("");
      setMessage("");

      await api.patch(`/recommendations/${id}/accept`);

      setMessage("Recommendation accepted successfully.");
      setSelected(null);
      await fetchRecommendations();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to accept recommendation."
      );
    }
  }

  async function handleReject(id) {
    const reason = window.prompt(
      "Please enter a reason for rejecting this recommendation:"
    );

    if (reason === null) return;

    if (!reason.trim()) {
      setError("A rejection reason is required.");
      return;
    }

    try {
      setError("");
      setMessage("");

      await api.patch(`/recommendations/${id}/reject`, {
        rejection_reason: reason.trim(),
      });

      setMessage("Recommendation rejected successfully.");
      setSelected(null);
      await fetchRecommendations();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to reject recommendation."
      );
    }
  }

  const formatMoney = (value, currency = "USD") => {
    if (value == null) return "N/A";

    return `${Number(value).toFixed(2)} ${currency}`;
  };

  const formatConfidence = (value) => {
    if (value == null) return "N/A";

    return `${(Number(value) * 100).toFixed(0)}%`;
  };

  return (
    <div className="min-h-screen bg-[#f7f6f2] p-6 md:p-8">
      <div className="mx-auto max-w-7xl">

        {/* Page heading */}
        <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <div className="mb-2 flex items-center gap-2 text-sm text-stone-500">
              <ClipboardList size={16} />
              <span>Optimization Management</span>
            </div>

            <h2 className="text-3xl font-semibold tracking-tight text-stone-900">
              Recommendations
            </h2>

            <p className="mt-2 text-sm text-stone-500">
              Review cloud optimization opportunities and manage decisions.
            </p>
          </div>

          <button
            onClick={fetchRecommendations}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-stone-300 bg-white px-4 py-2.5 text-sm font-medium text-stone-700 shadow-sm transition hover:bg-stone-50 disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={loading ? "animate-spin" : ""}
            />
            Refresh
          </button>
        </div>

        {/* Filters */}
        <div className="mb-6 rounded-xl border border-stone-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-stone-800">
            <Filter size={16} />
            Filters
          </div>

          <div className="flex flex-col gap-4 sm:flex-row">
            <div className="flex-1">
              <label className="mb-2 block text-xs font-medium uppercase tracking-wide text-stone-500">
                Status
              </label>

              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="w-full rounded-lg border border-stone-200 bg-stone-50 px-4 py-3 text-sm text-stone-800 outline-none transition focus:border-stone-400 focus:ring-2 focus:ring-stone-100"
              >
                <option value="">All statuses</option>
                <option value="PENDING">Pending</option>
                <option value="ACCEPTED">Accepted</option>
                <option value="REJECTED">Rejected</option>
              </select>
            </div>

            <div className="flex-1">
              <label className="mb-2 block text-xs font-medium uppercase tracking-wide text-stone-500">
                Priority
              </label>

              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="w-full rounded-lg border border-stone-200 bg-stone-50 px-4 py-3 text-sm text-stone-800 outline-none transition focus:border-stone-400 focus:ring-2 focus:ring-stone-100"
              >
                <option value="">All priorities</option>
                <option value="HIGH">High</option>
                <option value="MEDIUM">Medium</option>
                <option value="LOW">Low</option>
              </select>
            </div>
          </div>
        </div>

        {/* Feedback messages */}
        {message && (
          <div className="mb-5 flex items-center gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
            <CheckCircle2 size={18} />
            {message}
          </div>
        )}

        {error && (
          <div className="mb-5 flex items-center gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
            <AlertCircle size={18} />
            {typeof error === "string"
              ? error
              : error.message || "Something went wrong."}
          </div>
        )}

        {/* Recommendations table */}
        <div className="overflow-hidden rounded-xl border border-stone-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-stone-200 px-6 py-5">
            <div>
              <h3 className="font-semibold text-stone-900">
                All Recommendations
              </h3>
              <p className="mt-1 text-xs text-stone-500">
                {recommendations.length} records found
              </p>
            </div>
          </div>

          {loading ? (
            <div className="p-12 text-center text-sm text-stone-500">
              Loading recommendations...
            </div>
          ) : (
            <RecommendationTable
              recommendations={recommendations}
              onAccept={handleAccept}
              onReject={handleReject}
              onView={setSelected}
            />
          )}
        </div>

        {/* Recommendation details */}
        {selected && (
          <div className="mt-8 rounded-xl border border-stone-200 bg-white p-6 shadow-sm">
            <div className="mb-6 flex items-center justify-between">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-stone-400">
                  Recommendation Details
                </p>
                <h3 className="mt-1 text-xl font-semibold text-stone-900">
                  {selected.title || "Untitled recommendation"}
                </h3>
              </div>

              <button
                onClick={() => setSelected(null)}
                className="rounded-lg border border-stone-200 p-2 text-stone-500 transition hover:bg-stone-100"
                title="Close details"
              >
                <X size={18} />
              </button>
            </div>

            <p className="mb-6 text-sm leading-6 text-stone-600">
              {selected.rationale || "No rationale provided."}
            </p>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Resource
                </p>
                <p className="mt-2 font-medium text-stone-800">
                  {selected.resource_id || selected.target || "N/A"}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Service
                </p>
                <p className="mt-2 font-medium text-stone-800">
                  {selected.service || "N/A"}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Current State
                </p>
                <p className="mt-2 text-sm text-stone-700">
                  {selected.current_state || "N/A"}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Proposed Action
                </p>
                <p className="mt-2 text-sm text-stone-700">
                  {selected.proposed_action || "N/A"}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Performance Impact
                </p>
                <p className="mt-2 text-sm text-stone-700">
                  {selected.performance_impact || "N/A"}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Impact Note
                </p>
                <p className="mt-2 text-sm text-stone-700">
                  {selected.impact_note || "N/A"}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Confidence
                </p>
                <p className="mt-2 font-medium text-stone-800">
                  {formatConfidence(selected.confidence)}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Monthly Savings
                </p>
                <p className="mt-2 font-semibold text-emerald-700">
                  <TrendingDown size={15} className="mr-1 inline" />
                  {formatMoney(selected.monthly_saving, selected.currency)}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Priority
                </p>
                <p className="mt-2 font-medium text-stone-800">
                  {selected.priority || "N/A"}
                </p>
              </div>

              <div className="rounded-lg bg-stone-50 p-4">
                <p className="text-xs uppercase tracking-wide text-stone-400">
                  Status
                </p>
                <p className="mt-2 font-medium text-stone-800">
                  {selected.status || "N/A"}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default Recommendations;
