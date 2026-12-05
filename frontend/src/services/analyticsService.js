export const MIN_SAMPLE_SIZE = 30;
export const MAX_HEATMAP_CELLS = 2500;

const ALIASES = {
  pathogen: [
    "pathogen",
    "pathogenname",
    "organism",
    "organismname",
    "bacteria",
    "bacterium",
    "species"
  ],

  antibiotic: [
    "antibiotic",
    "antibioticname",
    "antimicrobial",
    "abtargets",
    "drug"
  ],

  year: [
    "year",
    "reportingyear",
    "collectionyear"
  ],

  specimen: [
    "specimen",
    "specimentype",
    "sampletype",
    "sample"
  ],

  ast: [
    "ast",
    "astresult",
    "astinterpretation",
    "interpretation",
    "sir",
    "susceptibilityresult"
  ]
};

function clean(value) {
  return String(value ?? "").trim();
}

function normalizeHeader(value) {
  return clean(value)
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
}

export function normalizeAST(value) {
  const mapping = {
    R: "R",
    RESISTANT: "R",
    S: "S",
    SUSCEPTIBLE: "S",
    I: "I",
    INTERMEDIATE: "I"
  };

  return mapping[clean(value).toUpperCase()] || null;
}

export function detectColumns(headers) {
  const normalized = headers.map(normalizeHeader);

  return Object.fromEntries(
    Object.entries(ALIASES).map(
      ([field, aliases]) => [
        field,
        normalized.findIndex(
          header => aliases.includes(header)
        )
      ]
    )
  );
}

export function prepareAnalytics(dataset) {
  const unsupported = reason => ({
    supported: false,
    reason,
    records: [],
    excluded: 0
  });

  if (!dataset) {
    return unsupported("Upload a dataset first.");
  }

  if (
    !Array.isArray(dataset.headers) ||
    !Array.isArray(dataset.rows)
  ) {
    return unsupported("Invalid dataset structure.");
  }

  const normalizedHeaders = dataset.headers.map(
    normalizeHeader
  );

  const aggregateIndicators = [
    "percentresistant",
    "interpretableast",
    "totalspecimenisolates",
    "resistantcount",
    "susceptiblecount",
    "totaltested",
    "resistancepercentage"
  ];

  if (
    aggregateIndicators.some(
      header => normalizedHeaders.includes(header)
    )
  ) {
    return unsupported(
      "Aggregated surveillance data detected. " +
      "This dataset requires the backend aggregate-data pipeline."
    );
  }

  const columns = detectColumns(dataset.headers);

  const missing = [
    "pathogen",
    "antibiotic",
    "ast"
  ].filter(field => columns[field] < 0);

  if (missing.length) {
    return unsupported(
      "Required isolate-level columns missing: " +
      missing.join(", ")
    );
  }

  const records = [];
  let excluded = 0;

  for (const row of dataset.rows) {
    const pathogen = clean(row[columns.pathogen]);
    const antibiotic = clean(row[columns.antibiotic]);
    const ast = normalizeAST(row[columns.ast]);

    if (!pathogen || !antibiotic || !ast) {
      excluded++;
      continue;
    }

    records.push({
      pathogen,
      antibiotic,
      ast,

      year:
        columns.year >= 0
          ? clean(row[columns.year]) || "Not specified"
          : "Not specified",

      specimen:
        columns.specimen >= 0
          ? clean(row[columns.specimen]) || "Not specified"
          : "Not specified"
    });
  }

  return {
    supported: true,
    records,
    excluded,
    columns
  };
}

export function getFilterOptions(records, field) {
  return [...new Set(
    records.map(record => record[field])
  )].sort((a, b) =>
    a.localeCompare(b, undefined, {
      numeric: true
    })
  );
}

export function filterRecords(records, filters) {
  return records.filter(record =>
    Object.entries(filters).every(
      ([field, value]) =>
        !value || record[field] === value
    )
  );
}

function percentage(count, total) {
  return total
    ? Number(((count / total) * 100).toFixed(2))
    : null;
}

export function wilsonInterval(successes, total) {
  if (
    !Number.isInteger(total) ||
    !Number.isInteger(successes) ||
    total <= 0 ||
    successes < 0 ||
    successes > total
  ) {
    return null;
  }

  const z = 1.959963984540054;
  const p = successes / total;
  const z2 = z * z;

  const denominator = 1 + z2 / total;

  const center = (
    p + z2 / (2 * total)
  ) / denominator;

  const margin = (
    z * Math.sqrt(
      p * (1 - p) / total +
      z2 / (4 * total * total)
    )
  ) / denominator;

  return {
    lower: Number(
      (Math.max(0, center - margin) * 100).toFixed(2)
    ),

    upper: Number(
      (Math.min(1, center + margin) * 100).toFixed(2)
    )
  };
}

export function calculateResistance(records) {
  const counts = {
    R: 0,
    S: 0,
    I: 0
  };

  for (const record of records) {
    if (
      Object.prototype.hasOwnProperty.call(
        counts,
        record.ast
      )
    ) {
      counts[record.ast]++;
    }
  }

  const total = counts.R + counts.S + counts.I;

  return {
    total,
    resistant: counts.R,
    susceptible: counts.S,
    intermediate: counts.I,

    resistantPercent: percentage(counts.R, total),
    susceptiblePercent: percentage(counts.S, total),
    intermediatePercent: percentage(counts.I, total),

    confidenceInterval: wilsonInterval(
      counts.R,
      total
    ),

    smallSample:
      total > 0 && total < MIN_SAMPLE_SIZE
  };
}

export function groupResistance(records, field) {
  const groups = new Map();

  for (const record of records) {
    const key = record[field];

    if (!groups.has(key)) {
      groups.set(key, []);
    }

    groups.get(key).push(record);
  }

  return [...groups.entries()]
    .map(([name, group]) => ({
      name,
      ...calculateResistance(group)
    }))
    .sort((a, b) =>
      a.name.localeCompare(
        b.name,
        undefined,
        { numeric: true }
      )
    );
}

export function createAntibiogram(records) {
  const pathogens = getFilterOptions(
    records,
    "pathogen"
  );

  const antibiotics = getFilterOptions(
    records,
    "antibiotic"
  );

  if (
    pathogens.length * antibiotics.length >
    MAX_HEATMAP_CELLS
  ) {
    return {
      limited: true,
      pathogens,
      antibiotics,
      matrix: []
    };
  }

  const grouped = new Map();

  for (const record of records) {
    const key = JSON.stringify([
      record.pathogen,
      record.antibiotic
    ]);

    if (!grouped.has(key)) {
      grouped.set(key, []);
    }

    grouped.get(key).push(record);
  }

  const matrix = pathogens.map(pathogen => ({
    pathogen,

    cells: antibiotics.map(antibiotic => {
      const key = JSON.stringify([
        pathogen,
        antibiotic
      ]);

      return {
        antibiotic,
        ...calculateResistance(
          grouped.get(key) || []
        )
      };
    })
  }));

  return {
    limited: false,
    pathogens,
    antibiotics,
    matrix
  };
}

export function getResistanceColor(value) {
  if (value === null) return "no-data";
  if (value < 30) return "low";
  if (value < 60) return "moderate";
  return "high";
}

export function formatPercent(value) {
  return value === null
    ? "N/A"
    : `${value.toFixed(2)}%`;
}
