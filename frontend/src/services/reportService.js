import {
  prepareAnalytics,
  calculateResistance
} from "./analyticsService.js";

import {
  buildRiskAssessment,
  summarizeRisk
} from "./riskService.js";

import {
  assessDataset
} from "./datasetService.js";

export const REPORT_VERSION = "1.0.0";

export const REPORT_LIMITATIONS = [
  "This report describes uploaded records only.",
  "Results are preliminary surveillance indicators, not clinical recommendations.",
  "Dataset provenance and independent isolate deduplication are not verified.",
  "Breakpoint compatibility and source comparability are not verified.",
  "Forecasts are exploratory and lack independent model validation.",
  "Risk thresholds are prototype screening rules.",
  "Backend scientific validation remains pending.",
  "Synthetic datasets must not be interpreted as real surveillance evidence."
];

export function safeCSVCell(value) {
  if (value === null || value === undefined) {
    return '""';
  }

  let text = String(value);

  if (
    typeof value !== "number" &&
    /^[\s\u0000-\u001f]*[=+\-@]/.test(text)
  ) {
    text = "'" + text;
  }

  if (
    typeof value !== "number" &&
    /^[\t\r\n]/.test(text)
  ) {
    text = "'" + text;
  }

  return '"' + text.replace(/"/g, '""') + '"';
}

export function createCSV(headers, rows) {
  return [
    headers.map(safeCSVCell).join(","),
    ...rows.map(row =>
      row.map(safeCSVCell).join(",")
    )
  ].join("\r\n");
}

export function safeFilename(name) {
  const cleaned = String(name || "dataset")
    .replace(/\.[^.]+$/, "")
    .replace(/[^a-zA-Z0-9_-]/g, "-")
    .replace(/-+/g, "-")
    .replace(/^[-_]+|[-_]+$/g, "")
    .slice(0, 70);

  return cleaned || "dataset";
}

export function buildReport(dataset, quality = null) {
  if (!dataset) {
    return {
      available: false,
      reason: "Upload a dataset before generating reports."
    };
  }

  const prepared = prepareAnalytics(dataset);

  if (!prepared.supported) {
    return {
      available: false,
      reason: prepared.reason
    };
  }

  const resistance = calculateResistance(
    prepared.records
  );

  const risk = buildRiskAssessment(dataset);

  const sourceQuality =
    quality || assessDataset(dataset);

  const pathogens = new Set(
    prepared.records.map(record => record.pathogen)
  );

  const antibiotics = new Set(
    prepared.records.map(record => record.antibiotic)
  );

  const specimens = new Set(
    prepared.records.map(record => record.specimen)
  );

  const years = [
    ...new Set(
      prepared.records
        .map(record => String(record.year))
        .filter(year => /^\d{4}$/.test(year))
        .map(Number)
        .filter(year =>
          year >= 1900 &&
          year <= new Date().getFullYear()
        )
    )
  ].sort((a, b) => a - b);

  const forecasts = risk.assessments.filter(
    item =>
      item.forecast &&
      Number.isFinite(item.forecast.rate)
  );

  return {
    available: true,

    metadata: {
      project: "PURVARAKSHA AGENT",
      title: "AMR Surveillance Analysis Report",
      version: REPORT_VERSION,
      generatedAt: new Date().toISOString(),
      mode: "Local preliminary analysis",
      dataset: dataset.name || "Uploaded dataset"
    },

    summary: {
      uploadedRecords: dataset.rows.length,
      interpretableRecords: prepared.records.length,
      excludedRecords: prepared.excluded,
      invalidYearRecords: risk.excludedYears,
      pathogens: pathogens.size,
      antibiotics: antibiotics.size,
      specimenLabels: specimens.size,
      reportingYears: years
    },

    quality: {
      totalRecords: sourceQuality.totalRecords,
      totalColumns: sourceQuality.totalColumns,
      missingCells: sourceQuality.missingCells,
      incompleteRecords: sourceQuality.incompleteRecords,
      duplicateRecords: sourceQuality.duplicateRecords,
      completeness: sourceQuality.completeness,
      uniqueness: sourceQuality.uniqueness
    },

    resistance,

    riskSummary: summarizeRisk(risk.assessments),

    assessments: risk.assessments,

    warnings: risk.warnings,

    forecasts,

    limitations: [...REPORT_LIMITATIONS]
  };
}

export function exportSummaryCSV(report) {
  if (!report?.available) {
    throw new Error("Report unavailable.");
  }

  const rows = [
    ["Metadata", "Project", report.metadata.project],
    ["Metadata", "Dataset", report.metadata.dataset],
    ["Metadata", "Generated at", report.metadata.generatedAt],
    ["Metadata", "Analysis mode", report.metadata.mode],

    ...Object.entries(report.summary).map(
      ([key, value]) => [
        "Dataset summary",
        key,
        Array.isArray(value) ? value.join("; ") : value
      ]
    ),

    ...Object.entries(report.quality).map(
      ([key, value]) => [
        "Data quality",
        key,
        value
      ]
    ),

    ["Resistance", "Interpretable records", report.resistance.total],
    ["Resistance", "Resistant records", report.resistance.resistant],
    ["Resistance", "Susceptible records", report.resistance.susceptible],
    ["Resistance", "Intermediate records", report.resistance.intermediate],
    ["Resistance", "Resistance percentage", report.resistance.resistantPercent],
    ["Resistance", "Susceptibility percentage", report.resistance.susceptiblePercent],
    ["Resistance", "Intermediate percentage", report.resistance.intermediatePercent],
    ["Resistance", "Limited sample", report.resistance.smallSample],
    ["Resistance", "Wilson lower bound", report.resistance.confidenceInterval?.lower],
    ["Resistance", "Wilson upper bound", report.resistance.confidenceInterval?.upper],

    ...Object.entries(report.riskSummary).map(
      ([key, value]) => [
        "Risk indicators",
        key,
        value
      ]
    ),

    ...report.limitations.map(
      (value, index) => [
        "Limitations",
        index + 1,
        value
      ]
    )
  ];

  return createCSV(
    ["Section", "Metric", "Value"],
    rows
  );
}

export function exportAssessmentCSV(
  report,
  warningsOnly = false
) {
  if (!report?.available) {
    throw new Error("Report unavailable.");
  }

  const records = warningsOnly
    ? report.warnings
    : report.assessments;

  return createCSV(
    [
      "Pathogen",
      "Antibiotic",
      "Specimen",
      "Reporting year",
      "Interpretable records",
      "Resistant",
      "Susceptible",
      "Intermediate",
      "Resistance percentage",
      "Annual change percentage points",
      "Indicator",
      "Anomaly",
      "Explanation",
      "Analysis mode",
      "Limitations"
    ],
    records.map(item => [
      item.pathogen,
      item.antibiotic,
      item.specimen,
      item.year,
      item.total,
      item.resistant,
      item.susceptible,
      item.intermediate,
      item.rate,
      item.annualChange,
      item.level,
      item.anomaly,
      item.reasons.join("; "),
      report.metadata.mode,
      report.limitations.join("; ")
    ])
  );
}

export function exportForecastCSV(report) {
  if (!report?.available) {
    throw new Error("Report unavailable.");
  }

  return createCSV(
    [
      "Pathogen",
      "Antibiotic",
      "Specimen",
      "Latest observed year",
      "Latest observed resistance",
      "Historical years",
      "Forecast year",
      "Estimated resistance percentage",
      "Model status",
      "Limitations"
    ],
    report.forecasts.map(item => [
      item.pathogen,
      item.antibiotic,
      item.specimen,
      item.year,
      item.rate,
      item.historicalYears,
      item.forecast.year,
      item.forecast.rate,
      "Exploratory linear regression",
      report.limitations.join("; ")
    ])
  );
}

export function exportReportJSON(report) {
  if (!report?.available) {
    throw new Error("Report unavailable.");
  }

  return JSON.stringify(report, null, 2);
}

export function downloadReport(
  content,
  filename,
  mimeType = "text/csv;charset=utf-8"
) {
  const blob = new Blob(
    mimeType.startsWith("text/csv")
      ? ["\uFEFF", content]
      : [content],
    { type: mimeType }
  );

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;
  link.download = filename;

  document.body.appendChild(link);

  link.click();
  link.remove();

  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
