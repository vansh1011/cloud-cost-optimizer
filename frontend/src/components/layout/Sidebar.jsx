
import {
  LayoutDashboard,
  ClipboardList,
  UploadCloud,
  Cloud,
  ChevronRight,
} from "lucide-react";

function Sidebar({ activePage, setActivePage }) {
  const navigation = [
    {
      name: "Dashboard",
      icon: LayoutDashboard,
    },
    {
      name: "Recommendations",
      icon: ClipboardList,
    },
    {
      name: "Upload Data",
      icon: UploadCloud,
    },
  ];

  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-stone-200 bg-white">
      {/* Brand */}
      <div className="flex h-20 items-center gap-3 border-b border-stone-100 px-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-stone-900">
          <Cloud size={22} className="text-white" />
        </div>

        <div>
          <h1 className="text-sm font-bold tracking-tight text-stone-900">
            Cloud Optimizer
          </h1>
          <p className="text-xs text-stone-400">
            Cost Intelligence
          </p>
        </div>
      </div>

      {/* Navigation */}
      <div className="flex-1 px-4 py-7">
        <p className="mb-4 px-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-stone-400">
          Workspace
        </p>

        <nav className="space-y-1.5">
          {navigation.map((item) => {
            const Icon = item.icon;
            const isActive = activePage === item.name;

            return (
              <button
                key={item.name}
                onClick={() => setActivePage(item.name)}
                className={`flex w-full items-center justify-between rounded-lg px-3 py-3 text-sm transition ${
                  isActive
                    ? "bg-stone-900 font-medium text-white"
                    : "text-stone-600 hover:bg-stone-100 hover:text-stone-900"
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon size={18} />
                  {item.name}
                </span>

                {isActive && <ChevronRight size={16} />}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer */}
      <div className="border-t border-stone-100 p-5">
        <p className="text-xs font-medium text-stone-700">
          Cloud Cost Optimizer
        </p>
        <p className="mt-1 text-xs text-stone-400">
          Optimization workspace
        </p>
      </div>
    </aside>
  );
}

export default Sidebar;
