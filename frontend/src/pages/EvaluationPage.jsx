import { useEffect, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { BarChart3, Play, Target, Timer, CheckCheck } from "lucide-react";
import { PrimaryButton } from "../components/ui/Button";
import EvaluationTable from "../components/evaluation/EvaluationTable";
import { runEvaluation, getEvaluationReport } from "../services/api";
export default function EvaluationPage() {
  const { connection } = useOutletContext();
  const [evaluation, setEvaluation] = useState(null);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");
  useEffect(() => {
    let live = true;
    getEvaluationReport()
      .then((d) => {
        if (live) setEvaluation(d.report);
      })
      .catch((e) => {
        if (live) setError(e.message);
      })
      .finally(() => {
        if (live) setFetching(false);
      });
    return () => {
      live = false;
    };
  }, []);
  async function run() {
    setLoading(true);
    setError("");
    try {
      setEvaluation(await runEvaluation());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }
  const metrics = [
    [
      "Hit@" + (evaluation?.top_k || 3),
      evaluation?.hit_at_k != null
        ? (evaluation.hit_at_k * 100).toFixed(1) + "%"
        : "—",
      Target,
    ],
    [
      "Mean reciprocal rank",
      evaluation?.mrr != null ? evaluation.mrr.toFixed(3) : "—",
      BarChart3,
    ],
    [
      "Mean retrieval latency",
      evaluation?.mean_retrieval_ms != null
        ? evaluation.mean_retrieval_ms + " ms"
        : "—",
      Timer,
    ],
    [
      "Passed cases",
      evaluation ? evaluation.passed + " / " + evaluation.total_cases : "—",
      CheckCheck,
    ],
  ];
  return (
    <div className="page-shell">
      <div className="page-header split">
        <div>
          <div className="eyebrow">
            <BarChart3 size={14} /> MEASURE, THEN IMPROVE
          </div>
          <h1>Retrieval evaluation</h1>
          <p>
            Labeled source tests. Actual measurements. Inspectable outcomes.
          </p>
        </div>
        {connection.health && !connection.health.demo_mode && (
          <PrimaryButton loading={loading} onClick={run}>
            <Play size={15} />
            Run local evaluation
          </PrimaryButton>
        )}
      </div>
      <div className="metric-grid">
        {metrics.map(([label, value, Icon]) => (
          <article className="metric-card section-card" key={label}>
            <Icon size={19} />
            <span>{label}</span>
            <strong>{value}</strong>
          </article>
        ))}
      </div>
      {error && (
        <p role="alert" className="inline-error">
          {error}
        </p>
      )}
      {evaluation ? (
        <section className="section-card">
          <div className="section-card-head">
            <div>
              <h2>Test results</h2>
              <p>
                Executed {new Date(evaluation.evaluated_at).toLocaleString()} ·{" "}
                {evaluation.total_cases} questions · Report v
                {evaluation.report_version}
              </p>
            </div>
          </div>
          <EvaluationTable results={evaluation.results} />
          <div className="report-config mono">
            {evaluation.configuration?.embedding_provider} /{" "}
            {evaluation.configuration?.embedding_model} /{" "}
            {evaluation.configuration?.vector_store}
          </div>
        </section>
      ) : (
        <div className="empty-state">
          <BarChart3 size={32} />
          <h2>
            {fetching
              ? "Loading evaluation report…"
              : "No measured report available"}
          </h2>
          <p>
            Run the labeled retrieval evaluation locally and export
            evaluation/report.json. Public evaluation execution is disabled.
            Metrics remain blank until a real run is available.
          </p>
        </div>
      )}
      <div className="definitions section-card">
        <h2>What the measurements mean</h2>
        <dl>
          <div>
            <dt>Hit@K</dt>
            <dd>
              Fraction of questions with an expected source among the top K
              retrieved chunks.
            </dd>
          </div>
          <div>
            <dt>MRR</dt>
            <dd>
              Mean reciprocal rank of the first chunk from an expected source.
              Missing matches contribute zero.
            </dd>
          </div>
          <div>
            <dt>Retrieval latency</dt>
            <dd>
              Wall-clock query embedding plus vector retrieval time, including
              cold initialization if encountered.
            </dd>
          </div>
          <div>
            <dt>End-to-end generation</dt>
            <dd>
              Not measured by this retrieval suite. Individual chat responses
              report actual first-token and total request latency.
            </dd>
          </div>
        </dl>
        <p className="muted">
          These tests assess source retrieval, not generated-answer
          faithfulness. A matching source does not prove the model's claims are
          correct.
        </p>
      </div>
    </div>
  );
}
