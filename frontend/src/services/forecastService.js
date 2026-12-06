import {
  calculateResistance,
  MIN_SAMPLE_SIZE
} from "./analyticsService.js";

export const MIN_FORECAST_YEARS = 5;
export const MAX_FORECAST_HORIZON = 3;
export const ANOMALY_THRESHOLD = 15;
export const STABLE_THRESHOLD = 1;

function round(value) {
  return Number(value.toFixed(2));
}

export function validYear(value) {
  const text = String(value ?? "").trim();

  if (!/^\d{4}$/.test(text)) {
    return null;
  }

  const year = Number(text);
  const currentYear = new Date().getFullYear();

  return year >= 1900 && year <= currentYear
    ? year
    : null;
}

export function createAnnualTrends(records) {
  const groups = new Map();
  let excluded = 0;

  for (const record of records) {
    const year = validYear(record.year);

    if (year === null) {
      excluded++;
      continue;
    }

    if (!groups.has(year)) {
      groups.set(year, []);
    }

    groups.get(year).push(record);
  }

  const points = [...groups.entries()]
    .map(([year, group]) => {
      const summary = calculateResistance(group);

      return {
        year,
        total: summary.total,
        resistant: summary.resistant,
        susceptible: summary.susceptible,
        intermediate: summary.intermediate,
        rate: summary.total
          ? summary.resistant / summary.total * 100
          : null,
        confidenceInterval: summary.confidenceInterval,
        smallSample: summary.smallSample
      };
    })
    .filter(point => point.total > 0)
    .sort((a, b) => a.year - b.year);

  return {
    points,
    excluded
  };
}

export function calculateAnnualChanges(points) {
  const changes = [];

  for (let i = 1; i < points.length; i++) {
    const previous = points[i - 1];
    const current = points[i];

    const gap = current.year - previous.year;

    if (gap <= 0) {
      continue;
    }

    const difference = current.rate - previous.rate;

    changes.push({
      fromYear: previous.year,
      toYear: current.year,
      gap,
      change: round(difference),
      annualizedChange: round(difference / gap),
      consecutive: gap === 1,
      smallSample:
        previous.total < MIN_SAMPLE_SIZE ||
        current.total < MIN_SAMPLE_SIZE
    });
  }

  return changes;
}

export function linearRegression(points) {
  if (points.length < 2) {
    return null;
  }

  if (
    points.some(point =>
      !Number.isFinite(point.year) ||
      !Number.isFinite(point.rate) ||
      point.rate < 0 ||
      point.rate > 100
    )
  ) {
    return null;
  }

  const origin = points[0].year;

  const x = points.map(point => point.year - origin);
  const y = points.map(point => point.rate);

  const n = points.length;

  const meanX = x.reduce((a, b) => a + b, 0) / n;
  const meanY = y.reduce((a, b) => a + b, 0) / n;

  const numerator = x.reduce(
    (sum, value, index) =>
      sum + (value - meanX) * (y[index] - meanY),
    0
  );

  const denominator = x.reduce(
    (sum, value) =>
      sum + (value - meanX) ** 2,
    0
  );

  if (denominator === 0) {
    return null;
  }

  const slope = numerator / denominator;
  const intercept = meanY - slope * meanX;

  const predict = year =>
    intercept + slope * (year - origin);

  const residuals = points.map(
    point => point.rate - predict(point.year)
  );

  const sse = residuals.reduce(
    (sum, value) => sum + value ** 2,
    0
  );

  const sst = y.reduce(
    (sum, value) => sum + (value - meanY) ** 2,
    0
  );

  const mae = residuals.reduce(
    (sum, value) => sum + Math.abs(value),
    0
  ) / n;

  return {
    slope,
    intercept,
    origin,
    rSquared: sst === 0 ? null : 1 - sse / sst,
    mae,
    rmse: Math.sqrt(sse / n),
    predict
  };
}

export function trendDirection(slope) {
  if (!Number.isFinite(slope)) {
    return "Unavailable";
  }

  if (slope > STABLE_THRESHOLD) {
    return "Increasing";
  }

  if (slope < -STABLE_THRESHOLD) {
    return "Decreasing";
  }

  return "Stable";
}

export function forecastResistance(points, horizon = 3) {
  const unavailable = reason => ({
    available: false,
    reason,
    predictions: [],
    model: null
  });

  if (
    !Number.isInteger(horizon) ||
    horizon < 1 ||
    horizon > MAX_FORECAST_HORIZON
  ) {
    return unavailable("Invalid forecast horizon.");
  }

  if (points.length < MIN_FORECAST_YEARS) {
    return unavailable(
      `At least ${MIN_FORECAST_YEARS} annual observations are required.`
    );
  }

  const ordered = [...points].sort(
    (a, b) => a.year - b.year
  );

  if (
    ordered.some(point =>
      !Number.isFinite(point.total) ||
      point.total < MIN_SAMPLE_SIZE
    )
  ) {
    return unavailable(
      `Each reporting year requires at least ${MIN_SAMPLE_SIZE} interpretable records.`
    );
  }

  if (
    ordered.some(
      (point, index) =>
        index > 0 &&
        point.year - ordered[index - 1].year !== 1
    )
  ) {
    return unavailable(
      "Forecasting requires consecutive annual observations."
    );
  }

  const model = linearRegression(ordered);

  if (!model) {
    return unavailable("Unable to fit a regression model.");
  }

  const latestYear = ordered.at(-1).year;

  const predictions = Array.from(
    { length: horizon },
    (_, index) => {
      const year = latestYear + index + 1;
      const raw = model.predict(year);

      return {
        year,
        rate: raw >= 0 && raw <= 100
          ? round(raw)
          : null,
        outsideBounds: raw < 0 || raw > 100
      };
    }
  );

  return {
    available: true,
    reason: null,
    predictions,
    model: {
      slope: round(model.slope),
      direction: trendDirection(model.slope),
      rSquared: model.rSquared === null
        ? null
        : round(model.rSquared),
      mae: round(model.mae),
      rmse: round(model.rmse)
    }
  };
}

export function detectAnnualAnomalies(
  points,
  threshold = ANOMALY_THRESHOLD
) {
  if (
    !Number.isFinite(threshold) ||
    threshold <= 0 ||
    threshold > 100
  ) {
    throw new Error("Invalid anomaly threshold.");
  }

  return calculateAnnualChanges(points).map(change => {
    const eligible =
      change.consecutive && !change.smallSample;

    const flagged =
      eligible &&
      Math.abs(change.change) >= threshold;

    return {
      ...change,
      eligible,
      flagged,
      status: !eligible
        ? "Insufficient comparable data"
        : flagged
          ? "Unusual change"
          : "Below threshold",
      direction: change.change > 0
        ? "Increase"
        : change.change < 0
          ? "Decrease"
          : "Unchanged"
    };
  });
}

export function formatRate(value) {
  return value === null || !Number.isFinite(value)
    ? "N/A"
    : `${value.toFixed(2)}%`;
}

export function formatChange(value) {
  return !Number.isFinite(value)
    ? "N/A"
    : `${value > 0 ? "+" : ""}${value.toFixed(2)} pp`;
}
