import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  normalizeCell,
  validateFile,
  prepareRows,
  parseCSVText,
  assessDataset,
  formatFileSize,
  MAX_FILE_SIZE
} from "../src/services/datasetService.js";

test("CSV format accepted", () => {
  assert.equal(
    validateFile({name: "sample.csv", size: 100}),
    "csv"
  );
});

test("XLSX format accepted", () => {
  assert.equal(
    validateFile({name: "sample.xlsx", size: 100}),
    "xlsx"
  );
});

test("Unsupported file rejected", () => {
  assert.throws(
    () => validateFile({name: "sample.pdf", size: 100}),
    /Unsupported/
  );
});

test("Empty file rejected", () => {
  assert.throws(
    () => validateFile({name: "sample.csv", size: 0}),
    /empty/
  );
});

test("Oversized file rejected", () => {
  assert.throws(
    () => validateFile({
      name: "sample.csv",
      size: MAX_FILE_SIZE + 1
    }),
    /20 MB/
  );
});

test("Cell normalization", () => {
  assert.equal(normalizeCell(" R "), "R");
  assert.equal(normalizeCell(null), "");
  assert.equal(normalizeCell(0), "0");
});

test("Empty dataset rejected", () => {
  assert.throws(
    () => prepareRows([]),
    /at least one/
  );
});

test("Duplicate headers rejected", () => {
  assert.throws(
    () => prepareRows([
      ["AST", "ast"],
      ["R", "S"]
    ]),
    /Duplicate/
  );
});

test("Empty headers rejected", () => {
  assert.throws(
    () => prepareRows([
      ["Pathogen", ""],
      ["E. coli", "R"]
    ]),
    /Empty column/
  );
});

test("Extra fields rejected", () => {
  assert.throws(
    () => prepareRows([
      ["AST"],
      ["R", "Extra"]
    ]),
    /more fields/
  );
});

test("Short rows padded with missing values", () => {
  const result = prepareRows([
    ["Pathogen", "AST"],
    ["E. coli"]
  ]);

  assert.deepEqual(
    result.rows[0],
    ["E. coli", ""]
  );
});

test("Quoted CSV fields parsed correctly", () => {
  const result = parseCSVText(
    'Pathogen,AST\n"E. coli, strain A",R'
  );

  assert.equal(
    result.rows[0][0],
    "E. coli, strain A"
  );
});

test("Synthetic dataset dimensions", () => {
  const text = readFileSync(
    "public/samples/synthetic-amr-test.csv",
    "utf8"
  );

  const dataset = parseCSVText(text);

  assert.equal(dataset.headers.length, 6);
  assert.equal(dataset.rows.length, 10);
});

test("Synthetic dataset quality assessment", () => {
  const text = readFileSync(
    "public/samples/synthetic-amr-test.csv",
    "utf8"
  );

  const quality = assessDataset(
    parseCSVText(text)
  );

  assert.equal(quality.totalRecords, 10);
  assert.equal(quality.totalColumns, 6);
  assert.equal(quality.missingCells, 1);
  assert.equal(quality.incompleteRecords, 1);
  assert.equal(quality.duplicateRecords, 1);
  assert.equal(quality.completeness, 98.33);
  assert.equal(quality.uniqueness, 90);
  assert.equal(quality.recordsWithoutBasicIssues, 8);
});

test("Column-level missing values", () => {
  const dataset = prepareRows([
    ["Pathogen", "AST"],
    ["E. coli", "R"],
    ["Klebsiella", ""]
  ]);

  const quality = assessDataset(dataset);

  assert.equal(quality.columnQuality[0].missing, 0);
  assert.equal(quality.columnQuality[1].missing, 1);
});

test("File size formatting", () => {
  assert.equal(formatFileSize(100), "100 B");
  assert.equal(formatFileSize(1024), "1.0 KB");
  assert.equal(formatFileSize(1048576), "1.00 MB");
});
