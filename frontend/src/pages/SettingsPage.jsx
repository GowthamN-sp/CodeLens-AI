import { useState } from "react";
import { useOutletContext } from "react-router-dom";
import { Settings, Sun, Moon } from "lucide-react";
import { SecondaryButton, DangerButton } from "../components/ui/Button";
import Dialog from "../components/ui/Dialog";
export default function SettingsPage() {
  const { chat, connection, theme, toggleTheme } = useOutletContext();
  const [confirm, setConfirm] = useState(false);
  return (
    <div className="page-shell">
      <div className="page-header">
        <div className="eyebrow">
          <Settings size={14} /> PREFERENCES
        </div>
        <h1>Your workspace.</h1>
        <p>Appearance, connection and local conversation data.</p>
      </div>
      <div className="settings-list">
        <section className="section-card setting-row">
          <div>
            <h2>Appearance</h2>
            <p>
              Theme is saved in this browser. Motion follows your system
              preference.
            </p>
          </div>
          <SecondaryButton onClick={toggleTheme}>
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}Switch to{" "}
            {theme === "dark" ? "light" : "dark"}
          </SecondaryButton>
        </section>
        <section className="section-card setting-row">
          <div>
            <h2>Backend connection</h2>
            <p>
              {connection.state === "connected"
                ? "Database connected. Providers are checked when used."
                : connection.error || "Waiting for the service."}
            </p>
          </div>
          <SecondaryButton onClick={connection.refresh}>
            Check connection
          </SecondaryButton>
        </section>
        <section className="section-card setting-row">
          <div>
            <h2>Conversation history</h2>
            <p>
              Up to 30 conversations, 60 messages each, stored in this browser.
              Documents are managed separately. Anyone with access to this
              browser profile can read the history.
            </p>
          </div>
          <DangerButton
            onClick={() => setConfirm(true)}
            disabled={!chat.conversations.length}
          >
            Clear history
          </DangerButton>
        </section>
        <section className="section-card">
          <h2>Data & provider privacy</h2>
          <p>
            Questions and selected document excerpts are sent to the configured
            generation provider. Ollama runs locally; Groq is a cloud provider.
            Hosted Hugging Face embeddings also receive text when configured.
            Public demo documents are fictional. Local development has no
            authentication and should bind to localhost.
          </p>
          <p className="muted">
            Provider settings and secrets are controlled by backend environment
            variables.
          </p>
        </section>
      </div>
      {confirm && (
        <Dialog
          title="Clear conversation history?"
          onClose={() => setConfirm(false)}
        >
          <p>
            This removes all conversations saved by CodeLens AI in this browser.
          </p>
          <DangerButton
            onClick={() => {
              chat.clear();
              setConfirm(false);
            }}
          >
            Clear all conversations
          </DangerButton>
        </Dialog>
      )}
    </div>
  );
}
