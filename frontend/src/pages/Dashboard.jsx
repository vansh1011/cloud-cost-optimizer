
import { useEffect, useState } from "react";
import {
  ClipboardList,
  Clock,
  CheckCircle,
  XCircle,
  AlertTriangle,
  IndianRupee,
} from "lucide-react";

import api from "../services/api";
import StatCard from "../components/dashboard/StatCard";

function Dashboard() {
  const [statistics, setStatistics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function fetchStatistics() {
      try {
        const response = await api.get("/recommendations/statistics");
        setStatistics(response.data);
      } catch (err) {
        setError(
          err.response?.data?.detail ||
          "Unable to load dashboard statistics."
        );
      } finally {
        setLoading(false);
      }
    }

    fetchStatistics();
  }, []);

  if (loading) {
    return (
      <div className="text-slate-300 p-8">
        Loading dashboard...
      </div>
    );
  }

  if (error) {
    return (
      <div className="m-8 p-5 rounded-lg bg-red-950 text-red-300">
        {error}
        <p className="text-sm mt-2">
          Check whether the FastAPI backend and database are running.
        </p>
      </div>
    );
  }

  const cards = [
    {
      title: "Total Recommendations",
      value: statistics.total_recommendations,
      description: "All generated recommendations",
      icon: ClipboardList,
    },
    {
      title: "Pending",
      value: statistics.pending_recommendations,
      description: "Awaiting a decision",
      icon: Clock,
    },
    {
      title: "Accepted",
      value: statistics.accepted_recommendations,
      description: "Accepted by the team",
      icon: CheckCircle,
    },
    {
      title: "Rejected",
      value: statistics.rejected_recommendations,
      description: "Rejected by the team",
      icon: XCircle,
    },
    {
      title: "High Priority",
      value: statistics.high_priority_recommendations,
      description: "Recommendations needing attention",
      icon: AlertTriangle,
    },
    {
      title: "Estimated Savings",
      value: `${statistics.total_estimated_savings.toFixed(2)} USD`,
      description: "Estimated savings over the observed period",
      icon: IndianRupee,
    },
  ];

  return (
    <div className="p-8">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-white">
          Cloud Overview
        </h2>
        <p className="text-slate-400 mt-1">
          Monitor recommendations and optimization opportunities.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {cards.map((card) => (
          <StatCard key={card.title} {...card} />
        ))}
      </div>

      <div className="mt-8 bg-slate-900 border border-slate-800 rounded-xl p-6">
        <h3 className="text-lg font-semibold text-white">
          Optimization Overview
        </h3>

        <p className="text-sm text-slate-400 mt-2">
          Your system has generated {statistics.total_recommendations}
          {" "}recommendations. {statistics.pending_recommendations}
          {" "}are still awaiting decisions.
        </p>
      </div>
    </div>
  );
}

export default Dashboard;
