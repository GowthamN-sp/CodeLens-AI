import { FileText, RefreshCw, Trash2, Eye } from "lucide-react";
import { IconButton } from "../ui/Button";
function size(bytes) {
  return bytes
    ? bytes < 1024
      ? bytes + " B"
      : (bytes / 1024).toFixed(1) + " KB"
    : "Unavailable";
}
export default function DocumentList({
  documents,
  onPreview,
  onDelete,
  onReindex,
  working,
}) {
  if (!documents.length)
    return (
      <div className="empty-state">
        <FileText size={27} />
        <h2>No matching documents</h2>
        <p>Try a different search or add a document in local mode.</p>
      </div>
    );
  return (
    <div className="table-wrap">
      <table className="document-table">
        <thead>
          <tr>
            <th>Document</th>
            <th>Category</th>
            <th>Chunks</th>
            <th>Size</th>
            <th>Indexed</th>
            <th>
              <span className="sr-only">Actions</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {documents.map((d) => (
            <tr key={d.source}>
              <td>
                <button
                  className="document-name"
                  onClick={() => onPreview(d.source)}
                >
                  <FileText size={19} />
                  <span>
                    <strong>{d.source}</strong>
                    <small>{d.chunks ? "Indexed" : "Awaiting indexing"}</small>
                  </span>
                </button>
              </td>
              <td>
                <span className="type-pill">{d.doc_type}</span>
              </td>
              <td className="mono">{d.chunks}</td>
              <td className="mono">{size(d.size_bytes)}</td>
              <td>
                {d.indexed_at
                  ? new Date(d.indexed_at).toLocaleDateString()
                  : "Unavailable"}
              </td>
              <td>
                <div className="table-actions">
                  <IconButton
                    label={"Preview " + d.source}
                    onClick={() => onPreview(d.source)}
                  >
                    <Eye size={15} />
                  </IconButton>
                  {onReindex && (
                    <IconButton
                      label={"Re-index " + d.source}
                      disabled={working === d.source}
                      onClick={() => onReindex(d.source)}
                    >
                      <RefreshCw size={15} />
                    </IconButton>
                  )}
                  {onDelete && (
                    <IconButton
                      label={"Delete " + d.source}
                      disabled={working === d.source}
                      onClick={() => onDelete(d.source)}
                    >
                      <Trash2 size={15} />
                    </IconButton>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
