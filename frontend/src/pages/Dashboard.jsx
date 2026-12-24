
import { useEffect, useState } from "react";
import {
  ClipboardList,
  Clock,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  DollarSign,
  TrendingUp,
  RefreshCw,
} from "lucide-react";

import api from "../services/api";
import StatCard from "../components/dashboard/StatCard";

function Dashboard() {
  const [statistics, setStatistics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function fetchStatistics() {
    try {
      setLoading(true);
      setError("");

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

  useEffect(() => {
    fetchStatistics();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#f7f6f2] p-8">
        <p className="text-sm text-stone-500">
          Loading dashboard...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-[#f7f6f2] p-8">
        <div className="rounded-xl border border-rose-200 bg-white p-6">
          <p className="font-medium text-rose-700">{error}</p>
          <button
            onClick={fetchStatistics}
            className="mt-4 rounded-lg bg-stone-900 px-4 py-2 text-sm text-white hover:bg-stone-700"
          >
            Try again
          </button>
        </div>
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
      description: "Approved recommendations",
      icon: CheckCircle2,
    },
    {
      title: "Rejected",
      value: statistics.rejected_recommendations,
      description: "Rejected recommendations",
      icon: XCircle,
    },
    {
      title: "High Priority",
      value: statistics.high_priority_recommendations,
      description: "Requiring attention",
      icon: AlertTriangle,
    },
    {
      title: "Estimated Savings",
      value: `${Number(statistics.total_estimated_savings).toFixed(2)} USD`,
      description: "Combined estimated monthly savings",
      icon: DollarSign,
    },
  ];

  const total = Number(statistics.total_recommendations) || 0;
  const accepted = Number(statistics.accepted_recommendations) || 0;
  const pending = Number(statistics.pending_recommendations) || 0;

  const acceptedPercentage =
    total > 0 ? (accepted / total) * 100 : 0;

  return (
    <div className="min-h-screen bg-[#f7f6f2] p-6 md:p-8">
      <div className="mx-auto max-w-7xl">

        {/* Heading */}
        <div className="mb-9 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="mb-2 text-sm text-stone-500">
              Cloud Cost Intelligence
            </p>

            <h2 className="text-3xl font-semibold tracking-tight text-stone-900">
              Dashboard
            </h2>

            <p className="mt-2 text-sm text-stone-500">
              An overview of your cloud optimization performance.
            </p>
          </div>

          <button
            onClick={fetchStatistics}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-stone-300 bg-white px-4 py-2.5 text-sm font-medium text-stone-700 shadow-sm transition hover:bg-stone-50"
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>

        {/* Statistics */}
        <div className="mb-9">
          <div className="mb-4">
            <h3 className="font-semibold text-stone-800">
              Key Metrics
            </h3>
            <p className="mt-1 text-sm text-stone-500">
              Your optimization activity at a glance.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {cards.map((card) => (
              <StatCard key={card.title} {...card} />
            ))}
          </div>
        </div>

        {/* Overview */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">

          <div className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-emerald-50 p-2.5">
                <TrendingUp className="text-emerald-700" size={20} />
              </div>

              <div>
                <h3 className="font-semibold text-stone-900">
                  Decision Overview
                </h3>
                <p className="text-xs text-stone-400">
                  Recommendation acceptance progress
                </p>
              </div>
            </div>

            <div className="mt-7">
              <div className="mb-2 flex justify-between text-sm">
                <span className="text-stone-500">
                  Accepted recommendations
                </span>
                <span className="font-semibold text-stone-800">
                  {acceptedPercentage.toFixed(0)}%
                </span>
              </div>

              <div className="h-2.5 overflow-hidden rounded-full bg-stone-100">
                <div
                  className="h-full rounded-full bg-emerald-600 transition-all duration-500"
                  style={{ width: `${acceptedPercentage}%` }}
                />
              </div>

              <div className="mt-5 flex justify-between text-sm">
                <span className="text-stone-500">
                  {accepted} accepted
                </span>
                <span className="text-stone-500">
                  {total} total
                </span>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-amber-50 p-2.5">
                <Clock className="text-amber-700" size={20} />
              </div>

              <div>
                <h3 className="font-semibold text-stone-900">
                  Pending Actions
                </h3>
                <p className="text-xs text-stone-400">
                  Recommendations awaiting review
                </p>
              </div>
            </div>

            <h3 className="mt-7 text-4xl font-semibold text-stone-900">
              {pending}
            </h3>

            <p className="mt-2 text-sm text-stone-500">
              Recommendations still need a decision.
            </p>
          </div>
        </div>

      </div>
    </div>
  );
}

export default Dashboard;
