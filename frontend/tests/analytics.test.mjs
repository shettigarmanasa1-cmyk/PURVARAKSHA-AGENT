import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  parseCSVText
} from "../src/services/datasetService.js";

import {
  normalizeAST,
  detectColumns,
  prepareAnalytics,
  filterRecords,
  calculateResistance,
  groupResistance,
  createAntibiogram,
  getResistanceColor,
  wilsonInterval
} from "../src/services/analyticsService.js";

const dataset = parseCSVText(
  readFileSync(
    "public/samples/synthetic-amr-test.csv",
    "utf8"
  )
);

test("AST normalization", () => {
  assert.equal(normalizeAST(" resistant "), "R");
  assert.equal(normalizeAST("susceptible"), "S");
  assert.equal(normalizeAST("intermediate"), "I");
  assert.equal(normalizeAST("unknown"), null);
});

test("Required column detection", () => {
  const columns = detectColumns(dataset.headers);

  assert.equal(columns.pathogen, 0);
  assert.equal(columns.antibiotic, 1);
  assert.equal(columns.year, 2);
  assert.equal(columns.specimen, 3);
  assert.equal(columns.ast, 4);
});

test("Alternative column names", () => {
  const columns = detectColumns([
    "PathogenName",
    "AbTargets",
    "AST Result"
  ]);

  assert.equal(columns.pathogen, 0);
  assert.equal(columns.antibiotic, 1);
  assert.equal(columns.ast, 2);
});

test("Actual Step 6 dataset preparation", () => {
  const result = prepareAnalytics(dataset);

  assert.equal(result.supported, true);
  assert.equal(result.records.length, 9);
  assert.equal(result.excluded, 1);
});

test("Missing dataset rejected", () => {
  assert.equal(
    prepareAnalytics(null).supported,
    false
  );
});

test("Missing required columns rejected", () => {
  assert.equal(
    prepareAnalytics({
      headers: ["Year"],
      rows: [["2024"]]
    }).supported,
    false
  );
});

test("Aggregate dataset rejected", () => {
  assert.equal(
    prepareAnalytics({
      headers: [
        "PathogenName",
        "AbTargets",
        "PercentResistant"
      ],
      rows: [["E. coli", "Amikacin", "50"]]
    }).supported,
    false
  );
});

test("Resistance percentages", () => {
  const { records } = prepareAnalytics(dataset);
  const result = calculateResistance(records);

  assert.equal(result.total, 9);
  assert.equal(result.resistant, 5);
  assert.equal(result.susceptible, 3);
  assert.equal(result.intermediate, 1);

  assert.equal(result.resistantPercent, 55.56);
  assert.equal(result.susceptiblePercent, 33.33);
  assert.equal(result.intermediatePercent, 11.11);
});

test("Empty results use null percentages", () => {
  const result = calculateResistance([]);

  assert.equal(result.total, 0);
  assert.equal(result.resistantPercent, null);
  assert.equal(result.confidenceInterval, null);
});

test("Pathogen filtering", () => {
  const { records } = prepareAnalytics(dataset);

  assert.equal(
    filterRecords(records, {
      pathogen: "Escherichia coli"
    }).length,
    4
  );
});

test("Combined filtering", () => {
  const { records } = prepareAnalytics(dataset);

  assert.equal(
    filterRecords(records, {
      pathogen: "Escherichia coli",
      year: "2024"
    }).length,
    3
  );
});

test("No matching filter results", () => {
  const { records } = prepareAnalytics(dataset);

  assert.equal(
    filterRecords(records, {
      year: "1900"
    }).length,
    0
  );
});

test("Antibiotic comparison", () => {
  const { records } = prepareAnalytics(dataset);

  const groups = groupResistance(
    records,
    "antibiotic"
  );

  const group = groups.find(
    item => item.name === "Ciprofloxacin"
  );

  assert.equal(group.total, 3);
  assert.equal(group.resistantPercent, 66.67);
});

test("Antibiogram dimensions", () => {
  const { records } = prepareAnalytics(dataset);

  const result = createAntibiogram(records);

  assert.equal(result.pathogens.length, 3);
  assert.equal(result.antibiotics.length, 3);
  assert.equal(result.limited, false);
});

test("Antibiogram populated cell", () => {
  const { records } = prepareAnalytics(dataset);

  const result = createAntibiogram(records);

  const row = result.matrix.find(
    item => item.pathogen === "Escherichia coli"
  );

  const cell = row.cells.find(
    item => item.antibiotic === "Ciprofloxacin"
  );

  assert.equal(cell.total, 3);
  assert.equal(cell.resistantPercent, 66.67);
});

test("Antibiogram no-data cell", () => {
  const { records } = prepareAnalytics(dataset);

  const result = createAntibiogram(records);

  const row = result.matrix.find(
    item => item.pathogen === "Escherichia coli"
  );

  const cell = row.cells.find(
    item => item.antibiotic === "Meropenem"
  );

  assert.equal(cell.total, 0);
  assert.equal(cell.resistantPercent, null);
});

test("Heatmap size protection", () => {
  const records = Array.from(
    { length: 51 },
    (_, index) => ({
      pathogen: `Pathogen ${index}`,
      antibiotic: `Antibiotic ${index}`,
      ast: "R"
    })
  );

  assert.equal(
    createAntibiogram(records).limited,
    true
  );
});

test("Small sample warning", () => {
  const { records } = prepareAnalytics(dataset);

  assert.equal(
    calculateResistance(records).smallSample,
    true
  );
});

test("Sample threshold boundary", () => {
  const records = Array.from(
    { length: 30 },
    () => ({ast: "R"})
  );

  assert.equal(
    calculateResistance(records).smallSample,
    false
  );
});

test("Resistance colour boundaries", () => {
  assert.equal(getResistanceColor(null), "no-data");
  assert.equal(getResistanceColor(0), "low");
  assert.equal(getResistanceColor(29.9), "low");
  assert.equal(getResistanceColor(30), "moderate");
  assert.equal(getResistanceColor(59.9), "moderate");
  assert.equal(getResistanceColor(60), "high");
});

test("Wilson confidence interval", () => {
  const result = wilsonInterval(5, 10);

  assert.equal(result.lower, 23.66);
  assert.equal(result.upper, 76.34);
});

test("Wilson interval invalid input", () => {
  assert.equal(wilsonInterval(0, 0), null);
  assert.equal(wilsonInterval(11, 10), null);
  assert.equal(wilsonInterval(-1, 10), null);
});

test("Wilson interval boundary values", () => {
  assert.equal(wilsonInterval(0, 10).lower, 0);
  assert.equal(wilsonInterval(10, 10).upper, 100);
});
