
import { Bell, CircleUserRound } from "lucide-react";

function Header({ activePage }) {
  return (
    <header className="h-20 bg-slate-900 border-b border-slate-800 px-8 flex items-center justify-between">
      <div>
        <h2 className="text-xl font-semibold text-white">
          {activePage}
        </h2>
        <p className="text-sm text-slate-400">
          Manage your cloud cost optimization workspace
        </p>
      </div>

      <div className="flex items-center gap-5">
        <Bell className="text-slate-400" size={20} />
        <div className="flex items-center gap-2 text-slate-300">
          <CircleUserRound size={22} />
          <span className="text-sm">Admin</span>
        </div>
      </div>
    </header>
  );
}

export default Header;
