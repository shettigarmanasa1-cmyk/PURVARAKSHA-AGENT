import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  parseCSVText
} from "../src/services/datasetService.js";

import {
  prepareAnalytics
} from "../src/services/analyticsService.js";

import {
  validYear,
  createAnnualTrends,
  calculateAnnualChanges,
  linearRegression,
  trendDirection,
  forecastResistance,
  detectAnnualAnomalies,
  formatRate,
  formatChange
} from "../src/services/forecastService.js";

const dataset = parseCSVText(
  readFileSync(
    "public/samples/synthetic-amr-forecast.csv",
    "utf8"
  )
);

const prepared = prepareAnalytics(dataset);

const annual = createAnnualTrends(
  prepared.records
);

const points = annual.points;

const regularPoints = [
  { year: 2019, rate: 20, total: 50 },
  { year: 2020, rate: 25, total: 50 },
  { year: 2021, rate: 30, total: 50 },
  { year: 2022, rate: 35, total: 50 },
  { year: 2023, rate: 40, total: 50 }
];

test("Valid reporting year", () => {
  assert.equal(validYear("2024"), 2024);
});

test("Invalid reporting years rejected", () => {
  for (const value of [
    "",
    "unknown",
    "2024.5",
    "1800",
    "9999"
  ]) {
    assert.equal(validYear(value), null);
  }
});

test("Synthetic dataset dimensions", () => {
  assert.equal(dataset.rows.length, 300);
  assert.equal(dataset.headers.length, 7);
});

test("Synthetic dataset compatibility", () => {
  assert.equal(prepared.supported, true);
  assert.equal(prepared.records.length, 300);
  assert.equal(prepared.excluded, 0);
});

test("Annual grouping", () => {
  assert.equal(points.length, 6);
  assert.equal(points[0].year, 2019);
  assert.equal(points.at(-1).year, 2024);
});

test("Annual resistance rates", () => {
  const expected = [40, 44, 48, 52, 56, 80];
  const actual = points.map(point => point.rate);

  assert.equal(actual.length, expected.length);

  actual.forEach((rate, index) => {
    assert.ok(
      Number.isFinite(rate) &&
      Math.abs(rate - expected[index]) < 1e-9,
      `Expected ${expected[index]}, received ${rate}`
    );
  });
});

test("Annual denominators", () => {
  assert.ok(
    points.every(point => point.total === 50)
  );
});

test("Annual AST counts", () => {
  assert.equal(points[0].resistant, 20);
  assert.equal(points[0].intermediate, 5);
  assert.equal(points[0].susceptible, 25);
});

test("Invalid years excluded from trends", () => {
  const result = createAnnualTrends([
    { year: "2024", ast: "R" },
    { year: "unknown", ast: "S" }
  ]);

  assert.equal(result.excluded, 1);
  assert.equal(result.points.length, 1);
});

test("Empty historical observations", () => {
  assert.deepEqual(
    createAnnualTrends([]).points,
    []
  );
});

test("Annual change calculation", () => {
  const result = calculateAnnualChanges(points);

  assert.equal(result.length, 5);
  assert.equal(result[0].change, 4);
  assert.equal(result.at(-1).change, 24);
});

test("Missing year gap recognized", () => {
  const result = calculateAnnualChanges([
    { year: 2020, rate: 20, total: 50 },
    { year: 2022, rate: 40, total: 50 }
  ]);

  assert.equal(result[0].consecutive, false);
  assert.equal(result[0].annualizedChange, 10);
});

test("Linear regression slope", () => {
  const result = linearRegression(regularPoints);

  assert.equal(result.slope, 5);
  assert.equal(result.predict(2024), 45);
});

test("Perfect regression fitting metrics", () => {
  const result = linearRegression(regularPoints);

  assert.equal(result.rSquared, 1);
  assert.equal(result.mae, 0);
  assert.equal(result.rmse, 0);
});

test("Insufficient regression observations", () => {
  assert.equal(
    linearRegression([regularPoints[0]]),
    null
  );
});

test("Constant resistance trend", () => {
  const result = linearRegression(
    regularPoints.map(point => ({
      ...point,
      rate: 50
    }))
  );

  assert.equal(result.slope, 0);
  assert.equal(result.rSquared, null);
});

test("Trend direction classification", () => {
  assert.equal(trendDirection(5), "Increasing");
  assert.equal(trendDirection(-5), "Decreasing");
  assert.equal(trendDirection(0.5), "Stable");
});

test("Three-year forecast", () => {
  const result = forecastResistance(
    regularPoints,
    3
  );

  assert.equal(result.available, true);

  assert.deepEqual(
    result.predictions.map(point => point.rate),
    [45, 50, 55]
  );
});

test("One-year forecast", () => {
  const result = forecastResistance(
    regularPoints,
    1
  );

  assert.equal(result.predictions.length, 1);
  assert.equal(result.predictions[0].year, 2024);
});

test("Invalid forecast horizon rejected", () => {
  assert.equal(
    forecastResistance(regularPoints, 4).available,
    false
  );

  assert.equal(
    forecastResistance(regularPoints, 0).available,
    false
  );
});

test("Insufficient forecast history", () => {
  assert.equal(
    forecastResistance(
      regularPoints.slice(0, 4)
    ).available,
    false
  );
});

test("Small annual sample prevents forecast", () => {
  const result = forecastResistance(
    regularPoints.map(point => ({
      ...point,
      total: 10
    }))
  );

  assert.equal(result.available, false);
});

test("Missing annual periods prevent forecast", () => {
  const result = forecastResistance([
    ...regularPoints.slice(0, 4),
    { year: 2025, rate: 50, total: 50 }
  ]);

  assert.equal(result.available, false);
});

test("Out-of-range prediction withheld", () => {
  const result = forecastResistance([
    { year: 2019, rate: 50, total: 50 },
    { year: 2020, rate: 60, total: 50 },
    { year: 2021, rate: 70, total: 50 },
    { year: 2022, rate: 80, total: 50 },
    { year: 2023, rate: 90, total: 50 }
  ], 2);

  assert.equal(result.predictions[0].rate, 100);
  assert.equal(result.predictions[1].rate, null);
  assert.equal(result.predictions[1].outsideBounds, true);
});

test("Synthetic anomaly identified", () => {
  const result = detectAnnualAnomalies(points);

  const flagged = result.filter(
    item => item.flagged
  );

  assert.equal(flagged.length, 1);
  assert.equal(flagged[0].toYear, 2024);
  assert.equal(flagged[0].change, 24);
});

test("Small samples not flagged as anomalies", () => {
  const result = detectAnnualAnomalies([
    { year: 2023, rate: 10, total: 5 },
    { year: 2024, rate: 90, total: 5 }
  ]);

  assert.equal(result[0].eligible, false);
  assert.equal(result[0].flagged, false);
});

test("Nonconsecutive years not flagged", () => {
  const result = detectAnnualAnomalies([
    { year: 2020, rate: 10, total: 50 },
    { year: 2022, rate: 90, total: 50 }
  ]);

  assert.equal(result[0].flagged, false);
});

test("Anomaly threshold boundary", () => {
  const result = detectAnnualAnomalies([
    { year: 2023, rate: 20, total: 50 },
    { year: 2024, rate: 35, total: 50 }
  ]);

  assert.equal(result[0].flagged, true);
});

test("Invalid anomaly threshold rejected", () => {
  assert.throws(
    () => detectAnnualAnomalies(points, -1)
  );
});

test("Display formatting", () => {
  assert.equal(formatRate(45), "45.00%");
  assert.equal(formatRate(null), "N/A");
  assert.equal(formatChange(5), "+5.00 pp");
  assert.equal(formatChange(-5), "-5.00 pp");
});

