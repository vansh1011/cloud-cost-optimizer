
import { Check, X, Eye } from "lucide-react";

function RecommendationTable({ recommendations, onAccept, onReject, onView }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left">
        <thead>
          <tr className="border-b border-slate-700 text-xs uppercase text-slate-400">
            <th className="p-4">Resource</th>
            <th className="p-4">Service</th>
            <th className="p-4">Priority</th>
            <th className="p-4">Confidence</th>
            <th className="p-4">Est. Savings</th>
            <th className="p-4">Status</th>
            <th className="p-4">Actions</th>
          </tr>
        </thead>

        <tbody>
          {recommendations.map((item) => (
            <tr
              key={item.recommendation_id}
              className="border-b border-slate-800 text-sm text-slate-300 hover:bg-slate-800/50"
            >
              <td className="p-4 font-medium text-white">
                {item.resource_id || "N/A"}
              </td>

              <td className="p-4">{item.service}</td>

              <td className="p-4">
                <span className={`px-2 py-1 rounded text-xs ${
                  item.priority === "HIGH"
                    ? "bg-red-950 text-red-400"
                    : item.priority === "MEDIUM"
                    ? "bg-yellow-950 text-yellow-400"
                    : "bg-slate-800 text-slate-400"
                }`}>
                  {item.priority}
                </span>
              </td>

              <td className="p-4">
                {item.confidence_score != null
                  ? `${(item.confidence_score * 100).toFixed(0)}%`
                  : "N/A"}
              </td>

              <td className="p-4">
                {item.estimated_savings_observed_period != null
                  ? `${Number(item.estimated_savings_observed_period).toFixed(2)} ${item.currency || ""}`
                  : "N/A"}
              </td>

              <td className="p-4">{item.status}</td>

              <td className="p-4">
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => onView(item)}
                    title="View details"
                    className="p-2 rounded bg-slate-800 hover:bg-slate-700"
                  >
                    <Eye size={16} />
                  </button>

                  {item.status === "PENDING" && (
                    <>
                      <button
                        onClick={() => onAccept(item.recommendation_id)}
                        title="Accept"
                        className="p-2 rounded bg-green-950 text-green-400 hover:bg-green-900"
                      >
                        <Check size={16} />
                      </button>

                      <button
                        onClick={() => onReject(item.recommendation_id)}
                        title="Reject"
                        className="p-2 rounded bg-red-950 text-red-400 hover:bg-red-900"
                      >
                        <X size={16} />
                      </button>
                    </>
                  )}
                </div>
              </td>
            </tr>
          ))}

          {recommendations.length === 0 && (
            <tr>
              <td colSpan="7" className="p-8 text-center text-slate-500">
                No recommendations found.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

export default RecommendationTable;
