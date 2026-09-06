import { ArrowUp, Paperclip, Square } from "lucide-react";

export default function ChatComposer({ value, onChange, onSubmit, disabled, onStop, filter, onFilterChange, onNavigateDocuments }) {
  return (
    <form className="composer" onSubmit={onSubmit}>
      <div className="composer-toolbar">
        <select value={filter} onChange={(event) => onFilterChange(event.target.value)} aria-label="Search scope">
          <option value="all">All knowledge</option>
          <option value="resume">Resume / CV</option>
          <option value="engineering">Engineering docs</option>
          <option value="other">Other documents</option>
        </select>
        <span className="composer-hint">Grounded answers only</span>
      </div>
      <div className="composer-input-row">
        <button type="button" className="attach-button" title="Upload from Documents" onClick={onNavigateDocuments}><Paperclip size={18} /></button>
        <textarea value={value} onChange={(event) => onChange(event.target.value)} placeholder="Ask about your documents..." rows={1} />
        {disabled ? (
          <button type="button" className="send-button stop" onClick={onStop} title="Stop generation"><Square size={15} fill="currentColor" /></button>
        ) : (
          <button type="submit" className="send-button" disabled={!value.trim()} title="Ask"><ArrowUp size={19} /></button>
        )}
      </div>
    </form>
  );
}
