import api from "./apiService";

export async function connectDataset(dataset) {
  const headers = dataset.headers.map(h =>
    h.toLowerCase().trim().replace(/[\s_-]/g, "")
  );

  const fields = [
    "period", "bacteria", "antibiotic", "location",
    "ast_standard", "tested_count", "resistant_count",
    "intermediate_count", "susceptible_count"
  ];

  const indexes = fields.map(field =>
    headers.indexOf(field.replace(/_/g, ""))
  );

  if (indexes.some(index => index < 0)) {
    throw new Error(
      "Backend ingestion requires explicit aggregate counts, surveillance period, location and AST standard."
    );
  }

  const records = dataset.rows.map(row =>
    Object.fromEntries(fields.map((field, i) => {
      const value = String(row[indexes[i]] ?? "").trim();

      if (!value) {
        throw new Error(`Missing required field: ${field}`);
      }

      if (field.endsWith("_count")) {
        if (!/^\d+$/.test(value)) {
          throw new Error(`Invalid count: ${field}`);
        }
        return [field, Number(value)];
      }

      return [field, value];
    }))
  );

  const synthetic = window.confirm(
    "Is this a synthetic demonstration dataset? Select Cancel to keep the dataset local."
  );

  if (!synthetic) {
    throw new Error("Dataset retained locally pending source authorization.");
  }

  const response = await api.post("/api/platform/datasets", {
    dataset_id: `upload_${crypto.randomUUID()}`,
    name: dataset.name.slice(0, 200),
    source: `User-provided synthetic demonstration: ${dataset.name}`.slice(0, 500),
    is_synthetic: true,
    records
  });

  return response.data;
}

export async function runBackendAnalysis(datasetId, toolName) {
  const response = await api.post(
    `/api/platform/analytics/${encodeURIComponent(datasetId)}/${encodeURIComponent(toolName)}`
  );
  return response.data;
}
