import { useState } from "react";
import {
  ArrowRight,
  MessageSquare,
  Braces,
  Database,
  Layers,
  Cpu,
  CheckCheck,
} from "lucide-react";
const steps = [
  [
    "Query",
    MessageSquare,
    "A validated question, limited to 2,000 characters.",
  ],
  [
    "Embedding",
    Braces,
    "The same configured embedding model encodes documents and queries.",
  ],
  [
    "Vector search",
    Database,
    "Chroma locally or owner-scoped PostgreSQL pgvector in production ranks chunks by distance.",
  ],
  [
    "Context",
    Layers,
    "Retrieved text and a numbered source legend form the bounded evidence context.",
  ],
  [
    "LLM",
    Cpu,
    "Ollama or Groq receives grounding rules plus the evidence. Documents are treated as untrusted data.",
  ],
  [
    "Answer",
    CheckCheck,
    "NDJSON carries source metadata and actual provider tokens to the browser.",
  ],
];
export default function Pipeline({ interactive = false }) {
  const [selected, setSelected] = useState(0);
  return (
    <div className="pipeline-wrap">
      <div
        className="pipeline"
        aria-label="Retrieval augmented generation pipeline"
      >
        {steps.map(([label, Icon], i) => (
          <div className="pipeline-pair" key={label}>
            {interactive ? (
              <button
                className={
                  "pipeline-node " + (i === selected ? "selected" : "")
                }
                onClick={() => setSelected(i)}
                aria-pressed={i === selected}
              >
                <Icon size={21} />
                <span>{label}</span>
              </button>
            ) : (
              <div className="pipeline-node">
                <Icon size={21} />
                <span>{label}</span>
              </div>
            )}
            {i < steps.length - 1 && (
              <ArrowRight className="pipeline-arrow" size={17} />
            )}
          </div>
        ))}
      </div>
      {interactive && (
        <p className="pipeline-detail" role="status">
          <strong>{steps[selected][0]} / </strong>
          {steps[selected][2]}
        </p>
      )}
    </div>
  );
}
