import { useEffect, useState } from "react";
import Chat from "./Chat.jsx";
import Dashboard from "./Dashboard.jsx";
import Memory from "./Memory.jsx";

// One site, three views: chat "/", "/#/dashboard" and "/#/memory".
export default function App() {
  const [view, setView] = useState(window.location.hash);
  const [shown, setShown] = useState(null);

  useEffect(() => {
    const update = () => setView(window.location.hash);
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);

  const showDashboard = (dashboard) => {
    if (dashboard) setShown(dashboard);
    window.location.hash = "#/dashboard";
  };

  return (
    <>
      {/* The chat stays mounted, so it is unchanged when you come back. */}
      <div hidden={view === "#/dashboard" || view === "#/memory"}>
        <Chat onShowDashboard={showDashboard} />
      </div>
      {view === "#/dashboard" && <Dashboard shown={shown} onShown={setShown} />}
      {view === "#/memory" && <Memory onOpen={showDashboard} />}
    </>
  );
}
