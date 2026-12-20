import { Check, Clock3, X } from "lucide-react";

export default function EvaluationTable({ results = [] }) {
  return (
    <div className="evaluation-table-wrap">
      <table className="evaluation-table">
        <thead>
          <tr>
            <th>Question</th>
            <th>Expected source</th>
            <th>Retrieved source</th>
            <th>Latency</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {results.map((item) => (
            <tr key={item.id}>
              <td>{item.question}</td>
              <td>{item.expected_sources.join(", ")}</td>
              <td>{item.retrieved_sources.join(", ") || "No match"}</td>
              <td>
                <span className="latency">
                  <Clock3 size={13} /> {item.latency_ms} ms
                </span>
              </td>
              <td>
                <span className={`result-badge ${item.pass ? "pass" : "fail"}`}>
                  {item.pass ? <Check size={13} /> : <X size={13} />}
                  {item.pass ? "Pass" : "Fail"}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
