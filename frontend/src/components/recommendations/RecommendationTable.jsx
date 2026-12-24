
import { Check, X, Eye } from "lucide-react";

function RecommendationTable({
  recommendations,
  onAccept,
  onReject,
  onView,
}) {
  const getPriorityStyle = (priority) => {
    switch (priority) {
      case "HIGH":
        return "bg-rose-50 text-rose-700 border-rose-200";
      case "MEDIUM":
        return "bg-amber-50 text-amber-700 border-amber-200";
      case "LOW":
        return "bg-stone-100 text-stone-600 border-stone-200";
      default:
        return "bg-stone-100 text-stone-600 border-stone-200";
    }
  };

  const getStatusStyle = (status) => {
    switch (status) {
      case "ACCEPTED":
        return "bg-emerald-50 text-emerald-700";
      case "REJECTED":
        return "bg-rose-50 text-rose-700";
      default:
        return "bg-amber-50 text-amber-700";
    }
  };

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left">
        <thead>
          <tr className="border-b border-stone-200 bg-stone-50/80 text-xs uppercase tracking-wider text-stone-500">
            <th className="px-6 py-4 font-semibold">Resource</th>
            <th className="px-6 py-4 font-semibold">Service</th>
            <th className="px-6 py-4 font-semibold">Priority</th>
            <th className="px-6 py-4 font-semibold">Confidence</th>
            <th className="px-6 py-4 font-semibold">Monthly Savings</th>
            <th className="px-6 py-4 font-semibold">Status</th>
            <th className="px-6 py-4 font-semibold text-right">Actions</th>
          </tr>
        </thead>

        <tbody>
          {recommendations.map((item) => (
            <tr
              key={item.recommendation_id}
              className="border-b border-stone-100 text-sm text-stone-600 transition hover:bg-stone-50/70"
            >
              <td className="px-6 py-5">
                <span className="font-semibold text-stone-800">
                  {item.resource_id || item.target || "N/A"}
                </span>
              </td>

              <td className="px-6 py-5">
                {item.service || "N/A"}
              </td>

              <td className="px-6 py-5">
                <span
                  className={`inline-flex rounded-md border px-2.5 py-1 text-xs font-medium ${getPriorityStyle(item.priority)}`}
                >
                  {item.priority || "N/A"}
                </span>
              </td>

              <td className="px-6 py-5 font-medium text-stone-700">
                {item.confidence != null
                  ? `${(Number(item.confidence) * 100).toFixed(0)}%`
                  : "N/A"}
              </td>

              <td className="px-6 py-5 font-semibold text-stone-800">
                {item.monthly_saving != null
                  ? `${Number(item.monthly_saving).toFixed(2)} ${item.currency || "USD"}`
                  : "N/A"}
              </td>

              <td className="px-6 py-5">
                <span
                  className={`inline-flex rounded-full px-3 py-1 text-xs font-medium ${getStatusStyle(item.status)}`}
                >
                  {item.status || "PENDING"}
                </span>
              </td>

              <td className="px-6 py-5">
                <div className="flex items-center justify-end gap-2">
                  <button
                    onClick={() => onView(item)}
                    title="View details"
                    className="rounded-lg border border-stone-200 p-2 text-stone-500 transition hover:bg-stone-100 hover:text-stone-900"
                  >
                    <Eye size={16} />
                  </button>

                  {item.status === "PENDING" && (
                    <>
                      <button
                        onClick={() => onAccept(item.recommendation_id)}
                        title="Accept"
                        className="rounded-lg border border-emerald-200 bg-emerald-50 p-2 text-emerald-700 transition hover:bg-emerald-100"
                      >
                        <Check size={16} />
                      </button>

                      <button
                        onClick={() => onReject(item.recommendation_id)}
                        title="Reject"
                        className="rounded-lg border border-rose-200 bg-rose-50 p-2 text-rose-700 transition hover:bg-rose-100"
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
              <td colSpan="7" className="px-6 py-16 text-center">
                <p className="font-medium text-stone-700">
                  No recommendations found
                </p>
                <p className="mt-1 text-sm text-stone-400">
                  Try changing your filters or run the optimization pipeline.
                </p>
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

export default RecommendationTable;
