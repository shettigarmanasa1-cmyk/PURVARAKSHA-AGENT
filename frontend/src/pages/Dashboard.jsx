import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Database, Microscope, Pill, ShieldAlert,
  ArrowUpRight, Info, Bot
} from "lucide-react";

import { useDataset } from "../hooks/DatasetContext";
import { demoSeries, demoMetrics } from "../data/demoData";
import {
  prepareAnalytics
} from "../services/analyticsService";
import {
  createAnnualTrends
} from "../services/forecastService";
import {
  buildRiskAssessment,
  summarizeRisk
} from "../services/riskService";

const icons = [Database, Microscope, Pill, ShieldAlert];

export default function Dashboard() {
  const { dataset } = useDataset();

  const [selected, setSelected] = useState(0);
  const [activePoint, setActivePoint] = useState(null);

  const dashboard = useMemo(() => {
    if (!dataset) {
      return { mode: "demo" };
    }

    const prepared = prepareAnalytics(dataset);

    if (!prepared.supported) {
      return {
        mode: "unsupported",
        reason: prepared.reason
      };
    }

    const records = prepared.records;

    const groups = new Map();

    records.forEach(record => {
      const key = JSON.stringify([
        record.pathogen,
        record.antibiotic
      ]);

      if (!groups.has(key)) {
        groups.set(key, []);
      }

      groups.get(key).push(record);
    });

    const series = [...groups.entries()].map(
      ([key, group]) => {
        const [pathogen, antibiotic] = JSON.parse(key);
        const annual = createAnnualTrends(group);

        return {
          pathogen,
          antibiotic,
          years: annual.points.map(point => point.year),
          rates: annual.points.map(point => point.rate),
          records: group.length
        };
      }
    ).filter(item => item.years.length > 0);

    const risk = buildRiskAssessment(dataset);

    const riskSummary = risk.supported
      ? summarizeRisk(risk.assessments)
      : {};

    const totalRecords = records.length;

    return {
      mode: "actual",
      series,
      metrics: [
        {
          label: "Interpretable records",
          value: totalRecords.toLocaleString()
        },
        {
          label: "Pathogens",
          value: new Set(records.map(r => r.pathogen)).size
        },
        {
          label: "Antibiotics",
          value: new Set(records.map(r => r.antibiotic)).size
        },
        {
          label: "Early warnings",
          value: risk.supported
            ? risk.warnings.length
            : "N/A"
        }
      ],
      riskSummary,
      riskSupported: risk.supported,
      warningCount: risk.supported
        ? risk.warnings.length
        : 0,
      assessmentCount: risk.supported
        ? risk.assessments.length
        : 0,
      excluded: prepared.excluded
    };
  }, [dataset]);

  const actualMode = dashboard.mode === "actual";

  const seriesList = actualMode
    ? dashboard.series
    : dashboard.mode === "demo"
      ? demoSeries
      : [];

  const safeSelected = Math.min(
    selected,
    Math.max(0, seriesList.length - 1)
  );

  const series = seriesList[safeSelected];

  const metrics = actualMode
    ? dashboard.metrics
    : dashboard.mode === "demo"
      ? demoMetrics
      : [
          { label: "Uploaded records", value: "N/A" },
          { label: "Pathogens", value: "N/A" },
          { label: "Antibiotics", value: "N/A" },
          { label: "Early warnings", value: "N/A" }
        ];

  const riskLevels = actualMode
    ? [
        ["Low", dashboard.riskSummary["Low"] || 0, "#22C55E"],
        ["Moderate", dashboard.riskSummary["Moderate"] || 0, "#EAB308"],
        ["High", dashboard.riskSummary["High"] || 0, "#F97316"],
        ["Critical", dashboard.riskSummary["Critical"] || 0, "#EF4444"],
        [
          "Insufficient evidence",
          dashboard.riskSummary["Insufficient evidence"] || 0,
          "#94A3B8"
        ]
      ]
    : dashboard.mode === "demo"
      ? [
          ["Low", 40, "#22C55E"],
          ["Medium", 30, "#EAB308"],
          ["High", 20, "#F97316"],
          ["Critical", 10, "#EF4444"]
        ]
      : [];

  const riskTotal = riskLevels.reduce(
    (sum, item) => sum + item[1],
    0
  );

  let gradientPosition = 0;

  const donutGradient = riskTotal > 0
    ? `conic-gradient(${riskLevels.map(
        ([label, value, color]) => {
          const start = gradientPosition;
          gradientPosition += (value / riskTotal) * 100;
          return `${color} ${start}% ${gradientPosition}%`;
        }
      ).join(", ")})`
    : "#334155";

  const points = series
    ? series.rates.map((rate, index) => ({
        x: series.rates.length === 1
          ? 332
          : 52 + index * (560 / (series.rates.length - 1)),
        y: 220 - rate * 1.8,
        rate,
        year: series.years[index]
      }))
    : [];

  const line = points.map((point, index) =>
    `${index === 0 ? "M" : "L"}${point.x},${point.y}`
  ).join(" ");

  const area = points.length
    ? `${line} L${points.at(-1).x},220 L${points[0].x},220 Z`
    : "";

  return (
    <section className="dashboard-page">
      <div className="page-heading dashboard-heading">
        <div>
          <span>AMR INTELLIGENCE</span>
          <h1>Surveillance overview</h1>
          <p>Resistance patterns and surveillance indicators.</p>
        </div>

        <Link className="primary-button" to="/agent">
          <Bot size={18}/> Investigate with AI
        </Link>
      </div>

      <div className="demo-notice">
        <Info size={18}/>
        {dashboard.mode === "demo"
          ? "Synthetic demonstration data. Not actual surveillance findings."
          : dashboard.mode === "actual"
            ? "Live calculations from the currently uploaded isolate-level dataset. Not individual patient predictions."
            : `Dataset uploaded, but analytics are unavailable: ${dashboard.reason}`}
      </div>

      <div className="metric-grid">
        {metrics.map((metric, index) => {
          const Icon = icons[index];

          return (
            <article className="metric-card" key={metric.label}>
              <div className="metric-top">
                <div className="feature-icon violet">
                  <Icon size={20}/>
                </div>
                <span>{actualMode ? "DATASET" : "DEMO"}</span>
              </div>
              <p>{metric.label}</p>
              <strong>{metric.value}</strong>
            </article>
          );
        })}
      </div>

      {actualMode && (
        <div className="demo-notice">
          <Info size={18}/>
          {dashboard.excluded} records excluded during AST preparation.
          Risk assessments: {dashboard.assessmentCount}.
          Early warnings: {dashboard.warningCount}.
        </div>
      )}

      <div className="dashboard-grid">
        <article className="chart-card">
          <div className="chart-header">
            <div>
              <h2>Resistance trends</h2>
              <p>
                {actualMode
                  ? "Annual resistance percentages from uploaded records"
                  : "Illustrative annual resistance percentages"}
              </p>
            </div>

            {seriesList.length > 0 && (
              <select
                aria-label="Select pathogen and antibiotic"
                value={safeSelected}
                onChange={e => {
                  setSelected(Number(e.target.value));
                  setActivePoint(null);
                }}
              >
                {seriesList.map((item, index) => (
                  <option
                    value={index}
                    key={`${item.pathogen}-${item.antibiotic}`}
                  >
                    {item.pathogen} - {item.antibiotic}
                  </option>
                ))}
              </select>
            )}
          </div>

          {series ? (
            <>
              <div className="chart-legend">
                <span className="legend-dot"/>
                {series.antibiotic}
              </div>

              {points.length >= 2 ? (
                <svg
                  className="trend-chart"
                  viewBox="0 0 650 265"
                  role="group"
                  aria-label={`Resistance trend for ${series.pathogen}`}
                >
                  <defs>
                    <linearGradient
                      id="chart-fill"
                      x1="0" y1="0" x2="0" y2="1"
                    >
                      <stop offset="0%" stopColor="#34d399" stopOpacity=".35"/>
                      <stop offset="100%" stopColor="#34d399" stopOpacity="0"/>
                    </linearGradient>
                  </defs>

                  {[0, 25, 50, 75, 100].map(value => (
                    <g key={value}>
                      <line
                        x1="52" x2="612"
                        y1={220 - value * 1.8}
                        y2={220 - value * 1.8}
                        className="chart-grid-line"
                      />
                      <text
                        x="40"
                        y={224 - value * 1.8}
                        textAnchor="end"
                        className="chart-text"
                      >
                        {value}%
                      </text>
                    </g>
                  ))}

                  <path d={area} fill="url(#chart-fill)"/>
                  <path
                    d={line}
                    fill="none"
                    stroke="#34d399"
                    strokeWidth="3"
                    strokeLinejoin="round"
                  />

                  {points.map((point, index) => (
                    <g key={point.year}>
                      <text
                        x={point.x}
                        y="246"
                        textAnchor="middle"
                        className="chart-text"
                      >
                        {point.year}
                      </text>

                      <circle
                        cx={point.x}
                        cy={point.y}
                        r={activePoint === index ? 7 : 5}
                        fill="#34d399"
                        stroke="#6ee7b7"
                        strokeWidth="2"
                        tabIndex={0}
                        role="button"
                        aria-label={`${point.year}: ${point.rate}% resistance`}
                        onMouseEnter={() => setActivePoint(index)}
                        onMouseLeave={() => setActivePoint(null)}
                        onFocus={() => setActivePoint(index)}
                        onBlur={() => setActivePoint(null)}
                        onClick={() => setActivePoint(index)}
                        onKeyDown={e => {
                          if (e.key === "Enter" || e.key === " ") {
                            e.preventDefault();
                            setActivePoint(index);
                          }
                        }}
                      />

                      {activePoint === index && (
                        <text
                          x={point.x}
                          y={point.y - 15}
                          textAnchor="middle"
                          className="chart-tooltip"
                        >
                          {point.rate.toFixed(2)}%
                        </text>
                      )}
                    </g>
                  ))}
                </svg>
              ) : (
                <p>
                  At least two annual observations are needed
                  to display a resistance trend.
                </p>
              )}
            </>
          ) : (
            <p>
              {dashboard.mode === "unsupported"
                ? "This dataset cannot be analysed by the current isolate-level analytics module."
                : "No eligible annual resistance observations are available yet."}
            </p>
          )}
        </article>

        <article className="chart-card risk-card">
          <h2>Risk distribution</h2>
          <p>
            {actualMode
              ? "Calculated surveillance assessment categories"
              : "Illustrative category proportions"}
          </p>

          {actualMode && !dashboard.riskSupported ? (
            <p>Risk assessment is unavailable for this dataset.</p>
          ) : riskTotal > 0 ? (
            <div className="risk-body">
              <div
                className="donut"
                style={{ background: donutGradient }}
              >
                <div className="donut-center">
                  <strong>{riskTotal}</strong>
                  <small>{actualMode ? "Assessments" : "Demo"}</small>
                </div>
              </div>

              <div className="risk-details">
                {riskLevels.map(([label, value, color]) => (
                  <div className="risk-legend" key={label}>
                    <span
                      className="risk-dot"
                      style={{ background: color }}
                    />
                    <span>{label}</span>
                    <strong>
                      {actualMode
                        ? value
                        : `${value}%`}
                    </strong>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p>No risk assessments are available.</p>
          )}
        </article>
      </div>

      <div className="bottom-dashboard-grid">
        <article className="chart-card alert-preview">
          <div className="feature-icon orange">
            <ShieldAlert size={23}/>
          </div>

          <div>
            <h2>Early-warning workspace</h2>
            <p>
              {actualMode
                ? `${dashboard.warningCount} surveillance warnings identified by the risk service.`
                : dashboard.mode === "demo"
                  ? "Illustrative alerts only. Upload a dataset for actual assessment."
                  : "Upload a supported isolate-level dataset to calculate warnings."}
            </p>
          </div>

          <Link to="/alerts" className="text-link">
            View alerts <ArrowUpRight size={17}/>
          </Link>
        </article>

        <article className="chart-card ai-preview">
          <div className="feature-icon cyan">
            <Bot size={28}/>
          </div>

          <div>
            <h2>AI Surveillance Agent</h2>
            <p>Investigate AMR using natural-language questions.</p>
            <Link to="/agent" className="primary-button">
              Open AI Agent <ArrowUpRight size={16}/>
            </Link>
          </div>
        </article>
      </div>
    </section>
  );
}
