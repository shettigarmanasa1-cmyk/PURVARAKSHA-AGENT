import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  parseCSVText
} from "../src/services/datasetService.js";

import {
  classifyRisk,
  recommendedReview,
  buildRiskAssessment,
  summarizeRisk,
  filterAssessments
} from "../src/services/riskService.js";

const specimen = "Blood";

const risingAnomaly = {
  eligible: true,
  flagged: true,
  change: 24
};

const forecastDataset = parseCSVText(
  readFileSync(
    "public/samples/synthetic-amr-forecast.csv",
    "utf8"
  )
);

const smallDataset = parseCSVText(
  readFileSync(
    "public/samples/synthetic-amr-test.csv",
    "utf8"
  )
);

test("Low indicator", () => {
  assert.equal(
    classifyRisk(
      { rate: 20, total: 50 },
      null,
      specimen
    ).level,
    "Low"
  );
});

test("Moderate indicator boundary", () => {
  assert.equal(
    classifyRisk(
      { rate: 30, total: 50 },
      null,
      specimen
    ).level,
    "Moderate"
  );
});

test("High indicator boundary", () => {
  assert.equal(
    classifyRisk(
      { rate: 60, total: 50 },
      null,
      specimen
    ).level,
    "High"
  );
});

test("Critical indicator requires rising anomaly", () => {
  assert.equal(
    classifyRisk(
      { rate: 80, total: 50 },
      risingAnomaly,
      specimen
    ).level,
    "Critical"
  );
});

test("High resistance without anomaly remains high", () => {
  assert.equal(
    classifyRisk(
      { rate: 90, total: 50 },
      null,
      specimen
    ).level,
    "High"
  );
});

test("Rising anomaly escalates review priority", () => {
  assert.equal(
    classifyRisk(
      { rate: 40, total: 50 },
      risingAnomaly,
      specimen
    ).level,
    "High"
  );
});

test("Decreasing anomaly does not escalate", () => {
  assert.equal(
    classifyRisk(
      { rate: 40, total: 50 },
      {
        eligible: true,
        flagged: true,
        change: -20
      },
      specimen
    ).level,
    "Moderate"
  );
});

test("Small sample overrides indicator rules", () => {
  assert.equal(
    classifyRisk(
      { rate: 100, total: 5 },
      risingAnomaly,
      specimen
    ).level,
    "Insufficient evidence"
  );
});

test("Minimum sample boundary", () => {
  assert.equal(
    classifyRisk(
      { rate: 20, total: 30 },
      null,
      specimen
    ).level,
    "Low"
  );
});

test("Missing specimen metadata rejected", () => {
  assert.equal(
    classifyRisk(
      { rate: 90, total: 50 },
      null,
      "Not specified"
    ).level,
    "Insufficient evidence"
  );
});

test("Missing observation rejected", () => {
  assert.equal(
    classifyRisk(null, null, specimen).level,
    "Insufficient evidence"
  );
});

test("Invalid resistance percentage rejected", () => {
  assert.equal(
    classifyRisk(
      { rate: 110, total: 50 },
      null,
      specimen
    ).level,
    "Insufficient evidence"
  );
});

test("Invalid sample count rejected", () => {
  assert.equal(
    classifyRisk(
      { rate: 80, total: NaN },
      risingAnomaly,
      specimen
    ).level,
    "Insufficient evidence"
  );
});

test("Missing dataset handled", () => {
  assert.equal(
    buildRiskAssessment(null).supported,
    false
  );
});

test("Aggregate dataset remains unsupported", () => {
  assert.equal(
    buildRiskAssessment({
      headers: [
        "Pathogen",
        "Antibiotic",
        "PercentResistant"
      ],
      rows: [["E. coli", "Amikacin", "60"]]
    }).supported,
    false
  );
});

test("Synthetic forecast dataset generates assessment", () => {
  const result = buildRiskAssessment(forecastDataset);

  assert.equal(result.supported, true);
  assert.equal(result.assessments.length, 1);
  assert.equal(result.assessments[0].year, 2024);
  assert.equal(result.assessments[0].total, 50);
});

test("Synthetic dataset generates critical review signal", () => {
  const result = buildRiskAssessment(forecastDataset);

  assert.equal(result.warnings.length, 1);
  assert.equal(result.warnings[0].level, "Critical");
  assert.equal(result.warnings[0].rate, 80);
  assert.equal(result.warnings[0].annualChange, 24);
});

test("Small dataset produces no high priority warnings", () => {
  const result = buildRiskAssessment(smallDataset);

  assert.equal(result.warnings.length, 0);

  assert.ok(
    result.assessments.every(
      item => item.level === "Insufficient evidence"
    )
  );
});

test("Specimen groups remain separate", () => {
  const result = buildRiskAssessment({
    headers: [
      "Pathogen",
      "Antibiotic",
      "Year",
      "Specimen",
      "AST"
    ],
    rows: [
      ["E. coli", "Amikacin", "2024", "Blood", "R"],
      ["E. coli", "Amikacin", "2024", "Urine", "S"]
    ]
  });

  assert.equal(result.assessments.length, 2);
});

test("Invalid years are counted", () => {
  const result = buildRiskAssessment({
    headers: [
      "Pathogen",
      "Antibiotic",
      "Year",
      "Specimen",
      "AST"
    ],
    rows: [
      ["E. coli", "Amikacin", "unknown", "Blood", "R"]
    ]
  });

  assert.equal(result.excludedYears, 1);
  assert.equal(
    result.assessments[0].level,
    "Insufficient evidence"
  );
});

test("Risk summary counts", () => {
  const result = buildRiskAssessment(forecastDataset);
  const summary = summarizeRisk(result.assessments);

  assert.equal(summary.Critical, 1);
  assert.equal(summary.High, 0);
  assert.equal(summary.Low, 0);
});

test("Risk level filtering", () => {
  const result = buildRiskAssessment(forecastDataset);

  assert.equal(
    filterAssessments(
      result.assessments,
      "Critical"
    ).length,
    1
  );

  assert.equal(
    filterAssessments(
      result.assessments,
      "Low"
    ).length,
    0
  );
});

test("Case insensitive search", () => {
  const result = buildRiskAssessment(forecastDataset);

  assert.equal(
    filterAssessments(
      result.assessments,
      "",
      "CIPROFLOXACIN"
    ).length,
    1
  );
});

test("Combined indicator and search filters", () => {
  const result = buildRiskAssessment(forecastDataset);

  assert.equal(
    filterAssessments(
      result.assessments,
      "Critical",
      "unrelated"
    ).length,
    0
  );
});

test("Explainable surveillance review available", () => {
  const result = buildRiskAssessment(forecastDataset);
  const item = result.assessments[0];

  assert.ok(item.reasons.length >= 3);
  assert.ok(item.recommendations.length > 0);
  assert.ok(recommendedReview("Low").length > 0);
});

test("Empty dataset assessment", () => {
  const result = buildRiskAssessment({
    headers: [
      "Pathogen",
      "Antibiotic",
      "Year",
      "Specimen",
      "AST"
    ],
    rows: []
  });

  assert.equal(result.assessments.length, 0);
  assert.equal(result.warnings.length, 0);
});
