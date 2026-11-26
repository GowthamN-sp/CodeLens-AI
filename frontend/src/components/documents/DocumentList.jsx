import { Database, FileText, MoreHorizontal, RefreshCw, Trash2 } from "lucide-react";

function formatSize(bytes) {
  if (!bytes) return "Local file";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function DocumentList({ documents, onDelete, onReindex, working }) {
  if (!documents.length) {
    return <div className="empty-state"><Database size={28} /><strong>No documents yet</strong><span>Upload your first PDF or TXT file to create a searchable knowledge base.</span></div>;
  }

  return (
    <div className="document-table-wrap">
      <table className="document-table">
        <thead><tr><th>Document</th><th>Type</th><th>Chunks</th><th>Size</th><th /></tr></thead>
        <tbody>
          {documents.map((doc) => (
            <tr key={doc.source}>
              <td><div className="document-name"><span className="file-icon"><FileText size={16} /></span><div><strong>{doc.source}</strong><span>Indexed in the knowledge base</span></div></div></td>
              <td><span className={`type-pill ${doc.doc_type}`}>{doc.doc_type}</span></td>
              <td>{doc.chunks}</td>
              <td>{formatSize(doc.size_bytes)}</td>
              <td>{onDelete && onReindex && <div className="table-actions">
                <button disabled={working === doc.source} onClick={() => onReindex(doc.source)} title="Re-index"><RefreshCw size={15} className={working === doc.source ? "spin" : ""} /></button>
                <button disabled={working === doc.source} onClick={() => onDelete(doc.source)} title="Delete"><Trash2 size={15} /></button>
                <button className="more-button" title="More"><MoreHorizontal size={16} /></button>
              </div>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
