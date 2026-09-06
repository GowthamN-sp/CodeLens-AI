import { ChevronDown, FileText } from "lucide-react";
import { useState } from "react";

export default function SourceEvidence({ sources }) {
  const [open, setOpen] = useState(false);
  const grouped = sources.reduce((acc, source) => {
    if (!acc[source.citation_index]) acc[source.citation_index] = { source: source.source, chunks: [] };
    acc[source.citation_index].chunks.push(source);
    return acc;
  }, {});

  return (
    <section className="evidence-panel">
      <div className="evidence-head">
        <div>
          <div className="section-kicker">Evidence</div>
          <h3>Sources used for this answer</h3>
        </div>
        <span className="count-badge">{sources.length} chunks</span>
      </div>
      <div className="source-grid">
        {Object.entries(grouped).map(([number, item]) => (
          <div className="source-card" key={number}>
            <div className="source-number">{number}</div>
            <div>
              <strong>{item.source}</strong>
              <span>{item.chunks.length} retrieved chunk{item.chunks.length === 1 ? "" : "s"}</span>
            </div>
          </div>
        ))}
      </div>
      <button className="evidence-toggle" onClick={() => setOpen((value) => !value)}>
        <span><FileText size={15} /> {open ? "Hide" : "View"} retrieved evidence</span>
        <ChevronDown size={16} className={open ? "rotate" : ""} />
      </button>
      {open && (
        <div className="evidence-list">
          {sources.map((source, index) => (
            <article className="evidence-item" key={`${source.source}-${source.chunk_index}-${index}`}>
              <div className="evidence-meta">
                <span>[{source.citation_index}] {source.source}</span>
                <span>Chunk {source.chunk_index ?? 0}</span>
              </div>
              <p>{source.text}</p>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
