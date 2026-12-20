import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  ArrowRight,
  Github,
  ScanLine,
  FileText,
  ShieldCheck,
  Workflow,
  FlaskConical,
  Terminal,
  Sun,
  Moon,
  Layers,
  CheckCheck,
} from "lucide-react";
import Brand from "../components/ui/Brand";
import { IconButton, SecondaryButton } from "../components/ui/Button";
import Pipeline from "../components/ui/Pipeline";
const previews = [
  {
    q: "How does the event pipeline work?",
    file: "sample-system-architecture.txt",
    text: "The Ingestion API assigns an event identifier and publishes accepted events to the events-ingress Kafka topic. It returns HTTP 202 after the broker acknowledges the write.",
    answer:
      "The gateway validates the request, then the Ingestion API publishes it to Kafka. Independent consumers validate, enrich, and deliver events to the warehouse.",
  },
  {
    q: "What authentication does the API use?",
    file: "sample-rest-api-reference.txt",
    text: "All endpoints require HTTPS and an Authorization: Bearer <service-token> header. Service tokens are scoped to a single workspace.",
    answer:
      "The fictional API uses workspace-scoped bearer service tokens over HTTPS. Access to each endpoint requires the appropriate token scope.",
  },
];
export default function LandingPage({ theme, toggleTheme }) {
  const [preview, setPreview] = useState(0);
  const p = previews[preview];
  return (
    <div className="landing">
      <nav className="landing-nav" aria-label="Main navigation">
        <Brand />
        <div className="landing-links">
          <a href="#capabilities">Capabilities</a>
          <a href="#architecture">Architecture</a>
          <a
            href="https://github.com/GowthamN-sp/CodeLens-AI"
            target="_blank"
            rel="noreferrer"
          >
            GitHub <ArrowUpRight size={12} />
          </a>
        </div>
        <div className="landing-actions">
          <IconButton label="Toggle color theme" onClick={toggleTheme}>
            {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
          </IconButton>
          <Link className="button secondary" to="/app/chat">
            Open workspace <ArrowUpRight size={15} />
          </Link>
        </div>
      </nav>
      <main>
        <section className="landing-hero">
          <div className="hero-grid" aria-hidden="true" />
          <div className="hero-kicker">
            <span className="status-dot connected" /> BUILT FOR CURIOUS
            ENGINEERS
          </div>
          <h1>
            Engineering knowledge.
            <br />
            <span>Reimagined.</span>
          </h1>
          <p>
            Your documentation has the answers.
            <br className="desktop-break" /> CodeLens AI connects the dots—with
            evidence you can inspect.
          </p>
          <div className="hero-actions">
            <Link to="/app/chat" className="button primary">
              Launch live demo <ArrowRight size={17} />
            </Link>
            <a
              className="button secondary"
              href="https://github.com/GowthamN-sp/CodeLens-AI"
              target="_blank"
              rel="noreferrer"
            >
              <Github size={17} /> Explore the code
            </a>
          </div>
          <div className="hero-footnote">
            No sign-up · Fictional engineering documents · Real retrieval &
            streaming
          </div>
        </section>
        <section className="product-preview" aria-labelledby="preview-title">
          <div className="preview-topbar">
            <span>
              <ScanLine size={17} /> CodeLens AI{" "}
              <span className="muted">/ AI Workspace</span>
            </span>
            <span className="sample-label">
              INTERACTIVE SAMPLE · NOT A LIVE ANSWER
            </span>
          </div>
          <div className="preview-body">
            <div className="preview-chat">
              <div className="eyebrow">FROM QUESTION TO UNDERSTANDING</div>
              <h2 id="preview-title">Answers with a paper trail.</h2>
              <p className="muted">
                Explore a curated preview, then ask your own question in the
                live workspace.
              </p>
              <div className="preview-queries">
                {previews.map((item, i) => (
                  <button
                    className={preview === i ? "selected" : ""}
                    key={item.q}
                    onClick={() => setPreview(i)}
                  >
                    {item.q}
                    <ArrowUpRight size={14} />
                  </button>
                ))}
              </div>
              <div className="preview-answer">
                <span className="mini-mark">
                  <ScanLine size={17} />
                </span>
                <p>
                  {p.answer}{" "}
                  <a
                    href="#preview-evidence"
                    className="citation"
                    aria-label="Read sample source 1"
                  >
                    1
                  </a>
                </p>
              </div>
            </div>
            <div className="preview-evidence" id="preview-evidence">
              <div className="eyebrow">
                <Layers size={13} /> RETRIEVED EVIDENCE
              </div>
              <div className="preview-source">
                <FileText size={19} />
                <strong>{p.file}</strong>
                <span className="source-number">1</span>
                <p>{p.text}</p>
                <span className="mono muted">
                  Fictional Northstar sample · excerpt
                </span>
              </div>
              <div className="preview-proof">
                <ShieldCheck size={17} />
                <span>
                  Inspect the source.
                  <br />
                  Make your own judgment.
                </span>
              </div>
            </div>
          </div>
          <div className="preview-bottom">
            <span>
              <Terminal size={13} /> React + FastAPI + RAG
            </span>
            <Link to="/app/chat">
              Try the live workspace <ArrowRight size={14} />
            </Link>
          </div>
        </section>
        <section className="landing-section" id="capabilities">
          <div className="section-heading">
            <div>
              <div className="eyebrow">CONTEXT IS EVERYTHING</div>
              <h2>Built to make knowledge useful.</h2>
            </div>
            <p>
              Go beyond a chat window.
              <br />
              Understand what was retrieved, and why it matters.
            </p>
          </div>
          <div className="feature-grid">
            {[
              [
                FileText,
                "Your documents, connected",
                "Search PDF, text and Markdown through one semantic knowledge layer.",
              ],
              [
                CheckCheck,
                "Evidence you can follow",
                "Open citations, read exact excerpts and inspect chunk metadata.",
              ],
              [
                FlaskConical,
                "Retrieval, under the hood",
                "Experiment with query scope and Top-K. See actual vector distances.",
              ],
              [
                Workflow,
                "Engineering you can inspect",
                "Explore the pipeline and evaluate retrieval with labeled source tests.",
              ],
            ].map(([Icon, title, text]) => (
              <article key={title}>
                <Icon size={23} />
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>
        <section
          className="landing-section architecture-section"
          id="architecture"
        >
          <div className="section-heading">
            <div>
              <div className="eyebrow">NO BLACK BOX</div>
              <h2>A clear path from query to answer.</h2>
            </div>
            <Link className="text-link" to="/app/architecture">
              Explore architecture <ArrowUpRight size={15} />
            </Link>
          </div>
          <Pipeline />
          <div className="stack-line">
            {[
              "React",
              "Vite",
              "FastAPI",
              "Ollama / Groq",
              "Chroma / pgvector",
              "FastEmbed",
            ].map((s) => (
              <span key={s}>{s}</span>
            ))}
          </div>
        </section>
        <section className="privacy-section">
          <ShieldCheck size={26} />
          <div>
            <h2>Public demo. Thoughtful boundaries.</h2>
            <p>
              The demo uses fictional Northstar engineering documents and a
              read-only library. Shared query quotas protect provider usage.
              Local mode supports your own documents; selected excerpts are sent
              to your configured LLM provider. Conversation history stays in
              your browser.
            </p>
          </div>
          <Link className="button secondary" to="/app/documents">
            Browse the knowledge library <ArrowUpRight size={15} />
          </Link>
        </section>
      </main>
      <footer className="landing-footer">
        <Brand />
        <span>
          Designed & built by{" "}
          <a
            href="https://github.com/GowthamN-sp"
            target="_blank"
            rel="noreferrer"
          >
            Gowtham N <ArrowUpRight size={12} />
          </a>
        </span>
        <span>Engineering knowledge. Reimagined.</span>
      </footer>
    </div>
  );
}
