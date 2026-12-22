
import { useState } from "react";

import Sidebar from "./components/layout/Sidebar";
import Header from "./components/layout/Header";
import Dashboard from "./pages/Dashboard";
import Recommendations from "./pages/Recommendations";
import Upload from "./pages/Upload";
function App() {
  const [activePage, setActivePage] = useState("Dashboard");

  return (
    <div className="min-h-screen bg-slate-950 flex">
      <Sidebar
        activePage={activePage}
        setActivePage={setActivePage}
      />

      <main className="flex-1 min-w-0">
        <Header activePage={activePage} />

        {activePage === "Dashboard" && <Dashboard />}

        {activePage === "Recommendations" && <Recommendations />}

        {activePage === "Upload Data" && <Upload />}
      </main>
    </div>
  );
}

export default App;
