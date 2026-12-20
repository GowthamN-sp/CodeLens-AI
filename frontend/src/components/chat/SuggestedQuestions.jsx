import { ArrowUpRight, Workflow, ShieldCheck, Activity } from "lucide-react";
export default function SuggestedQuestions({ onAsk, documents = [] }) {
  const samples = documents.some((d) => d.source.startsWith("sample-"));
  const questions = samples
    ? [
        ["How does the event pipeline work?", Workflow],
        ["What authentication does the API use?", ShieldCheck],
        ["What caused the dashboard delay?", Activity],
      ]
    : [
        ["Summarize the architecture in these documents.", Workflow],
        ["What security policies are documented?", ShieldCheck],
        ["What incidents and fixes are described?", Activity],
      ];
  return (
    <div className="suggested-list">
      {questions.map(([q, Icon]) => (
        <button key={q} onClick={() => onAsk(q)}>
          <Icon size={17} />
          <span>{q}</span>
          <ArrowUpRight size={14} />
        </button>
      ))}
    </div>
  );
}
