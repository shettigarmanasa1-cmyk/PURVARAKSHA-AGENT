import ConnectedAnalytics from "./ConnectedAnalytics";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

import {
  Microscope,
  Database,
  Filter,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  BarChart3,
  Table2,
  Info,
  ArrowUpRight,
  Activity
} from "lucide-react";

import { useDataset } from "../hooks/DatasetContext";

import {
  MIN_SAMPLE_SIZE,
  prepareAnalytics,
  getFilterOptions,
  filterRecords,
  calculateResistance,
  groupResistance,
  createAntibiogram,
  getResistanceColor,
  formatPercent
} from "../services/analyticsService";

const EMPTY_FILTERS = {
  pathogen: "",
  antibiotic: "",
  year: "",
  specimen: ""
};

const FILTER_FIELDS = [
  ["pathogen", "Pathogen"],
  ["antibiotic", "Antibiotic"],
  ["year", "Year"],
  ["specimen", "Specimen"]
];

export default function ResistanceAnalytics() {
  const { dataset } = useDataset();
  if (dataset?.backendDatasetId) {
    return <ConnectedAnalytics dataset={dataset} mode="resistance" />;
  }




  return (
    <AnalyticsWorkspace
      key={dataset?.uploadedAt || "empty"}
      dataset={dataset}
    />
  );
}

function AnalyticsWorkspace({ dataset }) {
  const [filters, setFilters] = useState({
    ...EMPTY_FILTERS
  });

  const [comparison, setComparison] = useState(
    "antibiotic"
  );

  const [heatmapMode, setHeatmapMode] = useState(
    "resistantPercent"
  );

  const [selectedCell, setSelectedCell] = useState(null);

  const prepared = useMemo(
    () => prepareAnalytics(dataset),
    [dataset]
  );

  const records = useMemo(
    () => filterRecords(
      prepared.records,
      filters
    ),
    [prepared.records, filters]
  );

  const summary = useMemo(
    () => calculateResistance(records),
    [records]
  );

  const groups = useMemo(
    () => groupResistance(records, comparison),
    [records, comparison]
  );

  const antibiogram = useMemo(
    () => createAntibiogram(records),
    [records]
  );

  const options = useMemo(
    () => Object.fromEntries(
      FILTER_FIELDS.map(([field]) => [
        field,
        getFilterOptions(
          prepared.records,
          field
        )
      ])
    ),
    [prepared.records]
  );

  const metrics = [
    {
      label: "Resistant",
      value: summary.resistantPercent,
      count: summary.resistant,
      icon: ShieldAlert,
      tone: "resistant"
    },
    {
      label: "Susceptible",
      value: summary.susceptiblePercent,
      count: summary.susceptible,
      icon: ShieldCheck,
      tone: "susceptible"
    },
    {
      label: "Intermediate",
      value: summary.intermediatePercent,
      count: summary.intermediate,
      icon: AlertTriangle,
      tone: "intermediate"
    }
  ];

  function updateFilter(field, value) {
    setSelectedCell(null);

    setFilters(previous => ({
      ...previous,
      [field]: value
    }));
  }

  function resetFilters() {
    setSelectedCell(null);
    setFilters({...EMPTY_FILTERS});
  }

  return (
    <section className="analytics-page">

      <header className="dataset-banner">

        <div>
          <span className="dataset-eyebrow">
            AMR ANALYTICAL INTELLIGENCE
          </span>

          <h1>Resistance Analytics</h1>

          <p>
            Explore antimicrobial resistance,
            susceptibility and antibiogram patterns.
          </p>
        </div>

        <div className="dataset-banner-icon">
          <Microscope size={38} strokeWidth={1.5}/>
        </div>

      </header>

      <div className="dataset-info">
        <Info size={18}/>

        <span>
          Local exploratory AST record analysis.
          Scientific validation, breakpoint compatibility
          and isolate deduplication require backend
          integration. Not for clinical decisions.
        </span>
      </div>

      {!dataset || !prepared.supported ? (

        <article className="dataset-card">

          <div className="analytics-empty">

            {dataset
              ? <AlertTriangle size={46}/>
              : <Database size={46}/>}

            <h2>
              {dataset
                ? "Dataset compatibility notice"
                : "No dataset available"}
            </h2>

            <p>
              {dataset
                ? prepared.reason
                : "Upload an AMR dataset to begin analysis."}
            </p>

            <Link
              to="/datasets"
              className="dataset-primary-button"
            >
              {dataset ? "Review dataset" : "Upload dataset"}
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
                {dataset.rows.length.toLocaleString()}
                {" uploaded records | "}
                {prepared.records.length.toLocaleString()}
                {" interpretable AST records"}
              </p>

            </div>

            <Link
              to="/datasets"
              className="dataset-outline-button"
            >
              Change dataset
            </Link>

          </article>

          {prepared.excluded > 0 && (

            <div className="analytics-warning">

              <AlertTriangle size={20}/>

              <span>
                {prepared.excluded.toLocaleString()}
                {" records excluded because of missing "}
                identifiers or unrecognized AST values.
                The original dataset has not been modified.
              </span>

            </div>

          )}

          <article className="dataset-card">

            <div className="dataset-card-header">

              <div>

                <h2>
                  <Filter size={20}/>
                  Analysis filters
                </h2>

                <p>
                  Select records for exploratory analysis.
                </p>

              </div>

              <button
                className="dataset-outline-button"
                onClick={resetFilters}
              >
                <RotateCcw size={15}/>
                Reset filters
              </button>

            </div>

            <div className="analytics-filter-grid">

              {FILTER_FIELDS.map(([field, label]) => (

                <label
                  className="analytics-filter"
                  key={field}
                >

                  <span>{label}</span>

                  <select
                    value={filters[field]}
                    onChange={event =>
                      updateFilter(
                        field,
                        event.target.value
                      )
                    }
                  >

                    <option value="">
                      All
                    </option>

                    {options[field].map(option => (

                      <option
                        value={option}
                        key={option}
                      >
                        {option}
                      </option>

                    ))}

                  </select>

                </label>

              ))}

            </div>

            <div className="analytics-filter-footer">

              <span>
                {records.length.toLocaleString()}
                {" matching records"}
              </span>

              <span>
                {Object.values(filters).filter(Boolean).length}
                {" active filters"}
              </span>

            </div>

          </article>

          <div className="analytics-metric-grid">

            {metrics.map(
              ({label, value, count, icon: Icon, tone}) => (

                <article
                  key={label}
                  className={`analytics-metric-card ${tone}`}
                >

                  <div className="analytics-metric-top">

                    <span>{label}</span>

                    <div className="analytics-status-icon">
                      <Icon size={22}/>
                    </div>

                  </div>

                  <strong>{formatPercent(value)}</strong>

                  <div className="analytics-progress">

                    <div style={{
                      width: `${value ?? 0}%`
                    }}/>

                  </div>

                  <small>
                    {count.toLocaleString()}
                    {" of "}
                    {summary.total.toLocaleString()}
                    {" interpretable records"}
                  </small>

                </article>

              )
            )}

          </div>

          {summary.total === 0 ? (

            <div className="analytics-warning">

              <AlertTriangle size={20}/>

              <span>
                No interpretable records match the filters.
                Reset or change the selected filters.
              </span>

            </div>

          ) : (

            <>

              {summary.smallSample && (

                <div className="analytics-warning">

                  <AlertTriangle size={20}/>

                  <span>
                    Limited sample size: n = {summary.total}.
                    Fewer than {MIN_SAMPLE_SIZE}
                    {" observations. Interpret cautiously."}
                  </span>

                </div>

              )}

              <article className="dataset-card">

                <div className="dataset-card-header">

                  <div>

                    <h2>
                      <Activity size={21}/>
                      Resistance estimate
                    </h2>

                    <p>
                      Descriptive percentage and uncertainty.
                    </p>

                  </div>

                </div>

                <div className="analytics-estimate">

                  <div>

                    <span>Observed resistance</span>

                    <strong>
                      {formatPercent(summary.resistantPercent)}
                    </strong>

                  </div>

                  <div>

                    <span>95% Wilson confidence interval</span>

                    <strong>

                      {formatPercent(
                        summary.confidenceInterval.lower
                      )}

                      {" - "}

                      {formatPercent(
                        summary.confidenceInterval.upper
                      )}

                    </strong>

                  </div>

                </div>

                <div className="analytics-note">

                  Confidence intervals assume independent
                  observations. Repeated isolates and
                  incompatible testing standards may invalidate
                  that assumption. Pooled percentages are not
                  organism-specific clinical antibiograms.

                </div>

              </article>

              <article className="dataset-card">

                <div className="dataset-card-header">

                  <div>

                    <h2>
                      <BarChart3 size={22}/>
                      Resistance comparison
                    </h2>

                    <p>
                      Compare observed resistance percentages.
                    </p>

                  </div>

                  <select
                    className="analytics-select"
                    aria-label="Comparison grouping"
                    value={comparison}
                    onChange={event =>
                      setComparison(event.target.value)
                    }
                  >

                    <option value="antibiotic">
                      By antibiotic
                    </option>

                    <option value="pathogen">
                      By pathogen
                    </option>

                    <option value="year">
                      By year
                    </option>

                    <option value="specimen">
                      By specimen
                    </option>

                  </select>

                </div>

                <div className="analytics-chart">

                  <div className="analytics-axis">

                    {[0, 25, 50, 75, 100].map(value => (

                      <span key={value}>
                        {value}%
                      </span>

                    ))}

                  </div>

                  <div className="analytics-chart-scroll">

                    {groups.map(group => (

                      <div
                        className="analytics-bar-row"
                        key={group.name}
                      >

                        <div className="analytics-bar-label">

                          <span>{group.name}</span>

                          <small>
                            n = {group.total}
                            {group.smallSample
                              ? " | Limited sample"
                              : ""}
                          </small>

                        </div>

                        <div
                          className="analytics-bar-track"
                          title={
                            `${group.resistant}/${group.total}` +
                            " resistant records"
                          }
                        >

                          <div
                            className="analytics-bar-fill"
                            style={{
                              width:
                                `${group.resistantPercent ?? 0}%`
                            }}
                          />

                        </div>

                        <strong>

                          {formatPercent(
                            group.resistantPercent
                          )}

                        </strong>

                      </div>

                    ))}

                  </div>

                </div>

                <div className="analytics-note">

                  Comparisons may combine different organisms,
                  antibiotics, specimens and reporting periods.
                  Apply filters for more meaningful comparisons.

                </div>

              </article>

              <article className="dataset-card">

                <div className="dataset-card-header">

                  <div>

                    <h2>
                      <Table2 size={22}/>
                      Antibiogram heatmap
                    </h2>

                    <p>
                      Select a cell to inspect its AST counts.
                    </p>

                  </div>

                  <select
                    className="analytics-select"
                    aria-label="Antibiogram percentage type"
                    value={heatmapMode}
                    onChange={event =>
                      setHeatmapMode(event.target.value)
                    }
                  >

                    <option value="resistantPercent">
                      Resistance (%R)
                    </option>

                    <option value="susceptiblePercent">
                      Susceptibility (%S)
                    </option>

                    <option value="intermediatePercent">
                      Intermediate (%I)
                    </option>

                  </select>

                </div>

                <div className="analytics-heatmap-content">

                  {antibiogram.limited ? (

                    <div className="analytics-warning">

                      <AlertTriangle size={20}/>

                      <span>
                        Too many pathogen-antibiotic combinations.
                        Apply filters to display the heatmap.
                      </span>

                    </div>

                  ) : (

                    <div className="dataset-table-scroll">

                      <table className="analytics-heatmap">

                        <thead>

                          <tr>

                            <th scope="col">
                              Pathogen / Antibiotic
                            </th>

                            {antibiogram.antibiotics.map(
                              antibiotic => (

                                <th
                                  scope="col"
                                  key={antibiotic}
                                >
                                  {antibiotic}
                                </th>

                              )
                            )}

                          </tr>

                        </thead>

                        <tbody>

                          {antibiogram.matrix.map(row => (

                            <tr key={row.pathogen}>

                              <th scope="row">
                                {row.pathogen}
                              </th>

                              {row.cells.map(cell => {

                                const value = cell[heatmapMode];

                                const tone =
                                  getResistanceColor(value);

                                return (

                                  <td key={cell.antibiotic}>

                                    <button
                                      type="button"
                                      className={
                                        `heatmap-cell ${tone} ${
                                          heatmapMode !==
                                          "resistantPercent"
                                            ? "neutral-mode"
                                            : ""
                                        }`
                                      }
                                      disabled={!cell.total}
                                      aria-label={
                                        `${row.pathogen}, ` +
                                        `${cell.antibiotic}, ` +
                                        formatPercent(value)
                                      }
                                      onClick={() =>
                                        setSelectedCell({
                                          pathogen: row.pathogen,
                                          ...cell
                                        })
                                      }
                                    >

                                      <strong>
                                        {formatPercent(value)}
                                      </strong>

                                      <small>

                                        {cell.total
                                          ? `n = ${cell.total}`
                                          : "No data"}

                                      </small>

                                      {cell.smallSample && (

                                        <span className="heatmap-small-sample">
                                          Limited sample
                                        </span>

                                      )}

                                    </button>

                                  </td>

                                );

                              })}

                            </tr>

                          ))}

                        </tbody>

                      </table>

                    </div>

                  )}

                  {heatmapMode === "resistantPercent" && (

                    <div className="heatmap-legend">

                      <span>
                        <i className="low"/>
                        Below 30% R
                      </span>

                      <span>
                        <i className="moderate"/>
                        30% to below 60% R
                      </span>

                      <span>
                        <i className="high"/>
                        60% R or above
                      </span>

                      <span>
                        <i className="no-data"/>
                        No data
                      </span>

                    </div>

                  )}

                  {selectedCell && (

                    <div className="analytics-cell-details">

                      <div className="analytics-cell-heading">

                        <div>

                          <h3>{selectedCell.pathogen}</h3>

                          <p>{selectedCell.antibiotic}</p>

                        </div>

                        <button
                          className="dataset-outline-button"
                          onClick={() => setSelectedCell(null)}
                        >
                          Close
                        </button>

                      </div>

                      <div className="analytics-cell-grid">

                        <div>
                          <span>Resistant</span>
                          <strong>
                            {selectedCell.resistant}
                          </strong>
                        </div>

                        <div>
                          <span>Susceptible</span>
                          <strong>
                            {selectedCell.susceptible}
                          </strong>
                        </div>

                        <div>
                          <span>Intermediate</span>
                          <strong>
                            {selectedCell.intermediate}
                          </strong>
                        </div>

                        <div>
                          <span>Total records</span>
                          <strong>
                            {selectedCell.total}
                          </strong>
                        </div>

                      </div>

                      <p className="analytics-note">

                        Resistance: {
                          formatPercent(
                            selectedCell.resistantPercent
                          )
                        }

                        {" | 95% Wilson interval: "}

                        {formatPercent(
                          selectedCell.confidenceInterval.lower
                        )}

                        {" - "}

                        {formatPercent(
                          selectedCell.confidenceInterval.upper
                        )}

                      </p>

                    </div>

                  )}

                  <div className="dataset-info">

                    <Info size={17}/>

                    <span>
                      Heatmap colours are descriptive percentage
                      bands, not clinical risk categories.
                      Susceptibility and intermediate views use
                      neutral colours. Small samples are marked.
                    </span>

                  </div>

                </div>

              </article>

              <article className="dataset-card">

                <div className="dataset-card-header">

                  <div>

                    <h2>
                      <Activity size={21}/>
                      Analytical summary
                    </h2>

                    <p>
                      Counts and percentage distribution.
                    </p>

                  </div>

                </div>

                <div className="dataset-table-scroll">

                  <table className="dataset-table">

                    <thead>

                      <tr>
                        <th>AST category</th>
                        <th>Record count</th>
                        <th>Percentage</th>
                      </tr>

                    </thead>

                    <tbody>

                      {metrics.map(metric => (

                        <tr key={metric.label}>

                          <td>{metric.label}</td>

                          <td>{metric.count}</td>

                          <td>
                            {formatPercent(metric.value)}
                          </td>

                        </tr>

                      ))}

                      <tr>

                        <td>
                          <strong>Total interpretable</strong>
                        </td>

                        <td>{summary.total}</td>

                        <td>100%</td>

                      </tr>

                    </tbody>

                  </table>

                </div>

              </article>

            </>

          )}

          <article className="dataset-integration-card">

            <div className="dataset-metric-icon">
              <Activity size={24}/>
            </div>

            <div>

              <h3>ML and analytics integration</h3>

              <p>
                Local descriptive analytics are available.
                Validated AMR analytics and aggregate-data
                processing will be connected to the backend.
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
