
import { useEffect, useState, useCallback } from "react";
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

      const response = await api.get("/recommendations", {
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
      await api.patch(`/recommendations/${id}/accept`);
      setMessage("Recommendation accepted successfully.");
      setSelected(null);
      await fetchRecommendations();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to accept recommendation.");
    }
  }

  async function handleReject(id) {
    const reason = window.prompt("Why are you rejecting this recommendation?");

    if (reason === null) return;

    try {
      await api.patch(`/recommendations/${id}/reject`, {
        rejection_reason: reason || null,
      });

      setMessage("Recommendation rejected successfully.");
      setSelected(null);
      await fetchRecommendations();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to reject recommendation.");
    }
  }

  return (
    <div className="p-8">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-white">
          Recommendations
        </h2>
        <p className="text-slate-400 mt-1">
          Review and manage cloud optimization opportunities.
        </p>
      </div>

      <div className="flex flex-wrap gap-4 mb-6">
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
        >
          <option value="">All statuses</option>
          <option value="PENDING">Pending</option>
          <option value="ACCEPTED">Accepted</option>
          <option value="REJECTED">Rejected</option>
        </select>

        <select
          value={priority}
          onChange={(e) => setPriority(e.target.value)}
          className="bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
        >
          <option value="">All priorities</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>
      </div>

      {message && (
        <div className="mb-4 rounded-lg bg-green-950 p-3 text-green-300">
          {message}
        </div>
      )}

      {error && (
        <div className="mb-4 rounded-lg bg-red-950 p-3 text-red-300">
          {error}
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-xl">
        {loading ? (
          <p className="p-8 text-slate-400">Loading recommendations...</p>
        ) : (
          <RecommendationTable
            recommendations={recommendations}
            onAccept={handleAccept}
            onReject={handleReject}
            onView={setSelected}
          />
        )}
      </div>

      {selected && (
        <div className="mt-6 bg-slate-900 border border-slate-800 rounded-xl p-6">
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-lg font-semibold text-white">
              Recommendation Details
            </h3>

            <button
              onClick={() => setSelected(null)}
              className="text-slate-400 hover:text-white"
            >
              Close
            </button>
          </div>

          <h4 className="text-white font-medium">{selected.title}</h4>

          <p className="text-slate-400 mt-2">
            {selected.description}
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-5 text-sm">
            <p className="text-slate-400">
              Resource: <span className="text-white">{selected.resource_id || "N/A"}</span>
            </p>
            <p className="text-slate-400">
              Type: <span className="text-white">{selected.recommendation_type}</span>
            </p>
            <p className="text-slate-400">
              Performance impact: <span className="text-white">{selected.performance_impact || "N/A"}</span>
            </p>
            <p className="text-slate-400">
              Confidence: <span className="text-white">
                {selected.confidence_score != null
                  ? `${(selected.confidence_score * 100).toFixed(0)}%`
                  : "N/A"}
              </span>
            </p>
            <p className="text-slate-400">
              Estimated savings: <span className="text-white">
                {selected.estimated_savings_observed_period != null
                  ? `${Number(selected.estimated_savings_observed_period).toFixed(2)} ${selected.currency || ""}`
                  : "N/A"}
              </span>
            </p>
            <p className="text-slate-400">
              Priority: <span className="text-white">{selected.priority}</span>
            </p>
          </div>

          {selected.performance_reason && (
            <p className="text-sm text-slate-400 mt-4">
              Performance assessment: {selected.performance_reason}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

export default Recommendations;
