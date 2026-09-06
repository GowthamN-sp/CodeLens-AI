import { Activity, Gauge, Play, Target, Timer } from "lucide-react";
import EvaluationTable from "../components/evaluation/EvaluationTable";

export default function EvaluationPage({ evaluation, evaluationLoading, onRun }) {
  const metrics = [
    { label: "Retrieval accuracy", value: `${evaluation?.accuracy ?? 0}%`, icon: Target },
    { label: "Passed cases", value: `${evaluation?.passed ?? 0}/${evaluation?.total_cases ?? 0}`, icon: Gauge },
    { label: "Total latency", value: evaluation ? `${evaluation.total_ms} ms` : "—", icon: Timer },
  ];
  return (
    <div className="page-shell">
      <div className="page-header evaluation-header"><div><div className="page-eyebrow"><Gauge size={14} /> Quality & retrieval</div><h1>RAG Evaluation</h1><p>Run a lightweight retrieval test suite against the sample engineering knowledge base.</p></div><button className="primary-button" onClick={onRun} disabled={evaluationLoading}><Play size={15} /> {evaluationLoading ? "Running..." : "Run evaluation"}</button></div>
      <div className="metric-grid">{metrics.map(({ label, value, icon: Icon }) => <div className="metric-card" key={label}><div className="metric-icon"><Icon size={17} /></div><span>{label}</span><strong>{value}</strong></div>)}</div>
      {evaluation ? <div className="section-card"><div className="section-card-head"><div><h2>Evaluation cases</h2><p>Each case checks whether the expected source was retrieved in the top three results.</p></div><span className="evaluation-status"><Activity size={14} /> Completed</span></div><EvaluationTable results={evaluation.results} /></div> : <div className="evaluation-empty"><Gauge size={32} /><h2>No evaluation run yet</h2><p>Run the test suite to see retrieval accuracy, latency and source matching.</p></div>}
    </div>
  );
}
