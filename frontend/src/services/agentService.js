import {
  prepareAnalytics,
  calculateResistance
} from "./analyticsService.js";

import {
  buildRiskAssessment,
  summarizeRisk
} from "./riskService.js";

import {
  formatRate,
  formatChange
} from "./forecastService.js";

export const MAX_QUERY_LENGTH = 1000;

export const AGENT_MODE = "Local analytical assistant";

export const SUGGESTED_QUESTIONS = [
  "Summarize the uploaded dataset",
  "What is the overall resistance rate?",
  "Show high-priority warning signals",
  "Explain the resistance trends",
  "Show available forecasts",
  "What are the data quality limitations?",
  "Explain antimicrobial resistance"
];

function response(title, text, evidence = []) {
  return {
    title,
    text,
    evidence,
    mode: AGENT_MODE,
    generatedAt: new Date().toISOString()
  };
}

export function normalizeQuery(query) {
  return String(query ?? "")
    .trim()
    .replace(/\s+/g, " ");
}

export function identifyIntent(query) {
  const text = normalizeQuery(query).toLowerCase();

  if (
    /\b(prescribe|prescription|dosage|dose|diagnose|diagnosis|treatment|medication|patient|medicine)\b/.test(text) ||
    /which antibiotic should|what antibiotic should|what antibiotic can|antibiotic should i take|cure my|treat my|should i take/.test(text)
  ) {
    return "clinical";
  }

  if (
    /what is amr|what does amr|explain antimicrobial resistance|what is antimicrobial resistance|define amr/.test(text)
  ) {
    return "education";
  }

  if (
    /data quality|limitations|missing|duplicate|validation|reliability/.test(text)
  ) {
    return "quality";
  }

  if (
    /forecast|predict|future|projection/.test(text)
  ) {
    return "forecast";
  }

  if (
    /warning|alert|risk|critical|anomal|high.priority/.test(text)
  ) {
    return "warnings";
  }

  if (
    /trend|increase|decrease|historical|year.wise/.test(text)
  ) {
    return "trends";
  }

  if (
    /resistance rate|resistance percentage|overall resistance|susceptibility|antibiogram/.test(text)
  ) {
    return "resistance";
  }

  if (
    /summary|summarize|dataset|overview|uploaded data/.test(text)
  ) {
    return "summary";
  }

  if (
    /^(hi|hello|hey|help)[!. ]*$/.test(text)
  ) {
    return "greeting";
  }

  return "unsupported";
}

function assessmentEvidence(item) {
  return {
    label: `${item.pathogen} | ${item.antibiotic} | ${item.specimen}`,
    value: `${formatRate(item.rate)} resistance; n=${item.total}; year=${item.year ?? "N/A"}; indicator=${item.level}`
  };
}

export function answerQuestion(
  query,
  dataset = null,
  quality = null
) {
  const text = normalizeQuery(query);

  if (!text) {
    return response(
      "Enter a question",
      "Please enter a surveillance-related question."
    );
  }

  if (text.length > MAX_QUERY_LENGTH) {
    return response(
      "Question too long",
      `Please limit your question to ${MAX_QUERY_LENGTH} characters.`
    );
  }

  const intent = identifyIntent(text);

  if (intent === "clinical") {
    return response(
      "Clinical guidance unavailable",
      "This assistant supports population-level AMR surveillance. It cannot diagnose patients, prescribe antibiotics or recommend individual treatment. Please consult a qualified healthcare professional for clinical decisions."
    );
  }

  if (intent === "education") {
    return response(
      "Understanding antimicrobial resistance",
      "Antimicrobial resistance occurs when microorganisms no longer respond adequately to medicines intended to control them. Surveillance systems monitor resistance patterns across populations and reporting periods to support public health review."
    );
  }

  if (intent === "greeting") {
    return response(
      "Welcome to PURVARAKSHA AGENT",
      "I can summarize your uploaded dataset, calculate observed resistance, explain historical changes and display preliminary surveillance warnings and forecasts."
    );
  }

  if (intent === "unsupported") {
    return response(
      "Question not supported in local mode",
      "The local assistant supports dataset summaries, overall resistance, data quality, historical trends, forecasts and early warning indicators. Open-ended AI reasoning will be available after backend agent integration."
    );
  }

  if (!dataset) {
    return response(
      "Dataset required",
      "Upload a CSV or XLSX dataset in Dataset Management before requesting dataset-specific analysis."
    );
  }

  if (intent === "quality") {
    if (!quality) {
      return response(
        "Data quality limitations",
        "Dataset quality results are unavailable. Scientific provenance, isolate deduplication, breakpoint compatibility and source comparability have not been independently verified."
      );
    }

    return response(
      "Dataset quality review",
      "These are basic structural quality checks. Passing them does not establish scientific validity or clinical suitability.",
      [
        {
          label: "Total records",
          value: String(quality.totalRecords ?? dataset.rows.length)
        },
        {
          label: "Missing cells",
          value: String(quality.missingCells ?? "Unavailable")
        },
        {
          label: "Incomplete records",
          value: String(quality.incompleteRecords ?? "Unavailable")
        },
        {
          label: "Duplicate records",
          value: String(quality.duplicateRecords ?? "Unavailable")
        },
        {
          label: "Completeness",
          value: quality.completeness == null
            ? "Unavailable"
            : `${quality.completeness}%`
        },
        {
          label: "Scientific validation",
          value: "Pending"
        }
      ]
    );
  }

  const prepared = prepareAnalytics(dataset);

  if (!prepared.supported) {
    return response(
      "Dataset not supported for local analysis",
      prepared.reason || "Required AST columns are unavailable."
    );
  }

  if (intent === "summary") {
    const pathogens = new Set(
      prepared.records.map(record => record.pathogen)
    );

    const antibiotics = new Set(
      prepared.records.map(record => record.antibiotic)
    );

    return response(
      "Uploaded dataset summary",
      "The following summary is calculated from the currently uploaded dataset. Results describe uploaded records rather than individual patients or national resistance prevalence.",
      [
        {
          label: "Dataset",
          value: dataset.name || "Uploaded dataset"
        },
        {
          label: "Uploaded records",
          value: String(dataset.rows.length)
        },
        {
          label: "Interpretable AST records",
          value: String(prepared.records.length)
        },
        {
          label: "Excluded records",
          value: String(prepared.excluded)
        },
        {
          label: "Distinct pathogen labels",
          value: String(pathogens.size)
        },
        {
          label: "Distinct antibiotic labels",
          value: String(antibiotics.size)
        }
      ]
    );
  }

  if (intent === "resistance") {
    const result = calculateResistance(prepared.records);

    return response(
      "Overall observed resistance",
      "These are pooled descriptive percentages across the uploaded interpretable AST records. They are not an organism-specific clinical antibiogram or a treatment recommendation.",
      [
        {
          label: "Interpretable records",
          value: String(result.total)
        },
        {
          label: "Resistant",
          value: `${result.resistant} records; ${formatRate(result.resistantPercent)}`
        },
        {
          label: "Susceptible",
          value: `${result.susceptible} records; ${formatRate(result.susceptiblePercent)}`
        },
        {
          label: "Intermediate",
          value: `${result.intermediate} records; ${formatRate(result.intermediatePercent)}`
        },
        {
          label: "Sample-size status",
          value: result.total === 0
            ? "No interpretable records"
            : result.smallSample
              ? "Limited sample"
              : "Meets prototype count threshold"
        }
      ]
    );
  }

  const result = buildRiskAssessment(dataset);

  if (intent === "warnings") {
    const summary = summarizeRisk(result.assessments);

    return response(
      "Preliminary surveillance warning signals",
      result.warnings.length
        ? `${result.warnings.length} combinations meet the local high-priority review rules. Showing up to 10 signals. These are not confirmed outbreaks or validated risk scores.`
        : "No combinations meet the local high-priority review rules. This does not establish absence of resistance risk.",
      [
        ...Object.entries(summary).map(
          ([label, value]) => ({
            label,
            value: String(value)
          })
        ),
        ...result.warnings.slice(0, 10)
          .map(assessmentEvidence)
      ]
    );
  }

  if (intent === "trends") {
    const comparable = result.assessments.filter(
      item =>
        item.annualChange !== null &&
        item.level !== "Insufficient evidence"
    );

    const sorted = [...comparable].sort(
      (a, b) =>
        Math.abs(b.annualChange) -
        Math.abs(a.annualChange)
    );

    return response(
      "Historical resistance changes",
      comparable.length
        ? "The following combinations have consecutive annual observations and meet the latest-year prototype count threshold. Previous-year sample sufficiency and source comparability must still be reviewed."
        : "No combinations have sufficient latest-year evidence and consecutive observations for this summary.",
      sorted.slice(0, 10).map(item => ({
        label: `${item.pathogen} | ${item.antibiotic} | ${item.specimen}`,
        value: `${formatChange(item.annualChange)}; latest year=${item.year}; latest n=${item.total}`
      }))
    );
  }

  if (intent === "forecast") {
    const available = result.assessments.filter(
      item =>
        item.forecast &&
        Number.isFinite(item.forecast.rate)
    );

    return response(
      "Exploratory resistance forecasts",
      available.length
        ? "These are preliminary linear regression estimates from eligible annual observations. Prediction intervals and independent model validation are unavailable."
        : "No valid forecasts are available. Forecasting requires sufficient consecutive annual observations, specimen metadata and minimum annual record counts.",
      available.slice(0, 10).map(item => ({
        label: `${item.pathogen} | ${item.antibiotic} | ${item.specimen}`,
        value: `${item.forecast.year}: ${formatRate(item.forecast.rate)}; exploratory estimate`
      }))
    );
  }

  return response(
    "Analysis unavailable",
    "This request is not supported by the local analytical assistant."
  );
}
