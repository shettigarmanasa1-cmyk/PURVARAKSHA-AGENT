import ConnectedAnalytics from "./ConnectedAnalytics";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

import {
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Activity,
  Database,
  Info,
  Search,
  ArrowUpRight,
  BellRing,
  Clock,
  ChevronDown,
  ChevronUp
} from "lucide-react";

import { useDataset } from "../hooks/DatasetContext";

import {
  buildRiskAssessment,
  summarizeRisk,
  filterAssessments,
  RISK_LEVELS,
  RISK_CONFIG
} from "../services/riskService";

import {
  formatRate,
  formatChange
} from "../services/forecastService";

const LEVEL_ICONS = {
  Critical: ShieldAlert,
  High: AlertTriangle,
  Moderate: Activity,
  Low: ShieldCheck,
  "Insufficient evidence": Clock
};

function levelClass(level) {
  return level.toLowerCase().replace(/\s+/g, "-");
}

export default function EarlyWarnings() {
  const { dataset } = useDataset();
  if (dataset?.backendDatasetId) {
    return <ConnectedAnalytics dataset={dataset} mode="risk" />;
  }




  return (<>
{(
    <WarningWorkspace
      key={dataset?.uploadedAt || "empty"}
      dataset={dataset}
    />
  )}


</>);
}

function WarningWorkspace({ dataset }) {
  const [level, setLevel] = useState("");
  const [query, setQuery] = useState("");
  const [warningsOnly, setWarningsOnly] = useState(false);
  const [expanded, setExpanded] = useState(null);
  const [page, setPage] = useState(1);

  const result = useMemo(
    () => buildRiskAssessment(dataset),
    [dataset]
  );

  const summary = useMemo(
    () => summarizeRisk(result.assessments),
    [result.assessments]
  );

  const filtered = useMemo(
    () => filterAssessments(
      warningsOnly
        ? result.warnings
        : result.assessments,
      level,
      query
    ),
    [result, warningsOnly, level, query]
  );

  const pageSize = 10;

  const pageCount = Math.max(
    1,
    Math.ceil(filtered.length / pageSize)
  );

  const currentPage = Math.min(page, pageCount);

  const visible = filtered.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  );

  function changeLevel(value) {
    setLevel(value);
    setPage(1);
    setExpanded(null);
  }

  return (
    <section className="risk-page">

      <header className="dataset-banner risk-banner">
        <div>
          <span className="dataset-eyebrow">
            AMR SURVEILLANCE INTELLIGENCE
          </span>

          <h1>Risk Assessment &amp; Early Warnings</h1>

          <p>
            Identify emerging resistance signals,
            inspect evidence and prioritize surveillance review.
          </p>
        </div>

        <div className="dataset-banner-icon">
          <ShieldAlert size={40} strokeWidth={1.5}/>
        </div>
      </header>

      <div className="dataset-info">
        <Info size={18}/>

        <span>
          Preliminary rule-based surveillance indicators.
          These are not clinical risk scores, confirmed
          outbreaks or patient-level predictions.
        </span>
      </div>

      {!dataset || !result.supported ? (

        <article className="dataset-card">
          <div className="analytics-empty">
            <Database size={45}/>

            <h2>
              {dataset
                ? "Dataset not supported"
                : "No dataset available"}
            </h2>

            <p>{result.reason}</p>

            <Link
              to="/datasets"
              className="dataset-primary-button"
            >
              Open Dataset Management
              <ArrowUpRight size={17}/>
            </Link>
          </div>
        </article>

      ) : (

        <>

          <article className="analytics-source">
            <div className="dataset-metric-icon">
              <Database size={23}/>
            </div>

            <div className="analytics-source-details">
              <h3>{dataset.name}</h3>

              <p>
                {result.assessments.length}
                {" assessed pathogen-antibiotic-specimen combinations"}
              </p>
            </div>

            <Link
              to="/datasets"
              className="dataset-outline-button"
            >
              Change dataset
            </Link>
          </article>

          {(result.excluded > 0 ||
            result.excludedYears > 0) && (

            <div className="analytics-warning">
              <AlertTriangle size={19}/>

              <span>
                {result.excluded}
                {" records excluded for invalid AST or identifiers. "}
                {result.excludedYears}
                {" additional records excluded for invalid reporting years."}
              </span>
            </div>

          )}

          <div className="risk-metric-grid">

            {RISK_LEVELS.map(item => {
              const Icon = LEVEL_ICONS[item];

              return (
                <button
                  type="button"
                  key={item}
                  aria-pressed={level === item}
                  className={
                    `risk-metric ${levelClass(item)} ${
                      level === item ? "selected" : ""
                    }`
                  }
                  onClick={() => {
                    setWarningsOnly(false);
                    changeLevel(level === item ? "" : item);
                  }}
                >
                  <div className="risk-metric-heading">
                    <span>{item}</span>
                    <Icon size={23}/>
                  </div>

                  <strong>{summary[item]}</strong>

                  <small>Surveillance combinations</small>
                </button>
              );
            })}

          </div>

          <article className="risk-alert-summary">

            <div className="risk-alert-icon">
              <BellRing size={30}/>
            </div>

            <div>
              <span>EARLY WARNING MONITOR</span>

              <h2>
                {result.warnings.length}
                {" high-priority review signals"}
              </h2>

              <p>
                Review signals are generated from observed
                resistance and eligible annual changes.
              </p>
            </div>

            <button
              className="dataset-outline-button"
              onClick={() => {
                setWarningsOnly(!warningsOnly);
                changeLevel("");
              }}
            >
              {warningsOnly
                ? "Show all assessments"
                : "View warning signals"}
            </button>

          </article>

          <article className="dataset-card">

            <div className="dataset-card-header">
              <div>
                <h2>
                  <Activity size={21}/>
                  Surveillance assessments
                </h2>

                <p>
                  Select an assessment to inspect its evidence.
                </p>
              </div>
            </div>

            <div className="risk-filter-bar">

              <label className="risk-search">
                <Search size={18}/>

                <input
                  aria-label="Search assessments"
                  placeholder="Search pathogen, antibiotic or specimen"
                  value={query}
                  onChange={event => {
                    setQuery(event.target.value);
                    setPage(1);
                    setExpanded(null);
                  }}
                />
              </label>

              <select
                className="analytics-select"
                aria-label="Filter by indicator level"
                value={level}
                onChange={event => {
                  setWarningsOnly(false);
                  changeLevel(event.target.value);
                }}
              >
                <option value="">All indicator levels</option>

                {RISK_LEVELS.map(item => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>

              <button
                className="dataset-outline-button"
                onClick={() => {
                  setQuery("");
                  setWarningsOnly(false);
                  changeLevel("");
                }}
              >
                Reset
              </button>

            </div>

            <div className="risk-assessment-list">

              {visible.length === 0 && (
                <div className="analytics-empty">
                  <Info size={36}/>

                  <h2>No matching assessments</h2>

                  <p>
                    Change the filters or upload additional data.
                  </p>
                </div>
              )}

              {visible.map(item => {

                const Icon = LEVEL_ICONS[item.level];

                const open = expanded === item.id;

                return (
                  <article
                    key={item.id}
                    className={
                      `risk-assessment ${levelClass(item.level)}`
                    }
                  >

                    <button
                      type="button"
                      className="risk-assessment-header"
                      aria-expanded={open}
                      onClick={() =>
                        setExpanded(open ? null : item.id)
                      }
                    >

                      <div className="risk-assessment-icon">
                        <Icon size={24}/>
                      </div>

                      <div className="risk-assessment-title">
                        <h3>{item.pathogen}</h3>

                        <p>
                          {item.antibiotic}
                          {" | "}
                          {item.specimen}
                        </p>

                        <small>
                          Reporting year: {item.year ?? "N/A"}
                          {" | n = "}
                          {item.total}
                        </small>
                      </div>

                      <div className="risk-rate">
                        <strong>{formatRate(item.rate)}</strong>
                        <small>Observed resistance</small>
                      </div>

                      <span className="risk-level-tag">
                        {item.level}
                      </span>

                      {open
                        ? <ChevronUp size={18}/>
                        : <ChevronDown size={18}/>}

                    </button>

                    {open && (

                      <div className="risk-assessment-details">

                        <div className="risk-evidence-grid">

                          <Evidence
                            label="Resistant records"
                            value={item.resistant}
                          />

                          <Evidence
                            label="Susceptible records"
                            value={item.susceptible}
                          />

                          <Evidence
                            label="Intermediate records"
                            value={item.intermediate}
                          />

                          <Evidence
                            label="Historical years"
                            value={item.historicalYears}
                          />

                          <Evidence
                            label="Annual change"
                            value={formatChange(item.annualChange)}
                          />

                          <Evidence
                            label="Model trend"
                            value={item.trend}
                          />

                          <Evidence
                            label="95% Wilson interval"
                            value={
                              item.confidenceInterval
                                ? `${formatRate(item.confidenceInterval.lower)} - ${formatRate(item.confidenceInterval.upper)}`
                                : "N/A"
                            }
                          />

                          <Evidence
                            label="Next reporting-year estimate"
                            value={
                              item.forecast
                                ? `${item.forecast.year}: ${formatRate(item.forecast.rate)}`
                                : "Unavailable"
                            }
                          />

                        </div>

                        <div className="risk-explanation">

                          <h4>Why this indicator was assigned</h4>

                          <ul>
                            {item.reasons.map(reason => (
                              <li key={reason}>{reason}</li>
                            ))}
                          </ul>

                        </div>

                        <div className="risk-explanation">

                          <h4>Suggested surveillance review</h4>

                          <ul>
                            {item.recommendations.map(action => (
                              <li key={action}>{action}</li>
                            ))}
                          </ul>

                        </div>

                        <p className="risk-disclaimer">
                          Forecast estimates do not determine
                          this indicator. Scientific validation,
                          source compatibility and independent
                          isolate verification remain pending.
                        </p>

                      </div>

                    )}

                  </article>
                );
              })}

            </div>

            <div className="risk-pagination">

              <span>
                {filtered.length} matching assessments
              </span>

              <div>

                <button
                  className="dataset-outline-button"
                  disabled={currentPage <= 1}
                  onClick={() => {
                    setPage(currentPage - 1);
                    setExpanded(null);
                  }}
                >
                  Previous
                </button>

                <span>
                  {currentPage} / {pageCount}
                </span>

                <button
                  className="dataset-outline-button"
                  disabled={currentPage >= pageCount}
                  onClick={() => {
                    setPage(currentPage + 1);
                    setExpanded(null);
                  }}
                >
                  Next
                </button>

              </div>

            </div>

          </article>

          <article className="dataset-card">

            <div className="dataset-card-header">
              <div>
                <h2>
                  <Info size={21}/>
                  Indicator methodology
                </h2>

                <p>
                  Transparent prototype screening rules
                </p>
              </div>
            </div>

            <div className="dataset-table-scroll">
              <table className="dataset-table">

                <thead>
                  <tr>
                    <th>Indicator</th>
                    <th>Screening rule</th>
                  </tr>
                </thead>

                <tbody>
                  <tr>
                    <td>Critical</td>
                    <td>
                      Resistance at least 80% and an eligible
                      annual increase of at least 15 percentage points.
                    </td>
                  </tr>

                  <tr>
                    <td>High</td>
                    <td>
                      Resistance at least 60% or an eligible
                      annual increase of at least 15 percentage points.
                    </td>
                  </tr>

                  <tr>
                    <td>Moderate</td>
                    <td>
                      Resistance at least 30%, without meeting
                      a higher indicator rule.
                    </td>
                  </tr>

                  <tr>
                    <td>Low</td>
                    <td>
                      Resistance below 30%, without meeting
                      a higher indicator rule.
                    </td>
                  </tr>

                  <tr>
                    <td>Insufficient evidence</td>
                    <td>
                      Fewer than {RISK_CONFIG.minimumRecords}
                      {" interpretable records in the latest year, "}
                      missing specimen metadata or unavailable results.
                    </td>
                  </tr>
                </tbody>

              </table>
            </div>

            <p className="analytics-note">
              Rules are evaluated from the highest indicator
              to the lowest after evidence checks.
              Thresholds are prototype settings, not validated
              clinical or epidemiological standards.
            </p>

          </article>

          <article className="dataset-integration-card">

            <div className="dataset-metric-icon">
              <Activity size={24}/>
            </div>

            <div>
              <h3>Risk engine integration</h3>

              <p>
                Local screening is available.
                Member 3's validated risk assessment and
                backend early warning modules remain to be connected.
              </p>
            </div>

            <span className="integration-pending">
              Backend pending
            </span>

          </article>

        </>

      )}

    </section>
  );
}

function Evidence({ label, value }) {
  return (
    <div className="risk-evidence">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
