import { useRef, useState } from "react";
import { Upload, LoaderCircle } from "lucide-react";
import { SecondaryButton } from "../ui/Button";
export default function UploadPanel({
  type,
  setType,
  onUpload,
  uploading,
  progress,
}) {
  const input = useRef(null);
  const [drag, setDrag] = useState(false);
  return (
    <section
      className={"upload-panel " + (drag ? "dragging" : "")}
      onDragOver={(e) => {
        e.preventDefault();
        setDrag(true);
      }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        if (!uploading) onUpload(e.dataTransfer.files[0]);
      }}
    >
      <Upload size={25} />
      <div>
        <h3>Bring your documentation.</h3>
        <p>
          Drop a PDF, TXT or Markdown file here. Files are validated, chunked,
          embedded and indexed.
        </p>
        {uploading && (
          <div role="status">
            {progress < 100
              ? "Uploading " + progress + "%"
              : "Upload complete · Extracting, embedding & indexing…"}
            <progress value={progress} max="100" aria-label="Upload progress" />
          </div>
        )}
      </div>
      <div className="upload-actions">
        <select
          aria-label="Upload category"
          value={type}
          onChange={(e) => setType(e.target.value)}
        >
          <option value="engineering">Engineering</option>
          <option value="resume">Resume / CV</option>
          <option value="other">Other</option>
        </select>
        <SecondaryButton
          loading={uploading}
          onClick={() => input.current.click()}
        >
          <Upload size={15} />
          Choose file
        </SecondaryButton>
        <input
          ref={input}
          type="file"
          accept=".pdf,.txt,.md"
          hidden
          onChange={(e) => {
            onUpload(e.target.files[0]);
            e.target.value = "";
          }}
        />
      </div>
    </section>
  );
}
