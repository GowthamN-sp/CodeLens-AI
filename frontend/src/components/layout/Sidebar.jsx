import { NavLink, Link, useNavigate } from "react-router-dom";
import {
  MessageSquare,
  Library,
  FlaskConical,
  BarChart3,
  Workflow,
  Settings,
  Plus,
  Github,
  PanelLeftClose,
  PanelLeftOpen,
  Pencil,
  Trash2,
} from "lucide-react";
import Brand from "../ui/Brand";
import { PrimaryButton, IconButton, GhostButton } from "../ui/Button";
export const navigation = [
  ["chat", "AI Workspace", MessageSquare],
  ["documents", "Knowledge Library", Library],
  ["retrieval", "Retrieval Playground", FlaskConical],
  ["evaluation", "Evaluation", BarChart3],
  ["architecture", "Architecture", Workflow],
  ["settings", "Settings", Settings],
];
export default function Sidebar({
  chat,
  connection,
  onClose,
  collapsed,
  onCollapse,
  onRename,
}) {
  const navigate = useNavigate();
  return (
    <aside className={"sidebar " + (collapsed ? "collapsed" : "")}>
      <div className="sidebar-brand">
        <Brand />
        <IconButton
          label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          onClick={onCollapse}
        >
          {collapsed ? (
            <PanelLeftOpen size={18} />
          ) : (
            <PanelLeftClose size={18} />
          )}
        </IconButton>
      </div>
      <PrimaryButton
        className="new-chat"
        onClick={() => {
          chat.newChat();
          navigate("/app/chat");
          onClose();
        }}
      >
        <Plus size={17} />
        <span>New conversation</span>
      </PrimaryButton>
      <div className="sidebar-section-label">WORKSPACE</div>
      <nav aria-label="Workspace">
        {navigation.map(([path, label, Icon]) => (
          <NavLink
            onClick={onClose}
            key={path}
            to={"/app/" + path}
            className={({ isActive }) =>
              "nav-item " + (isActive ? "active" : "")
            }
            title={label}
          >
            <Icon size={18} />
            <span>{label}</span>
            {path === "documents" && connection.documents && (
              <small>{connection.documents.length}</small>
            )}
          </NavLink>
        ))}
      </nav>
      <div className="history">
        <div className="sidebar-section-label">RECENT CONVERSATIONS</div>
        {!chat.conversations.length && (
          <p className="muted history-empty">Your research starts here.</p>
        )}
        {chat.conversations.map((c) => (
          <div
            className={
              "history-item " + (c.id === chat.active ? "selected" : "")
            }
            key={c.id}
          >
            <Link
              to="/app/chat"
              onClick={() => {
                chat.select(c.id);
                onClose();
              }}
              title={c.title}
            >
              <MessageSquare size={13} />
              <span>{c.title}</span>
            </Link>
            <IconButton label={"Rename " + c.title} onClick={() => onRename(c)}>
              <Pencil size={12} />
            </IconButton>
            <IconButton
              label={"Delete " + c.title}
              onClick={() => chat.remove(c.id)}
            >
              <Trash2 size={12} />
            </IconButton>
          </div>
        ))}
      </div>
      <footer>
        <a
          className="nav-item"
          href="https://github.com/GowthamN-sp/CodeLens-AI"
          target="_blank"
          rel="noreferrer"
        >
          <Github size={17} />
          <span>View source code</span>
        </a>
        <div className="connection">
          <span className={"status-dot " + connection.state} />
          <span>
            {connection.state === "connected"
              ? "Backend connected"
              : connection.state === "waking"
                ? "Service waking up"
                : connection.state === "connecting"
                  ? "Connecting to backend"
                  : connection.state === "limited"
                    ? "Rate limit reached"
                    : "Temporarily unavailable"}
          </span>
        </div>
        {connection.state === "connected" && (
          <small className="muted connection-note">
            Database verified · providers checked on use
          </small>
        )}
        {["unavailable", "limited"].includes(connection.state) && (
          <GhostButton onClick={connection.refresh}>
            Retry connection
          </GhostButton>
        )}
      </footer>
    </aside>
  );
}
