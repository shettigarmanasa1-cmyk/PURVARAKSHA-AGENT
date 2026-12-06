import ConnectedAnalytics from "./ConnectedAnalytics";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

import {
  Activity,
  TrendingUp,
  CalendarDays,
  Database,
  AlertTriangle,
  Info,
  ChartNoAxesCombined,
  ArrowUpRight,
  Table2
} from "lucide-react";

import { useDataset } from "../hooks/DatasetContext";

import {
  prepareAnalytics,
  getFilterOptions,
  filterRecords,
  MIN_SAMPLE_SIZE
} from "../services/analyticsService";

import {
  createAnnualTrends,
  calculateAnnualChanges,
  forecastResistance,
  detectAnnualAnomalies,
  formatRate,
  formatChange,
  MIN_FORECAST_YEARS,
  ANOMALY_THRESHOLD
} from "../services/forecastService";

export default function Forecasting() {
  const { dataset } = useDataset();
  if (dataset?.backendDatasetId) {
    return <ConnectedAnalytics dataset={dataset} mode="forecast" />;
  }




  return (<>
{(
    <ForecastWorkspace
      key={dataset?.uploadedAt || "empty"}
      dataset={dataset}
    />
  )}


</>);
}

function ForecastWorkspace({ dataset }) {
  const [pathogen, setPathogen] = useState("");
  const [antibiotic, setAntibiotic] = useState("");
  const [specimen, setSpecimen] = useState("");
  const [horizon, setHorizon] = useState(3);

  const prepared = useMemo(
    () => prepareAnalytics(dataset),
    [dataset]
  );

  const pathogens = useMemo(
    () => getFilterOptions(prepared.records, "pathogen"),
    [prepared.records]
  );

  const pathogenRecords = useMemo(
    () => filterRecords(prepared.records, { pathogen }),
    [prepared.records, pathogen]
  );

  const antibiotics = useMemo(
    () => getFilterOptions(pathogenRecords, "antibiotic"),
    [pathogenRecords]
  );

  const combinationRecords = useMemo(
    () => filterRecords(
      pathogenRecords,
      { antibiotic }
    ),
    [pathogenRecords, antibiotic]
  );

  const specimens = useMemo(
    () => getFilterOptions(
      combinationRecords,
      "specimen"
    ),
    [combinationRecords]
  );

  const ready = Boolean(
    pathogen &&
    antibiotic &&
    specimen
  );

  const records = useMemo(
    () => ready
      ? filterRecords(
          combinationRecords,
          { specimen }
        )
      : [],
    [combinationRecords, specimen, ready]
  );

  const annual = useMemo(
    () => createAnnualTrends(records),
    [records]
  );

  const changes = useMemo(
    () => calculateAnnualChanges(annual.points),
    [annual.points]
  );

  const forecast = useMemo(
    () => specimen === "Not specified"
      ? {
          available: false,
          reason: "Specimen metadata is required for forecasting.",
          predictions: [],
          model: null
        }
      : forecastResistance(
          annual.points,
          horizon
        ),
    [annual.points, horizon, specimen]
  );

  const anomalies = useMemo(
    () => detectAnnualAnomalies(annual.points),
    [annual.points]
  );

  const flagged = anomalies.filter(
    item => item.flagged
  );

  const latest = annual.points.at(-1);
  const latestChange = changes.at(-1);

  return (
    <section className="forecast-page">

      <header className="dataset-banner">
        <div>
          <span className="dataset-eyebrow">
            PREDICTIVE AMR INTELLIGENCE
          </span>

          <h1>Forecasting &amp; Trends</h1>

          <p>
            Explore historical resistance, preliminary
            forecasts and unusual annual changes.
          </p>
        </div>

        <div className="dataset-banner-icon">
          <ChartNoAxesCombined size={38}/>
        </div>
      </header>

      <div className="dataset-info">
        <Info size={18}/>
        <span>
          Exploratory surveillance analysis only.
          This local prototype does not provide
          patient-level predictions or clinical advice.
        </span>
      </div>

      {!dataset || !prepared.supported ? (

        <article className="dataset-card">
          <div className="analytics-empty">
            <Database size={44}/>

            <h2>
              {dataset
                ? "Dataset not supported"
                : "No dataset available"}
            </h2>

            <p>{prepared.reason}</p>

            <Link
              to="/datasets"
              className="dataset-primary-button"
            >
              Open Dataset Management
              <ArrowUpRight size={16}/>
            </Link>
          </div>
        </article>

      ) : (

        <>

          <article className="analytics-source">
            <div className="dataset-metric-icon">
              <Database size={22}/>
            </div>

            <div className="analytics-source-details">
              <h3>{dataset.name}</h3>

              <p>
                {prepared.records.length.toLocaleString()}
                {" interpretable AST records"}
                {" | "}
                {prepared.excluded.toLocaleString()}
                {" excluded records"}
              </p>
            </div>

            <Link
              to="/datasets"
              className="dataset-outline-button"
            >
              Change dataset
            </Link>
          </article>

          <article className="dataset-card">
            <div className="dataset-card-header">
              <div>
                <h2>
                  <CalendarDays size={20}/>
                  Forecast configuration
                </h2>

                <p>
                  Select one pathogen, antibiotic and specimen.
                </p>
              </div>
            </div>

            <div className="analytics-filter-grid">

              <label className="analytics-filter">
                <span>Pathogen</span>

                <select
                  value={pathogen}
                  onChange={event => {
                    setPathogen(event.target.value);
                    setAntibiotic("");
                    setSpecimen("");
                  }}
                >
                  <option value="">Select pathogen</option>

                  {pathogens.map(value => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </label>

              <label className="analytics-filter">
                <span>Antibiotic</span>

                <select
                  value={antibiotic}
                  disabled={!pathogen}
                  onChange={event => {
                    setAntibiotic(event.target.value);
                    setSpecimen("");
                  }}
                >
                  <option value="">Select antibiotic</option>

                  {antibiotics.map(value => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </label>

              <label className="analytics-filter">
                <span>Specimen</span>

                <select
                  value={specimen}
                  disabled={!antibiotic}
                  onChange={event =>
                    setSpecimen(event.target.value)
                  }
                >
                  <option value="">Select specimen</option>

                  {specimens.map(value => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </label>

              <label className="analytics-filter">
                <span>Forecast horizon</span>

                <select
                  value={horizon}
                  onChange={event =>
                    setHorizon(Number(event.target.value))
                  }
                >
                  <option value={1}>1 year</option>
                  <option value={2}>2 years</option>
                  <option value={3}>3 years</option>
                </select>
              </label>

            </div>
          </article>

          {!ready ? (

            <article className="dataset-card">
              <div className="analytics-empty">
                <TrendingUp size={44}/>

                <h2>Configure your analysis</h2>

                <p>
                  Select a pathogen, antibiotic and specimen
                  to display historical resistance trends.
                </p>
              </div>
            </article>

          ) : (

            <>

              {annual.excluded > 0 && (
                <div className="analytics-warning">
                  <AlertTriangle size={20}/>

                  <span>
                    {annual.excluded}
                    {" records excluded because their reporting "}
                    year is missing or invalid.
                  </span>
                </div>
              )}

              <div className="forecast-metrics">

                <ForecastMetric
                  label="Latest resistance"
                  value={formatRate(latest?.rate)}
                  detail={
                    latest
                      ? `${latest.year} | n = ${latest.total}`
                      : "No annual observations"
                  }
                  Icon={Activity}
                />

                <ForecastMetric
                  label="Latest annual change"
                  value={
                    latestChange?.consecutive
                      ? formatChange(latestChange.change)
                      : "N/A"
                  }
                  detail="Percentage-point change"
                  Icon={TrendingUp}
                />

                <ForecastMetric
                  label="Model trend"
                  value={
                    forecast.model?.direction ||
                    "Unavailable"
                  }
                  detail={
                    forecast.model
                      ? `${formatChange(forecast.model.slope)} per year`
                      : "Forecast eligibility required"
                  }
                  Icon={ChartNoAxesCombined}
                />

                <ForecastMetric
                  label="Unusual changes"
                  value={flagged.length}
                  detail={
                    anomalies.some(item => item.eligible)
                      ? "Threshold-based screening"
                      : "No eligible annual comparisons"
                  }
                  Icon={AlertTriangle}
                />

              </div>

              {!forecast.available && (
                <div className="analytics-warning">
                  <AlertTriangle size={20}/>

                  <span>
                    Forecast unavailable: {forecast.reason}
                    {" Historical observations remain visible."}
                  </span>
                </div>
              )}

              <article className="dataset-card">
                <div className="dataset-card-header">
                  <div>
                    <h2>
                      <ChartNoAxesCombined size={22}/>
                      Historical resistance and forecast
                    </h2>

                    <p>
                      {pathogen} | {antibiotic} | {specimen}
                    </p>
                  </div>
                </div>

                <TrendChart
                  points={annual.points}
                  predictions={forecast.predictions}
                />

                <div className="forecast-legend">
                  <span>
                    <i className="historical"/>
                    Historical resistance
                  </span>

                  {forecast.available && (
                    <span>
                      <i className="predicted"/>
                      Linear regression forecast
                    </span>
                  )}
                </div>

                <p className="analytics-note">
                  Missing years are not interpolated.
                  Forecasts are preliminary point estimates,
                  not validated predictions. No prediction
                  interval has been established.
                </p>
              </article>

              {forecast.available && (
                <article className="dataset-card">
                  <div className="dataset-card-header">
                    <div>
                      <h2>
                        <Activity size={21}/>
                        Forecast model diagnostics
                      </h2>

                      <p>
                        Historical fitting performance
                      </p>
                    </div>
                  </div>

                  <div className="forecast-diagnostics">

                    <div>
                      <span>Model</span>
                      <strong>Linear regression</strong>
                    </div>

                    <div>
                      <span>R squared</span>
                      <strong>
                        {forecast.model.rSquared ?? "N/A"}
                      </strong>
                    </div>

                    <div>
                      <span>Mean absolute error</span>
                      <strong>
                        {forecast.model.mae} pp
                      </strong>
                    </div>

                    <div>
                      <span>Root mean squared error</span>
                      <strong>
                        {forecast.model.rmse} pp
                      </strong>
                    </div>

                  </div>

                  <p className="analytics-note">
                    These are in-sample fitting metrics,
                    not independently validated forecast
                    accuracy measurements.
                  </p>

                  <div className="dataset-table-scroll">
                    <table className="dataset-table">
                      <thead>
                        <tr>
                          <th>Forecast year</th>
                          <th>Estimated resistance</th>
                          <th>Status</th>
                        </tr>
                      </thead>

                      <tbody>
                        {forecast.predictions.map(point => (
                          <tr key={point.year}>
                            <td>{point.year}</td>

                            <td>{formatRate(point.rate)}</td>

                            <td>
                              {point.outsideBounds
                                ? "Outside valid percentage range"
                                : "Exploratory estimate"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </article>
              )}

              <article className="dataset-card">
                <div className="dataset-card-header">
                  <div>
                    <h2>
                      <AlertTriangle size={21}/>
                      Anomaly detection
                    </h2>

                    <p>
                      Threshold-based annual change screening
                    </p>
                  </div>
                </div>

                <div className="forecast-section-padding">

                  <div className="dataset-info">
                    <Info size={18}/>

                    <span>
                      Changes of at least {ANOMALY_THRESHOLD}
                      {" percentage points are flagged only "}
                      for consecutive years with at least
                      {" "}{MIN_SAMPLE_SIZE}
                      {" interpretable records per year. "}
                      This is not a statistical significance
                      test or confirmed outbreak detection.
                    </span>
                  </div>

                  {anomalies.length === 0 ? (

                    <p className="analytics-note">
                      At least two annual observations
                      are needed for change screening.
                    </p>

                  ) : (

                    <div className="dataset-table-scroll">
                      <table className="dataset-table">
                        <thead>
                          <tr>
                            <th>Period</th>
                            <th>Change</th>
                            <th>Direction</th>
                            <th>Screening status</th>
                          </tr>
                        </thead>

                        <tbody>
                          {anomalies.map(item => (
                            <tr key={item.toYear}>

                              <td>
                                {item.fromYear}
                                {" - "}
                                {item.toYear}
                              </td>

                              <td>
                                {formatChange(item.change)}
                              </td>

                              <td>{item.direction}</td>

                              <td>
                                <span className={
                                  `forecast-status ${
                                    item.flagged
                                      ? "flagged"
                                      : item.eligible
                                        ? "eligible"
                                        : "insufficient"
                                  }`
                                }>
                                  {item.status}
                                </span>
                              </td>

                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                  )}

                </div>
              </article>

              <article className="dataset-card">
                <div className="dataset-card-header">
                  <div>
                    <h2>
                      <Table2 size={21}/>
                      Historical observations
                    </h2>

                    <p>
                      Annual AST counts and resistance estimates
                    </p>
                  </div>
                </div>

                <div className="dataset-table-scroll">
                  <table className="dataset-table">
                    <thead>
                      <tr>
                        <th>Year</th>
                        <th>Records</th>
                        <th>R</th>
                        <th>S</th>
                        <th>I</th>
                        <th>Resistance</th>
                        <th>95% Wilson interval</th>
                        <th>Sample status</th>
                      </tr>
                    </thead>

                    <tbody>
                      {annual.points.map(point => (
                        <tr key={point.year}>
                          <td>{point.year}</td>
                          <td>{point.total}</td>
                          <td>{point.resistant}</td>
                          <td>{point.susceptible}</td>
                          <td>{point.intermediate}</td>
                          <td>{formatRate(point.rate)}</td>

                          <td>
                            {formatRate(
                              point.confidenceInterval?.lower
                            )}
                            {" - "}
                            {formatRate(
                              point.confidenceInterval?.upper
                            )}
                          </td>

                          <td>
                            {point.smallSample
                              ? "Limited sample"
                              : "Meets count threshold"}
                          </td>
                        </tr>
                      ))}

                      {annual.points.length === 0 && (
                        <tr>
                          <td colSpan={8}>
                            No valid annual observations.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </article>

              <article className="dataset-integration-card">
                <div className="dataset-metric-icon">
                  <Activity size={24}/>
                </div>

                <div>
                  <h3>ML integration readiness</h3>

                  <p>
                    Preliminary forecasting is available.
                    Validated ML forecasting, Isolation Forest
                    and backend scientific checks remain pending.
                    Minimum forecast history:
                    {" "}{MIN_FORECAST_YEARS} years.
                  </p>
                </div>

                <span className="integration-pending">
                  Backend pending
                </span>
              </article>

            </>

          )}

        </>

      )}

    </section>
  );
}

function ForecastMetric({
  label,
  value,
  detail,
  Icon
}) {
  return (
    <article className="forecast-metric">
      <div className="forecast-metric-top">
        <span>{label}</span>

        <div className="dataset-metric-icon">
          <Icon size={21}/>
        </div>
      </div>

      <strong>{value}</strong>

      <small>{detail}</small>
    </article>
  );
}

function TrendChart({ points, predictions }) {
  const [active, setActive] = useState(null);

  if (!points.length) {
    return (
      <div className="analytics-empty">
        <TrendingUp size={40}/>
        <p>No valid historical observations to display.</p>
      </div>
    );
  }

  const width = 900;
  const height = 330;

  const left = 65;
  const right = 35;
  const top = 35;
  const bottom = 55;

  const chartWidth = width - left - right;
  const chartHeight = height - top - bottom;

  const firstYear = points[0].year;

  const lastYear = Math.max(
    points.at(-1).year,
    ...predictions.map(point => point.year)
  );

  const span = Math.max(1, lastYear - firstYear);

  const x = year =>
    left + (year - firstYear) / span * chartWidth;

  const y = rate =>
    top + (100 - rate) / 100 * chartHeight;

  const historicalSegments = [];

  for (let index = 1; index < points.length; index++) {
    const previous = points[index - 1];
    const current = points[index];

    if (current.year - previous.year === 1) {
      historicalSegments.push([previous, current]);
    }
  }

  const forecastSegments = [];
  let previous = points.at(-1);

  for (const point of predictions) {
    if (
      previous?.rate !== null &&
      previous?.rate !== undefined &&
      point.rate !== null &&
      point.year - previous.year === 1
    ) {
      forecastSegments.push([previous, point]);
    }

    previous = point;
  }

  const visiblePoints = [
    ...points.map(point => ({
      ...point,
      kind: "Historical"
    })),

    ...predictions
      .filter(point => point.rate !== null)
      .map(point => ({
        ...point,
        kind: "Forecast"
      }))
  ];

  const selected = visiblePoints.find(
    point =>
      active?.year === point.year &&
      active?.kind === point.kind
  );

  const labelStep = Math.max(
    1,
    Math.ceil(span / 10)
  );

  const yearLabels = Array.from(
    { length: span + 1 },
    (_, index) => firstYear + index
  ).filter(year =>
    (year - firstYear) % labelStep === 0 ||
    year === lastYear
  );

  return (
    <div className="forecast-chart">

      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Historical annual resistance and exploratory forecast"
      >

        {[0, 25, 50, 75, 100].map(rate => (
          <g key={rate}>
            <line
              x1={left}
              x2={width - right}
              y1={y(rate)}
              y2={y(rate)}
              className="forecast-grid-line"
            />

            <text
              x={left - 12}
              y={y(rate) + 4}
              textAnchor="end"
              className="forecast-axis-text"
            >
              {rate}%
            </text>
          </g>
        ))}

        {predictions.length > 0 && (
          <rect
            x={x(points.at(-1).year)}
            y={top}
            width={
              width - right -
              x(points.at(-1).year)
            }
            height={chartHeight}
            className="forecast-region"
          />
        )}

        {yearLabels.map(year => (
          <text
            key={year}
            x={x(year)}
            y={height - 20}
            textAnchor="middle"
            className="forecast-axis-text"
          >
            {year}
          </text>
        ))}

        {historicalSegments.map(([a, b]) => (
          <line
            key={`history-${a.year}`}
            x1={x(a.year)}
            y1={y(a.rate)}
            x2={x(b.year)}
            y2={y(b.rate)}
            className="forecast-history-line"
          />
        ))}

        {forecastSegments.map(([a, b]) => (
          <line
            key={`forecast-${b.year}`}
            x1={x(a.year)}
            y1={y(a.rate)}
            x2={x(b.year)}
            y2={y(b.rate)}
            className="forecast-prediction-line"
          />
        ))}

        {visiblePoints.map(point => (
          <g
            key={`${point.kind}-${point.year}`}
            tabIndex={0}
            role="button"
            aria-label={
              `${point.kind} ${point.year}: ` +
              formatRate(point.rate)
            }
            onMouseEnter={() => setActive(point)}
            onFocus={() => setActive(point)}
            onClick={() => setActive(point)}
            onKeyDown={event => {
              if (
                event.key === "Enter" ||
                event.key === " "
              ) {
                event.preventDefault();
                setActive(point);
              }
            }}
            className="forecast-chart-point"
          >

            <circle
              cx={x(point.year)}
              cy={y(point.rate)}
              r={5}
              className={
                point.kind === "Forecast"
                  ? "forecast-future-point"
                  : "forecast-history-point"
              }
            />

            <title>
              {point.kind} {point.year}: {formatRate(point.rate)}
            </title>

          </g>
        ))}

      </svg>

      <div className="forecast-chart-inspection">
        {selected ? (
          <>
            <strong>
              {selected.kind} | {selected.year}
            </strong>

            <span>
              Resistance: {formatRate(selected.rate)}
            </span>

            {selected.total !== undefined && (
              <span>Records: {selected.total}</span>
            )}
          </>
        ) : (
          <span>
            Select or hover over a chart point
            to inspect its value.
          </span>
        )}
      </div>

    </div>
  );
}
