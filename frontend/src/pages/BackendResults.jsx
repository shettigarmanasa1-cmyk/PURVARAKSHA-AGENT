import api from "../services/apiService";
import { useEffect, useState } from "react";
import { runBackendAnalysis } from "../services/platformService";

const tools = [
  ["calculate_resistance", "Resistance Analysis"],
  ["calculate_antibiogram", "Antibiogram"],
  ["analyze_trends", "Trend Analysis"],
  ["detect_anomalies", "Anomaly Detection"],
  ["forecast_resistance", "Forecasting"],
  ["assess_risk", "Risk Assessment"],
  ["get_early_warnings", "Early Warnings"]
];

export default function BackendResults({ dataset, selectedTools }) {
  const id = dataset?.backendDatasetId;
  const visibleTools = selectedTools
    ? tools.filter(([name]) => selectedTools.includes(name))
    : tools;
  const [results, setResults] = useState({});
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    setResults({});
    setErrors({});

    if (!id) { setLoading(false); return; }

    setLoading(true);

    Promise.all(visibleTools.map(async ([tool]) => {
      try {
        const result = await runBackendAnalysis(id, tool);
        if (active) {
          setResults(previous => ({ ...previous, [tool]: result }));
        }
      } catch (error) {
        if (active) {
          setErrors(previous => ({
            ...previous,
            [tool]: error.message
          }));
        }
      }
    })).finally(() => {
      if (active) setLoading(false);
    });

    return () => { active = false; };
  }, [id]);


  async function downloadReport() {
    try {
      const response = await api.get(
        `/api/platform/report/${encodeURIComponent(id)}`
      );
      const blob = new Blob(
        [JSON.stringify(response.data, null, 2)],
        {type: "application/json"}
      );
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${id}-backend-report.json`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      window.alert("Report unavailable: " + error.message);
    }
  }

  if (!id) return null;

  return (
    <article style={{
      border: "1px solid #16805d",
      borderRadius: 16,
      padding: 24,
      marginTop: 24
    }}>
      <h2 style={{fontSize: 22, fontWeight: 700}}>
        Connected Backend Analytics
      </h2>
      <p>Shared dataset: {id}</p>
      <button className="primary-button" onClick={downloadReport}>
        Download Backend Analysis Report
      </button>

      <p>Synthetic demonstration. Not clinical findings.</p>
      {loading && <p>Running analytical models...</p>}

      {visibleTools.map(([tool, label]) => (
        <details key={tool} style={{
          padding: 14,
          marginTop: 10,
          border: "1px solid #16805d55",
          borderRadius: 10
        }}>
          <summary style={{cursor: "pointer", fontWeight: 600}}>
            {label} - {results[tool]
              ? "Result received"
              : errors[tool] ? "Failed" : "Pending"}
          </summary>

          {errors[tool] && <p>{errors[tool]}</p>}

          {results[tool] && (
            <>
              <p>{results[tool].method}</p>
<ResistanceChart result={results[tool]} />
              {results[tool].risk_level && (
                <p>Risk: {results[tool].risk_level}</p>
              )}
              <pre style={{
                overflow: "auto",
                maxHeight: 420,
                whiteSpace: "pre-wrap",
                fontSize: 12
              }}>
                {JSON.stringify(results[tool], null, 2)}
              </pre>
            </>
          )}
        </details>
      ))}
    </article>
  );
}


function ResistanceChart({ result }) {
  const rows = Array.isArray(result?.results)
    ? result.results.filter(row =>
        Number.isFinite(row.resistance_percentage)
      )
    : [];

  if (!rows.length) return null;

  return (
    <div style={{padding: 16, marginTop: 12}}>
      <h3>Backend resistance results (%)</h3>
      {rows.map((row, index) => (
        <div key={index} style={{marginTop: 12}}>
          <div>
            {row.period || row.bacteria || `Record ${index + 1}`}
            {" - "}
            {row.resistance_percentage.toFixed(2)}%
          </div>
          <div style={{
            height: 12,
            borderRadius: 6,
            background: "#94a3b833",
            overflow: "hidden"
          }}>
            <div style={{
              width: `${Math.max(0, Math.min(100, row.resistance_percentage))}%`,
              height: "100%",
              background: "#16805d"
            }}/>
          </div>
        </div>
      ))}
    </div>
  );
}
