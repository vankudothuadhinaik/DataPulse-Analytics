import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
type Metrics = { events: number; users: number; sessions: number; value_sum: number };
type TopEvent = { event: string; count: number };

function App() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [topEvents, setTopEvents] = useState<TopEvent[]>([]);
  const [apiKeyInput, setApiKeyInput] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [hasLoaded, setHasLoaded] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const headers = apiKey ? { "X-API-Key": apiKey } : undefined;
    setMetrics(null);
    setHasLoaded(false);
    setTopEvents([]);
    setLoading(true);
    Promise.all([
      fetch(`${API}/analytics/metrics`, { headers, signal: controller.signal }).then((response) => {
        if (!response.ok) throw new Error(`Metrics request failed (${response.status})`);
        return response.json();
      }),
      fetch(`${API}/analytics/top-events`, { headers, signal: controller.signal }).then((response) => {
        if (!response.ok) throw new Error(`Top events request failed (${response.status})`);
        return response.json();
      }),
    ])
      .then(([nextMetrics, nextEvents]) => {
        setMetrics(nextMetrics);
        setTopEvents(nextEvents);
        setError("");
        setHasLoaded(true);
      })
      .catch((cause: unknown) => {
        if (!(cause instanceof Error) || cause.name !== "AbortError") {
          setError("Could not load analytics. Check the API address and API key.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [apiKey]);

  function connectDashboard(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setApiKey(apiKeyInput.trim());
  }
  const maxEventCount = Math.max(...topEvents.map((entry) => entry.count), 1);

  return (
    <main>
      <header>
        <div><b>DATAPULSE</b><h1>Analytics overview</h1><p>Product-event intelligence dashboard.</p></div>
        <span className={error ? "status status-error" : loading ? "status status-loading" : "status status-live"}>
          {error ? "API unavailable" : loading ? "Connecting…" : hasLoaded ? "Live data" : "Not connected"}
        </span>
      </header>
      {error && <p role="alert" className="error-message">{error}</p>}
      <form className="api-key-form" onSubmit={connectDashboard}>
        <label htmlFor="api-key">API key <small>(only required when API authentication is enabled)</small></label>
        <input
          id="api-key"
          type="password"
          autoComplete="off"
          value={apiKeyInput}
          onChange={(event) => setApiKeyInput(event.target.value)}
          placeholder="Enter the API key if required"
        />
        <button type="submit" disabled={loading}>
          {loading ? "Loading…" : "Connect / refresh"}
        </button>
        <small>The key stays in this browser session and is not saved to local storage or bundled into the app.</small>
      </form>
      <section className="cards">
        {[
          ["Events", metrics?.events ?? 0],
          ["Users", metrics?.users ?? 0],
          ["Sessions", metrics?.sessions ?? 0],
          ["Event value", new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(metrics?.value_sum ?? 0)],
        ].map(([label, value]) => (
          <article key={label}><small>{label}</small><strong>{value}</strong></article>
        ))}
      </section>
      <section className="panel">
        <h2>Top events</h2>
        {topEvents.length === 0 ? <p>No events to display yet.</p> : (
          <div className="event-chart" role="list" aria-label="Top events by count">
            {topEvents.map((item) => {
              const width = Math.max(2, (item.count / maxEventCount) * 100);
              return (
                <div className="event-row" role="listitem" key={item.event}>
                  <span className="event-name" title={item.event}>{item.event}</span>
                  <div className="bar-track" aria-hidden="true">
                    <div className="bar-fill" style={{ width: `${width}%` }} />
                  </div>
                  <strong className="event-count">{item.count}</strong>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
