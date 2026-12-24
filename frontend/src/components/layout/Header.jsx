
import { Bell, CircleUserRound } from "lucide-react";

function Header({ activePage }) {
  const descriptions = {
    Dashboard: "Monitor your cloud optimization performance",
    Recommendations: "Review and manage optimization opportunities",
    "Upload Data": "Import your cloud usage datasets",
  };

  return (
    <header className="sticky top-0 z-20 flex min-h-20 items-center justify-between border-b border-stone-200 bg-white/95 px-6 backdrop-blur md:px-8">
      <div>
        <h2 className="text-lg font-semibold text-stone-900">
          {activePage}
        </h2>

        <p className="mt-0.5 hidden text-xs text-stone-500 sm:block">
          {descriptions[activePage]}
        </p>
      </div>

      <div className="flex items-center gap-4">
        <button
          type="button"
          aria-label="Notifications"
          className="rounded-lg p-2 text-stone-500 transition hover:bg-stone-100 hover:text-stone-900"
        >
          <Bell size={19} />
        </button>

        <div className="h-8 w-px bg-stone-200" />

        <div className="flex items-center gap-2.5">
          <CircleUserRound size={30} className="text-stone-600" />

          <div className="hidden sm:block">
            <p className="text-sm font-medium text-stone-800">
              Admin
            </p>
            <p className="text-xs text-stone-400">
              Workspace
            </p>
          </div>
        </div>
      </div>
    </header>
  );
}

export default Header;
