import {
  LayoutDashboard,
  ClipboardList,
  Settings,
  UploadCloud,
} from "lucide-react";

const navigation = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Recommendations", icon: ClipboardList },
  { name: "Upload Data", icon: UploadCloud },
];

function Sidebar({ activePage, setActivePage }) {
  return (
    <aside className="w-64 min-h-screen bg-slate-900 border-r border-slate-800 p-5">
      <div className="mb-10">
        <h1 className="text-xl font-bold text-white">
          Cloud<span className="text-blue-400">Optimizer</span>
        </h1>
        <p className="text-xs text-slate-500 mt-1">
          Cloud Cost Intelligence
        </p>
      </div>

      <p className="text-xs uppercase tracking-wider text-slate-500 mb-3">
        Workspace
      </p>

      <nav className="space-y-2">
        {navigation.map((item) => {
          const Icon = item.icon;
          const active = activePage === item.name;

          return (
            <button
              key={item.name}
              onClick={() => setActivePage(item.name)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg ${
                active
                  ? "bg-blue-600 text-white"
                  : "text-slate-400 hover:bg-slate-800 hover:text-white"
              }`}
            >
              <Icon size={19} />
              <span>{item.name}</span>
            </button>
          );
        })}
      </nav>

      <div className="mt-10 border-t border-slate-800 pt-5">
        <div className="flex items-center gap-3 text-slate-400">
          <Settings size={18} />
          <span className="text-sm">Settings</span>
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;
