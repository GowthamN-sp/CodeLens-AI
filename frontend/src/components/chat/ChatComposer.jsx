import { ArrowUp, Square, Library } from "lucide-react";
import { IconButton } from "../ui/Button";
export default function ChatComposer({
  value,
  onChange,
  onSubmit,
  loading,
  onStop,
  filter,
  onFilterChange,
  disabled,
}) {
  return (
    <form className="composer" onSubmit={onSubmit}>
      <label className="sr-only" htmlFor="question">
        Ask your knowledge base
      </label>
      <textarea
        id="question"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Ask a question. Follow the evidence."
        rows={3}
        maxLength={2000}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            if (!loading && !disabled && value.trim()) onSubmit(e);
          }
        }}
      />
      <div className="composer-toolbar">
        <label className="scope-selector">
          <Library size={14} />
          <span className="sr-only">Document scope</span>
          <select
            aria-label="Document scope"
            value={filter}
            onChange={(e) => onFilterChange(e.target.value)}
            disabled={loading}
          >
            <option value="all">All knowledge</option>
            <option value="engineering">Engineering</option>
            <option value="resume">Resume / CV</option>
            <option value="other">Other documents</option>
          </select>
        </label>
        <span className="composer-hint">Shift + Enter for a new line</span>
        {loading ? (
          <IconButton label="Stop generation" onClick={onStop}>
            <Square size={16} />
          </IconButton>
        ) : (
          <IconButton
            label="Send question"
            type="submit"
            className="send-button"
            disabled={disabled || !value.trim()}
          >
            <ArrowUp size={20} />
          </IconButton>
        )}
      </div>
    </form>
  );
}
