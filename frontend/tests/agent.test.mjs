import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  parseCSVText,
  assessDataset
} from "../src/services/datasetService.js";

import {
  answerQuestion,
  normalizeQuery,
  identifyIntent,
  MAX_QUERY_LENGTH,
  SUGGESTED_QUESTIONS,
  AGENT_MODE
} from "../src/services/agentService.js";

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

const quality = assessDataset(sample);

test("Query whitespace normalization", () => {
  assert.equal(
    normalizeQuery("  Show   warnings  "),
    "Show warnings"
  );
});

test("Empty query handled", () => {
  assert.equal(
    answerQuestion("").title,
    "Enter a question"
  );
});

test("Long query rejected", () => {
  assert.equal(
    answerQuestion(
      "a".repeat(MAX_QUERY_LENGTH + 1)
    ).title,
    "Question too long"
  );
});

test("Summary intent", () => {
  assert.equal(
    identifyIntent("Summarize the uploaded dataset"),
    "summary"
  );
});

test("Resistance intent", () => {
  assert.equal(
    identifyIntent("What is the overall resistance rate?"),
    "resistance"
  );
});

test("Warning intent", () => {
  assert.equal(
    identifyIntent("Show high-priority warning signals"),
    "warnings"
  );
});

test("Trend intent", () => {
  assert.equal(
    identifyIntent("Explain the resistance trends"),
    "trends"
  );
});

test("Forecast intent", () => {
  assert.equal(
    identifyIntent("Show available forecasts"),
    "forecast"
  );
});

test("Quality intent", () => {
  assert.equal(
    identifyIntent("What are the data quality limitations?"),
    "quality"
  );
});

test("Educational question works without dataset", () => {
  assert.equal(
    answerQuestion(
      "Explain antimicrobial resistance"
    ).title,
    "Understanding antimicrobial resistance"
  );
});

test("Clinical requests are not supported", () => {
  const result = answerQuestion(
    "Prescribe antibiotics for a patient",
    sample
  );

  assert.equal(
    result.title,
    "Clinical guidance unavailable"
  );
});

test("Individual antibiotic request rejected", () => {
  assert.equal(
    answerQuestion(
      "Which antibiotic should I take?"
    ).title,
    "Clinical guidance unavailable"
  );
});

test("Missing dataset handled", () => {
  assert.equal(
    answerQuestion(
      "Summarize the uploaded dataset"
    ).title,
    "Dataset required"
  );
});

test("Dataset summary contains actual counts", () => {
  const result = answerQuestion(
    "Summarize the uploaded dataset",
    sample
  );

  assert.equal(
    result.evidence.find(
      item => item.label === "Uploaded records"
    ).value,
    "10"
  );

  assert.equal(
    result.evidence.find(
      item => item.label === "Interpretable AST records"
    ).value,
    "9"
  );
});

test("Resistance response uses calculated values", () => {
  const result = answerQuestion(
    "What is the overall resistance rate?",
    sample
  );

  assert.ok(
    result.evidence.find(
      item => item.label === "Resistant"
    ).value.includes("55.56%")
  );
});

test("Quality response contains duplicate count", () => {
  const result = answerQuestion(
    "What are the data quality limitations?",
    sample,
    quality
  );

  assert.equal(
    result.evidence.find(
      item => item.label === "Duplicate records"
    ).value,
    "1"
  );
});

test("Missing quality results handled", () => {
  assert.equal(
    answerQuestion(
      "Show data quality",
      sample
    ).title,
    "Data quality limitations"
  );
});

test("Synthetic warning signal explained", () => {
  const result = answerQuestion(
    "Show high-priority warning signals",
    forecastSample
  );

  assert.equal(
    result.evidence.find(
      item => item.label === "Critical"
    ).value,
    "1"
  );
});

test("Small dataset does not generate high priority warnings", () => {
  const result = answerQuestion(
    "Show warnings",
    sample
  );

  assert.equal(
    result.evidence.find(
      item => item.label === "Critical"
    ).value,
    "0"
  );
});

test("Historical trend response", () => {
  const result = answerQuestion(
    "Explain the resistance trends",
    forecastSample
  );

  assert.ok(
    result.evidence.some(
      item => item.value.includes("+24.00 pp")
    )
  );
});

test("Available forecast response", () => {
  const result = answerQuestion(
    "Show available forecasts",
    forecastSample
  );

  assert.ok(result.evidence.length > 0);
  assert.ok(result.evidence[0].value.includes("2025"));
});

test("Insufficient forecast data handled", () => {
  const result = answerQuestion(
    "Show available forecasts",
    sample
  );

  assert.equal(result.evidence.length, 0);
});

test("Unsupported dataset handled", () => {
  const result = answerQuestion(
    "Show overall resistance",
    {
      headers: ["Name", "Value"],
      rows: [["Example", "10"]]
    }
  );

  assert.equal(
    result.title,
    "Dataset not supported for local analysis"
  );
});

test("Unsupported questions handled transparently", () => {
  assert.equal(
    answerQuestion(
      "Write a poem about the ocean",
      sample
    ).title,
    "Question not supported in local mode"
  );
});

test("Agent mode identified honestly", () => {
  assert.equal(
    answerQuestion("Hello").mode,
    AGENT_MODE
  );
});

test("All suggested questions supported", () => {
  assert.ok(
    SUGGESTED_QUESTIONS.every(
      question =>
        identifyIntent(question) !== "unsupported"
    )
  );
});
