import { lazy, Suspense, useEffect, useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Outlet,
  useLocation,
  Navigate,
  Link,
} from "react-router-dom";
import Sidebar, { navigation } from "./components/layout/Sidebar";
import Topbar from "./components/layout/Topbar";
import Dialog from "./components/ui/Dialog";
import { PrimaryButton, IconButton } from "./components/ui/Button";
import { useChat } from "./hooks/useChat";
import { useConnection } from "./hooks/useConnection";
import { useLocalStorage } from "./hooks/useLocalStorage";
const LandingPage = lazy(() => import("./pages/LandingPage"));
const ChatPage = lazy(() => import("./pages/ChatPage"));
const DocumentsPage = lazy(() => import("./pages/DocumentsPage"));
const RetrievalPage = lazy(() => import("./pages/RetrievalPage"));
const EvaluationPage = lazy(() => import("./pages/EvaluationPage"));
const ArchitecturePage = lazy(() => import("./pages/ArchitecturePage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));
function Skeleton() {
  return (
    <div
      className="page-shell skeleton-page"
      role="status"
      aria-label="Loading page"
    >
      <div className="skeleton" />
      <div className="skeleton" />
      <div className="skeleton" />
    </div>
  );
}
function Workspace({ theme, toggleTheme }) {
  const chat = useChat();
  const connection = useConnection();
  const location = useLocation();
  const [mobile, setMobile] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [renaming, setRenaming] = useState(null);
  const [title, setTitle] = useState("");
  const [evidenceOpen, setEvidenceOpen] = useState(true);
  const [mobileEvidence, setMobileEvidence] = useState(false);
  const route = location.pathname.split("/").pop();
  const label = navigation.find((n) => n[0] === route)?.[1] || "Workspace";
  useEffect(() => {
    setMobile(false);
    document.title = label + " · CodeLens AI";
  }, [label]);
  useEffect(() => {
    if (!mobile) return;
    const previous = document.activeElement;
    const aside = document.querySelector(".sidebar");
    const items = () =>
      [...aside.querySelectorAll("button,a")].filter(
        (el) => el.getClientRects().length,
      );
    items()[0]?.focus();
    const handler = (e) => {
      if (e.key === "Escape") setMobile(false);
      if (e.key === "Tab") {
        const list = items(),
          first = list[0],
          last = list.at(-1);
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    document.addEventListener("keydown", handler);
    return () => {
      document.removeEventListener("keydown", handler);
      previous?.focus();
    };
  }, [mobile]);
  const context = {
    chat,
    connection,
    evidenceOpen,
    setEvidenceOpen,
    mobileEvidence,
    setMobileEvidence,
    theme,
    toggleTheme,
  };
  return (
    <div
      className={
        "app-shell " +
        (collapsed ? "sidebar-collapsed " : "") +
        (mobile ? "nav-open" : "")
      }
    >
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      {mobile && (
        <button
          className="drawer-backdrop"
          aria-label="Close navigation"
          onClick={() => setMobile(false)}
        />
      )}
      <Sidebar
        {...{ chat, connection, collapsed }}
        onCollapse={() => {
          if (window.innerWidth <= 1024) setMobile(false);
          else setCollapsed((v) => !v);
        }}
        onClose={() => setMobile(false)}
        onRename={(c) => {
          setRenaming(c);
          setTitle(c.title);
        }}
      />
      <div className="main-area" inert={mobile ? "" : undefined}>
        <Topbar
          title={label}
          health={connection.health}
          theme={theme}
          toggleTheme={toggleTheme}
          onMenu={() => {
            if (window.innerWidth <= 1024) setMobile((v) => !v);
            else setCollapsed((v) => !v);
          }}
          onEvidence={
            route === "chat"
              ? () => {
                  if (window.innerWidth <= 1200) setMobileEvidence((v) => !v);
                  else setEvidenceOpen((v) => !v);
                }
              : undefined
          }
        />
        {connection.state !== "connected" && (
          <div className="connection-banner" role="status">
            <span>
              {connection.state === "waking"
                ? "The service is waking up. You can explore while it starts."
                : connection.state === "connecting"
                  ? "Connecting to the knowledge service…"
                  : connection.error || "Backend temporarily unavailable."}
            </span>
            {["unavailable", "limited"].includes(connection.state) && (
              <button onClick={connection.refresh}>Retry</button>
            )}
          </div>
        )}
        {chat.storageError && (
          <div className="connection-banner" role="alert">
            Browser storage is full or unavailable. This session may not
            persist.
          </div>
        )}
        <main id="main-content">
          <Suspense fallback={<Skeleton />}>
            <Outlet context={context} />
          </Suspense>
        </main>
      </div>
      {renaming && (
        <Dialog title="Rename conversation" onClose={() => setRenaming(null)}>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              chat.rename(renaming.id, title);
              setRenaming(null);
            }}
          >
            <label>
              Conversation name
              <input
                autoFocus
                maxLength={80}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </label>
            <PrimaryButton type="submit">Save name</PrimaryButton>
          </form>
        </Dialog>
      )}
    </div>
  );
}
export default function App() {
  const [theme, setTheme] = useLocalStorage("codelens-theme", "dark");
  const safeTheme = theme === "light" ? "light" : "dark";
  useEffect(() => {
    document.documentElement.dataset.theme = safeTheme;
  }, [safeTheme]);
  const toggleTheme = () => setTheme((t) => (t === "light" ? "dark" : "light"));
  return (
    <BrowserRouter>
      <Suspense fallback={<Skeleton />}>
        <Routes>
          <Route
            path="/"
            element={
              <LandingPage theme={safeTheme} toggleTheme={toggleTheme} />
            }
          />
          <Route
            path="/app"
            element={<Workspace theme={safeTheme} toggleTheme={toggleTheme} />}
          >
            <Route index element={<Navigate to="chat" replace />} />
            <Route path="chat" element={<ChatPage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="retrieval" element={<RetrievalPage />} />
            <Route path="evaluation" element={<EvaluationPage />} />
            <Route path="architecture" element={<ArchitecturePage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>
          <Route
            path="*"
            element={
              <div className="empty-state">
                <h1>Page not found</h1>
                <Link to="/">Return to CodeLens AI</Link>
              </div>
            }
          />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
