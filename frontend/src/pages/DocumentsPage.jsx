import { useState } from "react";
import { useOutletContext } from "react-router-dom";
import { Library, Search, LockKeyhole } from "lucide-react";
import DocumentList from "../components/documents/DocumentList";
import UploadPanel from "../components/documents/UploadPanel";
import Dialog from "../components/ui/Dialog";
import { DangerButton } from "../components/ui/Button";
import {
  uploadDocument,
  deleteDocument,
  reindexDocument,
  previewDocument,
} from "../services/api";
export default function DocumentsPage() {
  const { connection } = useOutletContext();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [type, setType] = useState("engineering");
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [working, setWorking] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [deleting, setDeleting] = useState(null);
  const [preview, setPreview] = useState(null);
  const readOnly = !connection.health?.document_mutations_enabled;
  const docs = connection.documents?.filter(
    (d) =>
      d.source.toLowerCase().includes(search.toLowerCase()) &&
      (category === "all" || d.doc_type === category),
  );
  async function upload(file) {
    if (!file || uploading) return;
    setUploading(true);
    setProgress(0);
    setError("");
    setNotice("");
    try {
      if (!/\.(pdf|txt|md)$/i.test(file.name))
        throw new Error("Choose a PDF, TXT or Markdown file.");
      const data = await uploadDocument(file, type, setProgress);
      setNotice(data.message);
      await connection.refresh();
    } catch (e) {
      setError(e.message);
    } finally {
      setUploading(false);
    }
  }
  async function mutate(source, action) {
    setWorking(source);
    setError("");
    try {
      await action(source);
      setNotice(source + " updated.");
      await connection.refresh();
    } catch (e) {
      setError(e.message);
    } finally {
      setWorking("");
      setDeleting(null);
    }
  }
  async function inspect(source) {
    setPreview({ source, loading: true });
    try {
      setPreview(await previewDocument(source));
    } catch (e) {
      setPreview({ source, error: e.message });
    }
  }
  return (
    <div className="page-shell">
      <div className="page-header">
        <div className="eyebrow">
          <Library size={14} /> KNOWLEDGE, ORGANIZED
        </div>
        <h1>Knowledge Library</h1>
        <p>
          {connection.health
            ? readOnly
              ? "Explore the fictional engineering documents behind the public demo."
              : "Manage the documentation behind your answers."
            : "Connecting to your document library…"}
        </p>
      </div>
      {readOnly ? (
        <div className="info-strip">
          <LockKeyhole size={18} />
          <span>
            {connection.health
              ? "Public demo · Read-only fictional Northstar samples. Uploads, deletion and re-indexing are disabled."
              : "Document permissions are being verified."}
          </span>
        </div>
      ) : (
        <UploadPanel
          {...{ type, setType, uploading, progress }}
          onUpload={upload}
        />
      )}
      <div className="library-tools">
        <div className="search-input">
          <Search size={17} />
          <input
            aria-label="Search documents"
            placeholder="Search documents…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          aria-label="Filter document category"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          <option value="all">All categories</option>
          <option value="engineering">Engineering</option>
          <option value="resume">Resume / CV</option>
          <option value="other">Other</option>
        </select>
      </div>
      {error && (
        <p className="inline-error" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      <section className="section-card">
        <div className="section-card-head">
          <h2>
            Documents <span className="count-badge">{docs?.length ?? "—"}</span>
          </h2>
          <span className="muted">PDF · TXT · Markdown</span>
        </div>
        {docs ? (
          <DocumentList
            documents={docs}
            onPreview={inspect}
            onDelete={readOnly ? undefined : setDeleting}
            onReindex={readOnly ? undefined : (s) => mutate(s, reindexDocument)}
            working={working}
          />
        ) : (
          <div className="skeleton-page" role="status">
            {connection.state === "unavailable"
              ? "Library unavailable. Retry the backend connection."
              : "Loading the document library…"}
            <div className="skeleton" />
            <div className="skeleton" />
          </div>
        )}
      </section>
      <p className="muted library-note">
        Local uploads are separate from the curated public-demo owner. This app
        has no account authentication; local mode is intended for a trusted
        machine. Indexing dates are shown only when recorded.
      </p>
      {deleting && (
        <Dialog title="Delete document?" onClose={() => setDeleting(null)}>
          <p>
            Remove {deleting} and its indexed chunks? This cannot be undone.
          </p>
          <DangerButton
            loading={working === deleting}
            onClick={() => mutate(deleting, deleteDocument)}
          >
            Delete document
          </DangerButton>
        </Dialog>
      )}
      {preview && (
        <Dialog title={preview.source} onClose={() => setPreview(null)}>
          {preview.loading ? (
            <p role="status">Loading extracted text…</p>
          ) : preview.error ? (
            <p role="alert">{preview.error}</p>
          ) : (
            <>
              <p className="muted">
                {preview.format}
                {preview.truncated ? " · First 24,000 characters" : ""}
              </p>
              <pre className="document-preview">
                {preview.text || "No readable text available."}
              </pre>
            </>
          )}
        </Dialog>
      )}
    </div>
  );
}
