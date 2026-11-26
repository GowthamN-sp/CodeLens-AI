import { Database, Filter, FolderOpen, LockKeyhole } from "lucide-react";
import UploadPanel from "../components/documents/UploadPanel";
import DocumentList from "../components/documents/DocumentList";

export default function DocumentsPage({ documents, uploadType, setUploadType, onUpload, uploading, onDelete, onReindex, working, readOnly }) {
  return (
    <div className="page-shell">
      <div className="page-header">
        <div><div className="page-eyebrow"><Database size={14} /> Knowledge base</div><h1>Documents</h1><p>{readOnly ? "Explore the read-only public engineering sample library." : "Manage the files CodeLens AI can retrieve from."}</p></div>
      </div>
      {!readOnly && <UploadPanel type={uploadType} setType={setUploadType} onUpload={onUpload} uploading={uploading} />}
      <div className="section-card">
        <div className="section-card-head"><div><h2>{readOnly ? "Sample documents" : "Indexed documents"}</h2><p>{documents.length} document{documents.length === 1 ? "" : "s"} available to search.</p></div><div className="head-tools"><span><FolderOpen size={14} /> {readOnly ? "Persistent demo library" : "Local storage"}</span><span><LockKeyhole size={14} /> {readOnly ? "Read-only" : "Private"}</span></div></div>
        <DocumentList documents={documents} onDelete={readOnly ? undefined : onDelete} onReindex={readOnly ? undefined : onReindex} working={working} />
      </div>
      <div className="info-strip"><Filter size={16} /><div><strong>Document filters are metadata-aware.</strong><span>Choose Resume, Engineering, or All Knowledge in Chat to keep retrieval focused on the right sources.</span></div></div>
    </div>
  );
}
