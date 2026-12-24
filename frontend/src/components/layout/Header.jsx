
import {
  Bell,
  CircleUserRound,
  Sun,
  Moon,
} from "lucide-react";

function Header({ activePage, theme, toggleTheme }) {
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

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={toggleTheme}
          aria-label={
            theme === "light"
              ? "Switch to dark mode"
              : "Switch to light mode"
          }
          title={
            theme === "light"
              ? "Switch to dark mode"
              : "Switch to light mode"
          }
          className="rounded-lg border border-stone-200 p-2.5 text-stone-600 transition hover:bg-stone-100"
        >
          {theme === "light" ? (
            <Moon size={19} />
          ) : (
            <Sun size={19} />
          )}
        </button>

        <button
          type="button"
          aria-label="Notifications"
          className="rounded-lg p-2 text-stone-500 transition hover:bg-stone-100"
        >
          <Bell size={19} />
        </button>

        <div className="mx-1 h-8 w-px bg-stone-200" />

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
