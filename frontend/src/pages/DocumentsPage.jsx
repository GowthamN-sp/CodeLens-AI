import { Database, Filter, FolderOpen, LockKeyhole } from "lucide-react";
import UploadPanel from "../components/documents/UploadPanel";
import DocumentList from "../components/documents/DocumentList";

export default function DocumentsPage({ documents, uploadType, setUploadType, onUpload, uploading, onDelete, onReindex, working }) {
  return (
    <div className="page-shell">
      <div className="page-header">
        <div><div className="page-eyebrow"><Database size={14} /> Knowledge base</div><h1>Documents</h1><p>Manage the files CodeLens AI can retrieve from.</p></div>
      </div>
      <UploadPanel type={uploadType} setType={setUploadType} onUpload={onUpload} uploading={uploading} />
      <div className="section-card">
        <div className="section-card-head"><div><h2>Indexed documents</h2><p>{documents.length} document{documents.length === 1 ? "" : "s"} available to search.</p></div><div className="head-tools"><span><FolderOpen size={14} /> Local storage</span><span><LockKeyhole size={14} /> Private</span></div></div>
        <DocumentList documents={documents} onDelete={onDelete} onReindex={onReindex} working={working} />
      </div>
      <div className="info-strip"><Filter size={16} /><div><strong>Document filters are metadata-aware.</strong><span>Choose Resume, Engineering, or All Knowledge in Chat to keep retrieval focused on the right sources.</span></div></div>
    </div>
  );
}
