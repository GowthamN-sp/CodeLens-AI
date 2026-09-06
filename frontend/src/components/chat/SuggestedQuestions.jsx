import { ArrowUpRight, Lightbulb } from "lucide-react";

export default function SuggestedQuestions({ onAsk, mode }) {
  const questions = mode === "resume"
    ? [
        "What projects are mentioned in my resume?",
        "What are my strongest technical skills?",
        "Explain my Food Booking project.",
      ]
    : [
        "What database does PulseCart use?",
        "What caused the production incident?",
        "How is Redis used in the system?",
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
