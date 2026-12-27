import { useEffect, useState } from "react";
import HoldButton from "./HoldButton.jsx";
import "./dashboard.css";

const API = "http://localhost:8001/dashboards";

// The visualizations the user chose to keep.
export default function Memory({ onOpen }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const response = await fetch(API);
      if (!response.ok) throw new Error();
      setItems((await response.json()).dashboards);
    } catch {
      setError("Saved visualizations could not be loaded. Is the dashboard API running?");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const remove = async (id) => {
    const response = await fetch(`${API}/${id}`, { method: "DELETE" }).catch(() => null);
    if (!response?.ok) return setError("That item could not be deleted.");
    load();
  };

  return (
    <div className="dashboard">
      <main className="page">
        <a className="back" href="#/">← Back to chat</a>
        <header>
          <h1>Memory</h1>
          <p>Visualizations you saved. Each image shows the figures at the time of saving.</p>
        </header>

        {error && <p className="notice" role="alert">{error}</p>}
        {items?.length === 0 && (
          <p className="notice">Nothing saved yet. Use "Save to memory" on a dashboard.</p>
        )}

        <div className="memory">
          {items?.map((item) => (
            <article className="card" key={item.id}>
              <h3>{item.request}</h3>
              <p className="saved-at">{item.saved_at}</p>
              <img src={item.image} alt={`Saved charts: ${item.request}`} />
              <div className="actions">
                <button
                  onClick={() => onOpen({ ...item.specification, title: item.request, saved: true })}
                >
                  Open
                </button>
                <a href={item.image} download={`visualization-${item.id}.png`}>Download</a>
                <HoldButton onHold={() => remove(item.id)}>Hold to delete</HoldButton>
              </div>
            </article>
          ))}
        </div>
      </main>
    </div>
  );
}
