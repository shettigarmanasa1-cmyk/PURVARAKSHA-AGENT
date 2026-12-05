import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  parseCSVText
} from "../src/services/datasetService.js";

import {
  buildReport,
  safeCSVCell,
  createCSV,
  safeFilename,
  exportSummaryCSV,
  exportAssessmentCSV,
  exportForecastCSV,
  exportReportJSON
} from "../src/services/reportService.js";

const sample = parseCSVText(
  readFileSync(
    "public/samples/synthetic-amr-test.csv",
    "utf8"
  )
);

const forecastSample = parseCSVText(
  readFileSync(
    "public/samples/synthetic-amr-forecast.csv",
    "utf8"
  )
);

const report = buildReport(sample);
const forecastReport = buildReport(forecastSample);

test("Missing dataset report rejected", () => {
  assert.equal(buildReport(null).available, false);
});

test("Unsupported dataset report rejected", () => {
  assert.equal(
    buildReport({
      headers: ["Name", "Value"],
      rows: [["Example", "1"]]
    }).available,
    false
  );
});

test("Report generated successfully", () => {
  assert.equal(report.available, true);
});

test("Report metadata identifies project", () => {
  assert.equal(
    report.metadata.project,
    "PURVARAKSHA AGENT"
  );
});

test("Report includes uploaded record count", () => {
  assert.equal(report.summary.uploadedRecords, 10);
});

test("Report includes interpretable record count", () => {
  assert.equal(report.summary.interpretableRecords, 9);
});

test("Report includes excluded records", () => {
  assert.equal(report.summary.excludedRecords, 1);
});

test("Report resistance matches analytics", () => {
  assert.equal(
    report.resistance.resistantPercent,
    55.56
  );
});

test("Report quality contains duplicate count", () => {
  assert.equal(report.quality.duplicateRecords, 1);
});

test("Report includes scientific limitations", () => {
  assert.ok(report.limitations.length >= 8);
});

test("Small dataset contains no warnings", () => {
  assert.equal(report.warnings.length, 0);
});

test("Forecast dataset includes critical indicator", () => {
  assert.equal(forecastReport.riskSummary.Critical, 1);
});

test("Forecast dataset includes warning", () => {
  assert.equal(forecastReport.warnings.length, 1);
});

test("Eligible forecast included in report", () => {
  assert.ok(forecastReport.forecasts.length > 0);
});

test("Small dataset forecast unavailable", () => {
  assert.equal(report.forecasts.length, 0);
});

test("CSV quotes escaped", () => {
  assert.equal(
    safeCSVCell('Example "quoted"'),
    '"Example ""quoted"""'
  );
});

test("CSV formula injection prevented", () => {
  assert.equal(
    safeCSVCell("=SUM(A1:A5)"),
    '"\'=SUM(A1:A5)"'
  );
});

test("CSV leading whitespace formula prevented", () => {
  assert.equal(
    safeCSVCell("  @SUM(A1)"),
    '"\'  @SUM(A1)"'
  );
});

test("Negative numeric values preserved", () => {
  assert.equal(safeCSVCell(-24), '"-24"');
});

test("Missing CSV values handled", () => {
  assert.equal(safeCSVCell(null), '""');
});

test("CSV contains headers and records", () => {
  assert.equal(
    createCSV(["Name", "Count"], [["Example", 10]]),
    '"Name","Count"\r\n"Example","10"'
  );
});

test("Filename sanitized", () => {
  assert.equal(
    safeFilename("AMR report 2024.csv"),
    "AMR-report-2024"
  );
});

test("Empty filename has fallback", () => {
  assert.equal(safeFilename(""), "dataset");
});

test("Summary CSV includes resistance", () => {
  assert.ok(
    exportSummaryCSV(report).includes("55.56")
  );
});

test("Summary CSV includes limitations", () => {
  assert.ok(
    exportSummaryCSV(report).includes(
      "not clinical recommendations"
    )
  );
});

test("Assessment CSV contains indicator", () => {
  assert.ok(
    exportAssessmentCSV(forecastReport)
      .includes("Critical")
  );
});

test("Warning CSV contains critical signal", () => {
  assert.ok(
    exportAssessmentCSV(forecastReport, true)
      .includes("Critical")
  );
});

test("Empty warning CSV contains only header", () => {
  assert.equal(
    exportAssessmentCSV(report, true)
      .split("\r\n").length,
    1
  );
});

test("Forecast CSV includes forecast year", () => {
  assert.ok(
    exportForecastCSV(forecastReport)
      .includes("2025")
  );
});

test("JSON export preserves report metadata", () => {
  const exported = JSON.parse(
    exportReportJSON(report)
  );

  assert.equal(
    exported.metadata.project,
    "PURVARAKSHA AGENT"
  );

  assert.equal(exported.summary.uploadedRecords, 10);
});

test("JSON export excludes raw dataset rows", () => {
  const exported = JSON.parse(
    exportReportJSON(report)
  );

  assert.equal(
    Object.hasOwn(exported, "rows"),
    false
  );
});

test("Unavailable report cannot be exported", () => {
  assert.throws(
    () => exportSummaryCSV({ available: false })
  );
});
