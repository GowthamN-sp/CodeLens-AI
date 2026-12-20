import { useOutletContext } from "react-router-dom";
import { Workflow, Monitor, Server, Database, ShieldCheck } from "lucide-react";
import Pipeline from "../components/ui/Pipeline";
export default function ArchitecturePage() {
  const { connection } = useOutletContext();
  const h = connection.health;
  return (
    <div className="page-shell">
      <div className="page-header">
        <div className="eyebrow">
          <Workflow size={14} /> SYSTEM DESIGN
        </div>
        <h1>From documents to grounded answers.</h1>
        <p>
          An inspectable RAG system with interchangeable local and cloud
          providers.
        </p>
      </div>
      <Pipeline interactive />
      <div className="architecture-grid">
        {[
          [
            Monitor,
            "Frontend",
            "React 18 + Vite",
            "BrowserRouter routes, lazy pages, safe Markdown, browser-local conversations and an incremental NDJSON reader.",
          ],
          [
            Server,
            "Backend",
            "FastAPI + Uvicorn",
            "Separate API routes, validation schemas, ingestion, embeddings, retrieval, generation and evaluation services.",
          ],
          [
            Database,
            "Knowledge layer",
            "PDF · TXT · Markdown",
            "180-word chunks with 36-word overlap by default. Embeddings are generated in batches; source, chunk and document metadata travel with the evidence.",
          ],
          [
            ShieldCheck,
            "Grounding & boundaries",
            "Evidence before generation",
            "Documents are untrusted context. The model is instructed to cite only supplied sources and acknowledge insufficient information. These instructions mitigate prompt injection; they do not guarantee model compliance.",
          ],
        ].map(([Icon, title, sub, text]) => (
          <article className="section-card" key={title}>
            <Icon size={23} />
            <h2>{title}</h2>
            <strong>{sub}</strong>
            <p>{text}</p>
          </article>
        ))}
      </div>
      <div className="section-heading">
        <h2>One codebase. Two deployment paths.</h2>
      </div>
      <div className="deployment-grid">
        <article className="section-card">
          <div className="eyebrow">LOCAL DEVELOPMENT</div>
          <h2>On your machine</h2>
          <ul>
            <li>React/Vite development server</li>
            <li>FastAPI + Ollama (llama3.2:3b default)</li>
            <li>Sentence Transformers embeddings</li>
            <li>Persistent ChromaDB + local documents</li>
            <li>Uploads, deletion and re-indexing enabled</li>
          </ul>
        </article>
        <article className="section-card">
          <div className="eyebrow">CONFIGURED PRODUCTION</div>
          <h2>Public demonstration</h2>
          <ul>
            <li>Vercel frontend + Render API</li>
            <li>Groq generation + FastEmbed ONNX embeddings</li>
            <li>PostgreSQL pgvector with owner scoping</li>
            <li>Idempotent fictional sample seeding before startup</li>
            <li>Read-only library + persistent daily query quota</li>
          </ul>
        </article>
      </div>
      <section className="section-card config-card">
        <h2>Connected configuration</h2>
        {h ? (
          <dl>
            {[
              ["Generation", h.llm_provider + " / " + h.llm_model],
              ["Embedding", h.embedding_provider + " / " + h.embedding_model],
              ["Storage", h.vector_store],
              ["Transport", "HTTP POST → NDJSON → actual provider text chunks"],
              [
                "Evaluation",
                "Labeled retrieval tests, Hit@3, MRR, measured retrieval latency",
              ],
            ].map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="muted">
            Configuration will appear when the backend responds.
          </p>
        )}
        <p className="muted">
          Health verifies database access. Embedding and LLM availability are
          checked on use. Chat questions are independent; previous turns are not
          sent to the model.
        </p>
      </section>
    </div>
  );
}
