import { Bot, Database, Gauge, MessageSquare, Plus, ShieldCheck } from "lucide-react";

const navItems = [
  { id: "chat", label: "Knowledge Chat", icon: MessageSquare },
  { id: "documents", label: "Documents", icon: Database },
  { id: "evaluation", label: "RAG Evaluation", icon: Gauge },
];

export default function Sidebar({ page, onNavigate, onNewChat, documentCount }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-symbol"><Bot size={21} /></div>
        <div>
          <div className="brand-name">CodeLens AI</div>
          <div className="brand-subtitle">Engineering knowledge assistant</div>
        </div>
      </div>

      <div className="sidebar-section-label">Workspace</div>
      <nav className="nav-list">
        <button type="button" className="nav-item new-chat-button" onClick={onNewChat}>
          <Plus size={17} />
          <span>New chat</span>
        </button>
        {navItems.map(({ id, label, icon: Icon }) => (
          <button key={id} className={`nav-item ${page === id ? "active" : ""}`} onClick={() => onNavigate(id)}>
            <Icon size={17} />
            <span>{label}</span>
            {id === "documents" && <span className="nav-badge">{documentCount}</span>}
          </button>
        ))}
      </nav>

      <div className="sidebar-spacer" />

      <div className="local-card">
        <div className="local-icon"><ShieldCheck size={17} /></div>
        <div>
          <strong>Local by design</strong>
          <span>Your documents and LLM run on this machine.</span>
        </div>
      </div>

      <div className="sidebar-footer">
        <span className="online-dot" />
        <span>Ollama powered</span>
      </div>
    </aside>
  );
}
