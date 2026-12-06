import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

import {
  FileText,
  Download,
  Database,
  Printer,
  FileSpreadsheet,
  FileJson,
  ShieldAlert,
  Activity,
  Info,
  ArrowUpRight,
  CheckCircle2,
  AlertTriangle
} from "lucide-react";

import { useDataset } from "../hooks/DatasetContext";

import {
  buildReport,
  exportSummaryCSV,
  exportAssessmentCSV,
  exportForecastCSV,
  exportReportJSON,
  downloadReport,
  safeFilename
} from "../services/reportService";

import {
  formatRate
} from "../services/forecastService";

import "./../styles/reports.css";

export default function Reports() {
  const { dataset, quality } = useDataset();

  return (
    <ReportWorkspace
      key={dataset?.uploadedAt || "empty"}
      dataset={dataset}
      quality={quality}
    />
  );
}

function ReportWorkspace({ dataset, quality }) {
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const report = useMemo(
    () => buildReport(dataset, quality),
    [dataset, quality]
  );

  function exportFile(type) {
    setError("");
    setNotice("");

    try {
      const name = safeFilename(
        report.metadata.dataset
      );

      const date = new Date()
        .toISOString()
        .slice(0, 10);

      const prefix = `PURVARAKSHA-${name}-${date}`;

      const exports = {
        summary: {
          content: () => exportSummaryCSV(report),
          suffix: "summary.csv"
        },

        assessments: {
          content: () => exportAssessmentCSV(report),
          suffix: "assessments.csv"
        },

        warnings: {
          content: () => exportAssessmentCSV(report, true),
          suffix: "warnings.csv"
        },

        forecasts: {
          content: () => exportForecastCSV(report),
          suffix: "forecasts.csv"
        },

        json: {
          content: () => exportReportJSON(report),
          suffix: "report.json",
          mime: "application/json;charset=utf-8"
        }
      };

      const selected = exports[type];

      if (!selected) {
        throw new Error("Unknown export format.");
      }

      downloadReport(
        selected.content(),
        `${prefix}-${selected.suffix}`,
        selected.mime
      );

      setNotice(
        `Download requested: ${selected.suffix}`
      );

    } catch (exception) {
      setError(
        exception.message || "Export failed."
      );
    }
  }

  return (
    <section className="reports-page">

      <header className="dataset-banner report-banner report-no-print">
        <div>
          <span className="dataset-eyebrow">
            SURVEILLANCE DOCUMENTATION
          </span>

          <h1>Reports &amp; Export</h1>

          <p>
            Generate transparent, evidence-based
            surveillance summaries and export analytical results.
          </p>
        </div>

        <div className="dataset-banner-icon">
          <FileText size={40}/>
        </div>
      </header>

      <div className="dataset-info report-no-print">
        <Info size={18}/>

        <span>
          Reports are generated locally from the active
          dataset. Do not include identifiable patient data.
          Scientific validation remains pending.
        </span>
      </div>

      {!report.available ? (

        <article className="dataset-card">
          <div className="analytics-empty">
            <Database size={45}/>

            <h2>Report unavailable</h2>

            <p>{report.reason}</p>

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

          <article className="dataset-card report-no-print">

            <div className="dataset-card-header">
              <div>
                <h2>
                  <Download size={21}/>
                  Export center
                </h2>

                <p>
                  Download aggregate analytical results.
                  Raw dataset rows are not included.
                </p>
              </div>
            </div>

            <div className="report-export-grid">

              <ExportCard
                icon={FileSpreadsheet}
                title="Surveillance summary"
                description="Dataset counts, quality checks and resistance indicators."
                format="CSV"
                onClick={() => exportFile("summary")}
              />

              <ExportCard
                icon={Activity}
                title="Risk assessments"
                description="Pathogen, antibiotic and specimen-level assessments."
                format="CSV"
                onClick={() => exportFile("assessments")}
              />

              <ExportCard
                icon={ShieldAlert}
                title="Early warning signals"
                description={`${report.warnings.length} high-priority review signals.`}
                format="CSV"
                disabled={!report.warnings.length}
                onClick={() => exportFile("warnings")}
              />

              <ExportCard
                icon={Activity}
                title="Resistance forecasts"
                description={`${report.forecasts.length} available exploratory estimates.`}
                format="CSV"
                disabled={!report.forecasts.length}
                onClick={() => exportFile("forecasts")}
              />

              <ExportCard
                icon={FileJson}
                title="Complete structured report"
                description="Analytical results and limitations in machine-readable format."
                format="JSON"
                onClick={() => exportFile("json")}
              />

              <ExportCard
                icon={Printer}
                title="Printable surveillance report"
                description="Open the browser print dialog and select Save as PDF."
                format="Print / PDF"
                onClick={() => window.print()}
              />

            </div>

            {notice && (
              <div className="report-success" role="status">
                <CheckCircle2 size={18}/>
                {notice}
              </div>
            )}

            {error && (
              <div className="report-error" role="alert">
                <AlertTriangle size={18}/>
                {error}
              </div>
            )}

          </article>

          <article
            id="surveillance-report"
            className="dataset-card report-document"
          >

            <header className="report-document-header">

              <div>
                <span className="dataset-eyebrow">
                  PURVARAKSHA AGENT
                </span>

                <h2>AMR Surveillance Analysis Report</h2>

                <p>
                  AI-Based AMR Early-Warning and Surveillance System
                </p>
              </div>

              <FileText size={35}/>

            </header>

            <div className="report-metadata">

              <div>
                <span>Source dataset</span>
                <strong>{report.metadata.dataset}</strong>
              </div>

              <div>
                <span>Generated on</span>
                <strong>
                  {new Date(
                    report.metadata.generatedAt
                  ).toLocaleString()}
                </strong>
              </div>

              <div>
                <span>Analysis mode</span>
                <strong>{report.metadata.mode}</strong>
              </div>

              <div>
                <span>Report version</span>
                <strong>{report.metadata.version}</strong>
              </div>

            </div>

            <ReportSection title="01. Dataset overview">

              <div className="report-stat-grid">

                <Stat
                  label="Uploaded records"
                  value={report.summary.uploadedRecords}
                />

                <Stat
                  label="Interpretable AST"
                  value={report.summary.interpretableRecords}
                />

                <Stat
                  label="Excluded records"
                  value={report.summary.excludedRecords}
                />

                <Stat
                  label="Pathogen labels"
                  value={report.summary.pathogens}
                />

                <Stat
                  label="Antibiotic labels"
                  value={report.summary.antibiotics}
                />

                <Stat
                  label="Specimen labels"
                  value={report.summary.specimenLabels}
                />

              </div>

              <p className="report-note">
                Reporting-year labels: {
                  report.summary.reportingYears.join(", ") ||
                  "Unavailable"
                }.
                {" "}
                Invalid-year records excluded from risk analysis:
                {" "}
                {report.summary.invalidYearRecords}.
              </p>

            </ReportSection>

            <ReportSection title="02. Data quality">

              <div className="report-stat-grid">

                <Stat
                  label="Completeness"
                  value={formatRate(report.quality.completeness)}
                />

                <Stat
                  label="Uniqueness"
                  value={formatRate(report.quality.uniqueness)}
                />

                <Stat
                  label="Missing cells"
                  value={report.quality.missingCells}
                />

                <Stat
                  label="Incomplete records"
                  value={report.quality.incompleteRecords}
                />

                <Stat
                  label="Duplicate records"
                  value={report.quality.duplicateRecords}
                />

                <Stat
                  label="Total columns"
                  value={report.quality.totalColumns}
                />

              </div>

              <p className="report-note">
                Structural quality checks do not establish
                scientific validity. Duplicate rows have not
                been verified as duplicate isolates.
              </p>

            </ReportSection>

            <ReportSection title="03. Resistance analysis">

              <div className="report-resistance-grid">

                <Stat
                  label="Resistant"
                  value={formatRate(
                    report.resistance.resistantPercent
                  )}
                  detail={`${report.resistance.resistant} records`}
                  tone="resistant"
                />

                <Stat
                  label="Susceptible"
                  value={formatRate(
                    report.resistance.susceptiblePercent
                  )}
                  detail={`${report.resistance.susceptible} records`}
                  tone="susceptible"
                />

                <Stat
                  label="Intermediate"
                  value={formatRate(
                    report.resistance.intermediatePercent
                  )}
                  detail={`${report.resistance.intermediate} records`}
                  tone="intermediate"
                />

              </div>

              <p className="report-note">
                Denominator: {report.resistance.total}
                {" interpretable AST records. "}
                95% Wilson interval: {
                  report.resistance.confidenceInterval
                    ? `${formatRate(report.resistance.confidenceInterval.lower)} - ${formatRate(report.resistance.confidenceInterval.upper)}`
                    : "Unavailable"
                }.
                {" "}
                {report.resistance.smallSample
                  ? "Limited sample size."
                  : "Prototype count threshold met."}
                {" "}
                Pooled descriptive rates are not clinical antibiograms.
              </p>

            </ReportSection>

            <ReportSection title="04. Surveillance risk indicators">

              <div className="report-risk-grid">

                {Object.entries(report.riskSummary).map(
                  ([label, value]) => (
                    <Stat
                      key={label}
                      label={label}
                      value={value}
                      tone={label.toLowerCase().replace(/\s+/g, "-")}
                    />
                  )
                )}

              </div>

              <p className="report-note">
                Indicators describe preliminary screening
                priorities, not confirmed outbreaks.
              </p>

            </ReportSection>

            <ReportSection title="05. Early warning signals">

              {report.warnings.length ? (

                <div className="dataset-table-scroll">

                  <table className="dataset-table">

                    <thead>
                      <tr>
                        <th>Pathogen</th>
                        <th>Antibiotic</th>
                        <th>Specimen</th>
                        <th>Year</th>
                        <th>Records</th>
                        <th>Resistance</th>
                        <th>Indicator</th>
                      </tr>
                    </thead>

                    <tbody>
                      {report.warnings.slice(0, 25).map(item => (
                        <tr key={item.id}>
                          <td>{item.pathogen}</td>
                          <td>{item.antibiotic}</td>
                          <td>{item.specimen}</td>
                          <td>{item.year}</td>
                          <td>{item.total}</td>
                          <td>{formatRate(item.rate)}</td>
                          <td>{item.level}</td>
                        </tr>
                      ))}
                    </tbody>

                  </table>

                </div>

              ) : (

                <p className="report-note">
                  No combinations meet the local high-priority
                  review rules. This does not establish absence
                  of resistance risk.
                </p>

              )}

              {report.warnings.length > 25 && (
                <p className="report-note">
                  Showing the first 25 warning signals.
                  Export the CSV for the complete list.
                </p>
              )}

            </ReportSection>

            <ReportSection title="06. Exploratory forecasts">

              {report.forecasts.length ? (

                <div className="dataset-table-scroll">

                  <table className="dataset-table">

                    <thead>
                      <tr>
                        <th>Pathogen</th>
                        <th>Antibiotic</th>
                        <th>Specimen</th>
                        <th>Forecast year</th>
                        <th>Estimated resistance</th>
                      </tr>
                    </thead>

                    <tbody>
                      {report.forecasts.slice(0, 25).map(item => (
                        <tr key={item.id}>
                          <td>{item.pathogen}</td>
                          <td>{item.antibiotic}</td>
                          <td>{item.specimen}</td>
                          <td>{item.forecast.year}</td>
                          <td>{formatRate(item.forecast.rate)}</td>
                        </tr>
                      ))}
                    </tbody>

                  </table>

                </div>

              ) : (

                <p className="report-note">
                  No eligible exploratory forecasts are available.
                </p>

              )}

              {report.forecasts.length > 25 && (
                <p className="report-note">
                  Showing the first 25 estimates.
                  Export the CSV for all available estimates.
                </p>
              )}

              <p className="report-note">
                Forecast estimates are not validated
                predictions. Prediction intervals are unavailable.
              </p>

            </ReportSection>

            <ReportSection title="07. Limitations and responsible use">

              <ul className="report-limitations">

                {report.limitations.map(item => (
                  <li key={item}>{item}</li>
                ))}

              </ul>

            </ReportSection>

            <footer className="report-document-footer">
              PURVARAKSHA AGENT |
              Preliminary AMR surveillance report |
              Research prototype
            </footer>

          </article>

        </>

      )}

    </section>
  );
}

function ExportCard({
  icon: Icon,
  title,
  description,
  format,
  onClick,
  disabled = false
}) {
  return (
    <article className="report-export-card">

      <div className="report-export-top">

        <div className="dataset-metric-icon">
          <Icon size={23}/>
        </div>

        <span>{format}</span>

      </div>

      <h3>{title}</h3>

      <p>{description}</p>

      <button
        type="button"
        className="dataset-outline-button"
        onClick={onClick}
        disabled={disabled}
      >
        <Download size={16}/>
        {disabled ? "No results available" : "Export"}
      </button>

    </article>
  );
}

function ReportSection({ title, children }) {
  return (
    <section className="report-section">
      <h3>{title}</h3>
      {children}
    </section>
  );
}

function Stat({
  label,
  value,
  detail,
  tone = ""
}) {
  return (
    <div className={`report-stat ${tone}`}>
      <span>{label}</span>

      <strong>{value ?? "N/A"}</strong>

      {detail && <small>{detail}</small>}
    </div>
  );
}
