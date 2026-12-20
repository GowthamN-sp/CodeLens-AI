import { useState } from "react";
import { useOutletContext } from "react-router-dom";
import { Search, Timer, FlaskConical } from "lucide-react";
import { PrimaryButton } from "../components/ui/Button";
import Pipeline from "../components/ui/Pipeline";
import { retrieve } from "../services/api";
export default function RetrievalPage() {
  const { connection } = useOutletContext();
  const [query, setQuery] = useState("How does the event pipeline work?");
  const [scope, setScope] = useState("all");
  const [topK, setTopK] = useState(3);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  async function run(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      setResult(await retrieve(query, scope, topK));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }
  return (
    <div className="page-shell">
      <div className="page-header">
        <div className="eyebrow">
          <FlaskConical size={14} /> LOOK INSIDE THE PIPELINE
        </div>
        <h1>Retrieval Playground</h1>
        <p>Ask a query. Inspect the context before the model sees it.</p>
      </div>
      <Pipeline interactive />
      <form className="section-card retrieval-form" onSubmit={run}>
        <label htmlFor="retrieval-query">Semantic search query</label>
        <div className="search-row">
          <div className="search-input">
            <Search size={17} />
            <input
              id="retrieval-query"
              maxLength={2000}
              required
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search engineering knowledge…"
            />
          </div>
          <PrimaryButton
            type="submit"
            loading={loading}
            disabled={!query.trim() || connection.state !== "connected"}
          >
            Retrieve context
          </PrimaryButton>
        </div>
        <div className="filter-row">
          <label>
            Category
            <select value={scope} onChange={(e) => setScope(e.target.value)}>
              <option value="all">All knowledge</option>
              <option value="engineering">Engineering</option>
              <option value="resume">Resume / CV</option>
              <option value="other">Other</option>
            </select>
          </label>
          <label>
            Top-K
            <select
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value))}
            >
              {Array.from(
                { length: connection.health?.demo_mode ? 5 : 8 },
                (_, i) => (
                  <option key={i} value={i + 1}>
                    {i + 1} chunks
                  </option>
                ),
              )}
            </select>
          </label>
          <span className="muted">
            Public queries share the daily demo quota.
          </span>
        </div>
      </form>
      {error && (
        <p className="inline-error" role="alert">
          {error}
        </p>
      )}
      {result ? (
        <section aria-label="Retrieval results">
          <div className="section-card-head">
            <h2>{result.sources.length} ranked chunks</h2>
            <span className="mono">
              <Timer size={14} /> {result.retrieval_ms} ms retrieval
            </span>
          </div>
          {result.sources.map((s, i) => (
            <article className="retrieval-result section-card" key={i}>
              <header>
                <span className="rank">{String(i + 1).padStart(2, "0")}</span>
                <div>
                  <h3>{s.source}</h3>
                  <span className="mono muted">
                    Chunk {s.chunk_index ?? "—"} · {s.doc_type}
                  </span>
                </div>
                <span className="distance mono">
                  Distance {s.distance?.toFixed(4) ?? "unavailable"}
                </span>
              </header>
              <p>{s.text}</p>
              <details>
                <summary>Chunk metadata</summary>
                <pre>{JSON.stringify({ ...s, text: undefined }, null, 2)}</pre>
              </details>
            </article>
          ))}
          {!result.sources.length && (
            <div className="empty-state">
              No indexed chunks match this scope.
            </div>
          )}
        </section>
      ) : (
        <div className="empty-state">
          <Search size={28} />
          <h2>Follow the retrieval trail.</h2>
          <p>
            Results come from your actual vector index. No language model is
            called here.
          </p>
        </div>
      )}
      <p className="info-strip">
        Vector distance measures proximity in the embedding space. Lower is
        closer. Retrieval relevance does not establish factual correctness or
        answer quality.
      </p>
    </div>
  );
}
