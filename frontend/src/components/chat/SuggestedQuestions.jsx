import { ArrowUpRight, Lightbulb } from "lucide-react";

export default function SuggestedQuestions({ onAsk, mode }) {
  const questions = mode === "resume"
    ? [
        "What projects are described in the engineering samples?",
        "Which service owns event normalization?",
        "What were the incident's corrective actions?",
      ]
    : [
        "How does the Northstar event platform process events?",
        "What authentication and rate limits does the REST API use?",
        "What caused the dashboard delay and how was it resolved?",
      ];

  return (
    <div className="suggested-block">
      <div className="suggested-title"><Lightbulb size={15} /> Try a question</div>
      <div className="suggested-list">
        {questions.map((question) => (
          <button key={question} onClick={() => onAsk(question)}>{question}<ArrowUpRight size={14} /></button>
        ))}
      </div>
    </div>
  );
}
