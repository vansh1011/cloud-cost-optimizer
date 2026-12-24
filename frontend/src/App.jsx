
import { useEffect, useState } from "react";

import Sidebar from "./components/layout/Sidebar";
import Header from "./components/layout/Header";

import Dashboard from "./pages/Dashboard";
import Recommendations from "./pages/Recommendations";
import Upload from "./pages/Upload";

function App() {
  const [activePage, setActivePage] = useState("Dashboard");

  const [theme, setTheme] = useState(
    () => localStorage.getItem("theme") || "light"
  );

  useEffect(() => {
    document.documentElement.classList.toggle(
      "dark",
      theme === "dark"
    );

    localStorage.setItem("theme", theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((current) =>
      current === "light" ? "dark" : "light"
    );
  };

  const renderPage = () => {
    switch (activePage) {
      case "Dashboard":
        return <Dashboard />;
      case "Recommendations":
        return <Recommendations />;
      case "Upload Data":
        return <Upload />;
      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="flex min-h-screen bg-[#f7f6f2]">
      <Sidebar
        activePage={activePage}
        setActivePage={setActivePage}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          activePage={activePage}
          theme={theme}
          toggleTheme={toggleTheme}
        />

        <main className="min-w-0 flex-1">
          {renderPage()}
        </main>
      </div>
    </div>
  );
}

export default App;
