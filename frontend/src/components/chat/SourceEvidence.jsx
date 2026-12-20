import { useEffect, useRef } from "react";
import { FileText, X, Layers } from "lucide-react";
import { IconButton } from "../ui/Button";
export default function SourceEvidence({
  sources = [],
  selected,
  onSelect,
  onClose,
  cited = [],
}) {
  const ref = useRef(null);
  useEffect(() => {
    if (selected != null)
      ref.current
        ?.querySelector('[data-selected="true"]')
        ?.scrollIntoView({ block: "nearest" });
  }, [selected]);
  return (
    <aside className="evidence-panel" aria-label="Retrieved evidence" ref={ref}>
      <header>
        <div>
          <div className="eyebrow">CONTEXT WINDOW</div>
          <h2>
            Source evidence <small>{sources.length}</small>
          </h2>
        </div>
        <IconButton label="Close evidence panel" onClick={onClose}>
          <X size={17} />
        </IconButton>
      </header>
      {!sources.length ? (
        <div className="evidence-empty">
          <Layers size={30} />
          <h3>Every answer has a trail.</h3>
          <p>
            Retrieved excerpts will appear here when you ask a question. Inspect
            the evidence behind each citation.
          </p>
          <div className="evidence-placeholder" />
          <div className="evidence-placeholder" />
        </div>
      ) : (
        <div className="evidence-list">
          {sources.map((s, i) => (
            <article
              tabIndex={0}
              className={
                "source-card " +
                (selected === s.citation_index ? "selected" : "")
              }
              data-selected={selected === s.citation_index}
              key={s.source + "-" + s.chunk_index + "-" + i}
            >
              <button
                className="source-card-heading"
                onClick={() => onSelect?.(s.citation_index)}
              >
                <FileText size={16} />
                <strong>{s.source}</strong>
                <span className="source-number">{s.citation_index}</span>
              </button>
              <div className="source-meta">
                <span>Chunk {s.chunk_index ?? "—"}</span>
                <span
                  className={cited.includes(s.citation_index) ? "accent" : ""}
                >
                  {cited.includes(s.citation_index)
                    ? "Cited in answer"
                    : "Retrieved context"}
                </span>
              </div>
              <p>{s.text}</p>
              <div className="source-meta mono">
                Distance{" "}
                {typeof s.distance === "number"
                  ? s.distance.toFixed(4)
                  : "unavailable"}
                {s.page_number && " · Page " + s.page_number}
              </div>
            </article>
          ))}
          <p className="evidence-note">
            Lower distance means closer vectors. It is not a confidence score.
            Citations indicate references made by the model; verify the excerpt
            supports each claim.
          </p>
        </div>
      )}
    </aside>
  );
}
