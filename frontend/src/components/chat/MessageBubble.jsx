import { useState } from "react";
import { ScanLine, Copy, Check, RefreshCw } from "lucide-react";
import Markdown from "./Markdown";
import { IconButton, SecondaryButton } from "../ui/Button";
import { citedIndices } from "../../utils/stream";
export default function MessageBubble({
  role,
  content,
  streaming,
  sources = [],
  error,
  stopped,
  onInspect,
  onRetry,
  metrics,
}) {
  const [copied, setCopied] = useState(false);
  if (role === "user") return <div className="user-message">{content}</div>;
  const cited = citedIndices(content, sources);
  return (
    <article className="assistant-message">
      <div className="message-label">
        <span className="mini-mark">
          <ScanLine size={17} />
        </span>
        CodeLens AI{streaming && <span className="live-label">STREAMING</span>}
      </div>
      <div className="message-content">
        <Markdown content={content} sources={sources} onInspect={onInspect} />
        {streaming && (
          <span className="stream-caret" aria-label="Generating response" />
        )}
      </div>
      {!content && streaming && (
        <div className="answer-skeleton" aria-label="Waiting for first token">
          <i />
          <i />
          <i />
        </div>
      )}
      {error && (
        <div role="alert" className="inline-error">
          {error}
        </div>
      )}
      {stopped && (
        <p className="muted">
          Generation stopped. This answer may be incomplete.
        </p>
      )}
      {!streaming && (
        <>
          <div className="inline-sources">
            {[
              ...new Map(sources.map((s) => [s.citation_index, s])).values(),
            ].map((s) => (
              <button
                key={s.citation_index}
                onClick={() => onInspect(s.citation_index)}
              >
                <span className="source-number">{s.citation_index}</span>
                {s.source}
                <small>
                  {cited.includes(s.citation_index) ? "Cited" : "Retrieved"}
                </small>
              </button>
            ))}
          </div>
          <div className="message-actions">
            <IconButton
              label={copied ? "Response copied" : "Copy response"}
              disabled={!content}
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(content);
                  setCopied(true);
                } catch {
                  setCopied(false);
                }
              }}
            >
              {copied ? <Check size={15} /> : <Copy size={15} />}
            </IconButton>
            {onRetry && (
              <SecondaryButton onClick={onRetry}>
                <RefreshCw size={14} />
                {error ? "Retry request" : "Regenerate"}
              </SecondaryButton>
            )}
            {metrics?.total_ms != null && (
              <span className="mono muted">
                {(metrics.total_ms / 1000).toFixed(1)}s total
                {metrics.first_token_ms != null
                  ? " · " +
                    (metrics.first_token_ms / 1000).toFixed(1) +
                    "s to first token"
                  : ""}
              </span>
            )}
          </div>
        </>
      )}
    </article>
  );
}
