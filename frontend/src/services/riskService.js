import {
  prepareAnalytics,
  MIN_SAMPLE_SIZE
} from "./analyticsService.js";

import {
  createAnnualTrends,
  detectAnnualAnomalies,
  forecastResistance
} from "./forecastService.js";

export const RISK_CONFIG = Object.freeze({
  minimumRecords: MIN_SAMPLE_SIZE,
  moderateResistance: 30,
  highResistance: 60,
  criticalResistance: 80,
  anomalyThreshold: 15
});

export const RISK_LEVELS = [
  "Critical",
  "High",
  "Moderate",
  "Low",
  "Insufficient evidence"
];

export function classifyRisk(
  latest,
  anomaly = null,
  specimen = ""
) {
  if (
    !latest ||
    !Number.isFinite(latest.rate) ||
    latest.rate < 0 ||
    latest.rate > 100 ||
    !Number.isInteger(latest.total) ||
    latest.total < RISK_CONFIG.minimumRecords ||
    !specimen ||
    specimen === "Not specified"
  ) {
    return {
      level: "Insufficient evidence",
      reasons: [
        "Required sample size or specimen metadata is unavailable."
      ]
    };
  }

  const reasons = [
    `Observed resistance: ${latest.rate.toFixed(2)}%.`,
    `Interpretable AST records: ${latest.total}.`
  ];

  const risingAnomaly =
    anomaly?.eligible === true &&
    anomaly?.flagged === true &&
    anomaly?.change >= RISK_CONFIG.anomalyThreshold;

  if (risingAnomaly) {
    reasons.push(
      `Annual resistance increased by ${anomaly.change.toFixed(2)} percentage points.`
    );
  }

  if (
    latest.rate >= RISK_CONFIG.criticalResistance &&
    risingAnomaly
  ) {
    return {
      level: "Critical",
      reasons
    };
  }

  if (
    latest.rate >= RISK_CONFIG.highResistance ||
    risingAnomaly
  ) {
    return {
      level: "High",
      reasons
    };
  }

  if (latest.rate >= RISK_CONFIG.moderateResistance) {
    return {
      level: "Moderate",
      reasons
    };
  }

  return {
    level: "Low",
    reasons
  };
}

export function recommendedReview(level) {
  const recommendations = {
    Critical: [
      "Prioritize review by the surveillance team.",
      "Verify isolate counts, duplicates and testing standards.",
      "Investigate the observed increase using validated surveillance data."
    ],

    High: [
      "Review the resistance pattern.",
      "Verify data quality and source compatibility.",
      "Monitor subsequent reporting periods."
    ],

    Moderate: [
      "Continue routine surveillance.",
      "Compare with subsequent validated observations."
    ],

    Low: [
      "Continue routine monitoring.",
      "Do not interpret a low indicator as absence of resistance risk."
    ],

    "Insufficient evidence": [
      "Obtain additional interpretable AST records.",
      "Verify reporting year and specimen metadata."
    ]
  };

  return recommendations[level] || [];
}

export function buildRiskAssessment(dataset) {
  const prepared = prepareAnalytics(dataset);

  if (!prepared.supported) {
    return {
      supported: false,
      reason: prepared.reason,
      assessments: [],
      warnings: [],
      excluded: 0,
      excludedYears: 0
    };
  }

  const groups = new Map();

  for (const record of prepared.records) {
    const key = JSON.stringify([
      record.pathogen,
      record.antibiotic,
      record.specimen
    ]);

    if (!groups.has(key)) {
      groups.set(key, []);
    }

    groups.get(key).push(record);
  }

  const assessments = [];
  let excludedYears = 0;

  for (const [key, records] of groups.entries()) {
    const [pathogen, antibiotic, specimen] =
      JSON.parse(key);

    const annual = createAnnualTrends(records);

    excludedYears += annual.excluded;

    const latest = annual.points.at(-1) || null;

    const anomalies = detectAnnualAnomalies(
      annual.points,
      RISK_CONFIG.anomalyThreshold
    );

    const latestAnomaly = anomalies.at(-1) || null;

    const risk = classifyRisk(
      latest,
      latestAnomaly,
      specimen
    );

    const forecast =
      specimen !== "Not specified"
        ? forecastResistance(annual.points, 1)
        : {
            available: false,
            predictions: [],
            model: null
          };

    assessments.push({
      id: key,
      pathogen,
      antibiotic,
      specimen,

      year: latest?.year ?? null,
      rate: latest?.rate ?? null,
      total: latest?.total ?? 0,

      resistant: latest?.resistant ?? 0,
      susceptible: latest?.susceptible ?? 0,
      intermediate: latest?.intermediate ?? 0,

      confidenceInterval:
        latest?.confidenceInterval ?? null,

      historicalYears: annual.points.length,

      annualChange:
        latestAnomaly?.consecutive
          ? latestAnomaly.change
          : null,

      anomaly:
        latestAnomaly?.flagged === true,

      forecast:
        forecast.predictions?.[0] ?? null,

      trend:
        forecast.model?.direction ?? "Unavailable",

      level: risk.level,
      reasons: risk.reasons,

      recommendations:
        recommendedReview(risk.level)
    });
  }

  assessments.sort((a, b) =>
    RISK_LEVELS.indexOf(a.level) -
    RISK_LEVELS.indexOf(b.level) ||
    (b.rate ?? -1) - (a.rate ?? -1) ||
    a.pathogen.localeCompare(b.pathogen)
  );

  const warnings = assessments.filter(
    item =>
      item.level === "Critical" ||
      item.level === "High"
  );

  return {
    supported: true,
    reason: null,
    assessments,
    warnings,
    excluded: prepared.excluded,
    excludedYears
  };
}

export function summarizeRisk(assessments) {
  const summary = Object.fromEntries(
    RISK_LEVELS.map(level => [level, 0])
  );

  for (const item of assessments) {
    if (
      Object.prototype.hasOwnProperty.call(
        summary,
        item.level
      )
    ) {
      summary[item.level]++;
    }
  }

  return summary;
}

export function filterAssessments(
  assessments,
  level = "",
  query = ""
) {
  const search = String(query)
    .trim()
    .toLowerCase();

  return assessments.filter(item => {
    const matchesLevel =
      !level || item.level === level;

    const matchesSearch =
      !search ||
      [
        item.pathogen,
        item.antibiotic,
        item.specimen
      ].join(" ").toLowerCase().includes(search);

    return matchesLevel && matchesSearch;
  });
}
