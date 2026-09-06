import { Bot, User } from "lucide-react";

function renderCitations(text) {
  return text.split(/(\[\d+\])/g).map((part, index) => {
    if (/^\[\d+\]$/.test(part)) return <sup className="citation" key={`${part}-${index}`}>{part.slice(1, -1)}</sup>;
    return <span key={index}>{part}</span>;
  });
}

export default function MessageBubble({ role, content, streaming, sources = [] }) {
  if (role === "user") {
    return (
      <div className="message-row user-row">
        <div className="user-message">{content}</div>
        <div className="avatar user-avatar"><User size={16} /></div>
      </div>
    );
  }

  return (
    <div className="message-row assistant-row">
      <div className="avatar assistant-avatar"><Bot size={16} /></div>
      <div className="assistant-message">
        <div className="message-label">CodeLens AI {streaming && <span className="live-label">LIVE</span>}</div>
        <div className="message-content">{renderCitations(content)}{streaming && <span className="stream-caret">▍</span>}</div>
        {!streaming && sources.length > 0 && (
          <div className="inline-sources">
            {sources.map((source) => <span key={source.source}><span className="source-number">{source.citation_index}</span>{source.source}</span>)}
          </div>
        )}
      </div>
    </div>
  );
}
