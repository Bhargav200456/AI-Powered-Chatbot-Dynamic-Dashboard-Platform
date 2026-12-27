import { useRef, useState } from "react";
import { toPng } from "html-to-image";
import Widget from "./Widget.jsx";
import "./dashboard.css";

const API = "http://localhost:8001";

const EXAMPLES = [
  "Show total revenue and orders with a monthly revenue trend",
  "Compare revenue by region and show the share by category",
  "Table of the top 5 products by units sold",
];

async function api(path, options) {
  const response = await fetch(API + path, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || "Request failed");
  return body;
}

export default function Dashboard({ shown, onShown }) {
  const [request, setRequest] = useState("");
  // "shown" lives in the parent, so it is still there after visiting the chat.
  const dashboard = shown;
  const title = shown?.title;
  const [saving, setSaving] = useState(false);
  const grid = useRef(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const run = async (text, load) => {
    setLoading(true);
    setError("");
    try {
      onShown({ ...(await load()), title: text });
    } catch (e) {
      setError(e instanceof TypeError ? "The dashboard API is not running." : e.message);
    } finally {
      setLoading(false);
    }
  };

  const generate = (text) => {
    if (!text.trim() || loading) return;
    setRequest(text);
    run(text, async () => {
      const body = await api("/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ request: text }),
      });
      return body.dashboard_specification;
    });
  };

  // Stores a picture of the charts, plus their data, only when the user asks.
  const save = async () => {
    setSaving(true);
    setError("");
    try {
      const image = await toPng(grid.current, {
        backgroundColor: getComputedStyle(grid.current.closest(".dashboard")).backgroundColor,
        filter: (node) => node.tagName !== "BUTTON",
      });
      await api("/dashboards", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          request: title,
          specification: { widgets: dashboard.widgets, message: dashboard.message || "" },
          image,
        }),
      });
      onShown({ ...dashboard, saved: true });
    } catch (problem) {
      console.error("Save failed:", problem);
      setError("Could not save to memory. Is the dashboard API running?");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="dashboard">
    <main className="page">
      <a className="back" href="#/">← Back to chat</a>
      <a className="back" href="#/memory">Memory</a>
      <header>
        <h1>Dynamic Dashboard</h1>
        <p>Describe what you want to see. Figures come from the sample sales database.</p>
      </header>

      <form
        onSubmit={(event) => {
          event.preventDefault();
          generate(request);
        }}
      >
        <input
          value={request}
          onChange={(event) => setRequest(event.target.value)}
          placeholder="e.g. Monthly revenue trend for the North region"
          aria-label="Dashboard request"
        />
        <button disabled={loading || !request.trim()}>
          {loading ? "Building..." : "Generate"}
        </button>
      </form>

      <div className="chips">
        {EXAMPLES.map((example) => (
          <button key={example} onClick={() => generate(example)} disabled={loading}>
            {example}
          </button>
        ))}
      </div>

      {error && <p className="notice" role="alert">{error}</p>}

      {dashboard && (
        <section aria-busy={loading}>
          <div className="title-row">
            <h2>{title}</h2>
            {dashboard.widgets.length > 0 && (
              <button onClick={save} disabled={saving || dashboard.saved}>
                {dashboard.saved ? "Saved ✓" : saving ? "Saving..." : "Save to memory"}
              </button>
            )}
          </div>
          {dashboard.message && <p className="notice">{dashboard.message}</p>}
          <div className="grid" ref={grid}>
            {dashboard.widgets.map((widget, index) => (
              <Widget key={`${title}-${index}`} widget={widget} />
            ))}
          </div>
        </section>
      )}
    </main>
    </div>
  );
}
