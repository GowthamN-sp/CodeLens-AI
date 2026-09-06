import { FileUp, LoaderCircle } from "lucide-react";
import { useRef } from "react";

export default function UploadPanel({ type, setType, onUpload, uploading }) {
  const inputRef = useRef(null);
  return (
    <div className="upload-panel">
      <div className="upload-icon"><FileUp size={22} /></div>
      <div className="upload-copy">
        <h3>Add knowledge to CodeLens</h3>
        <p>Upload a PDF or TXT file. It will be chunked, embedded and indexed locally.</p>
      </div>
      <div className="upload-actions">
        <select value={type} onChange={(event) => setType(event.target.value)}>
          <option value="engineering">Engineering document</option>
          <option value="resume">Resume / CV</option>
          <option value="other">Other document</option>
        </select>
        <button onClick={() => inputRef.current?.click()} disabled={uploading}>
          {uploading ? <LoaderCircle size={16} className="spin" /> : <FileUp size={16} />}
          {uploading ? "Indexing..." : "Choose file"}
        </button>
        <input ref={inputRef} type="file" accept=".pdf,.txt" hidden onChange={(event) => onUpload(event.target.files?.[0])} />
      </div>
    </div>
  );
}
