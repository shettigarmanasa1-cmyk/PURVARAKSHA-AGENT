
import { useState } from "react";
import api from "../services/apiService";

const tools = [
  ["get_research_evaluation_summary", "Model Evaluation"],
  ["get_research_model_comparison", "Model Comparison"],
  ["get_research_error_analysis", "Error Analysis"],
  ["get_research_limitations", "Research Limitations"]
];

export default function ResearchEvidence() {
  const [result, setResult] = useState(null);
  const [status, setStatus] = useState("");

  async function load(tool) {
    setResult(null);
    setStatus("Retrieving research evidence...");

    try {
      const response = await api.get(
        `/api/platform/research/${tool}`
      );

      setResult(response.data);
      setStatus(response.data.success
        ? "Research evidence received"
        : "Research evidence unavailable");
    } catch (error) {
      setStatus(error.message);
    }
  }

  return (
    <article className="dataset-card" style={{padding: 24, marginTop: 20}}>
      <h2>Research and Model Evaluation</h2>
      <p>Historical forecasting evidence, not clinical accuracy.</p>

      <div style={{
        display: "flex",
        flexWrap: "wrap",
        gap: 10,
        marginTop: 16
      }}>
        {tools.map(([tool, label]) => (
          <button key={tool} className="primary-button"
            onClick={() => load(tool)}>
            {label}
          </button>
        ))}
      </div>

      <p>{status}</p>

      {result && (
        <pre style={{
          whiteSpace: "pre-wrap",
          overflow: "auto",
          maxHeight: 400
        }}>
          {JSON.stringify(result, null, 2)}
        </pre>
      )}
    </article>
  );
}
