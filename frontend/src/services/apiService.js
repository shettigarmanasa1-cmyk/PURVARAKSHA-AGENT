import axios from "axios";

export const API_BASE_URL = (
  import.meta.env?.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 150000,
  headers: {
    "Content-Type": "application/json"
  }
});

export function getAPIError(error) {
  if (error?.code === "ECONNABORTED") {
    return "The backend request timed out.";
  }

  if (!error?.response) {
    return "Unable to connect to the backend server.";
  }

  const detail = error.response.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail
      .map(item => item.msg || "Invalid request")
      .join("; ");
  }

  return `Backend request failed (${error.response.status}).`;
}

export async function getBackendHealth() {
  const response = await api.get("/health", {
    timeout: 5000
  });

  return response.data;
}

export async function getAgentCapabilities() {
  const response = await api.get(
    "/api/agent/capabilities",
    { timeout: 10000 }
  );

  return response.data;
}

export async function getBackendDatasets() {
  const response = await api.get(
    "/api/agent/datasets",
    { timeout: 10000 }
  );

  if (!Array.isArray(response.data?.datasets)) {
    throw new Error("Invalid backend dataset response.");
  }

  return response.data.datasets;
}

export async function getBackendDatasetSummary(datasetId) {
  const id = String(datasetId ?? "").trim();

  if (!id || id.length > 128) {
    throw new Error("A valid dataset ID is required.");
  }

  const response = await api.get(
    `/api/agent/datasets/${encodeURIComponent(id)}`
  );

  return response.data;
}

export function createAgentRequest(question, datasetId = null) {
  const text = String(question ?? "").trim();

  if (text.length < 3 || text.length > 4000) {
    throw new Error(
      "Question must contain 3 to 4000 characters."
    );
  }

  const id = datasetId === null
    ? null
    : String(datasetId).trim();

  if (id !== null && (!id || id.length > 128)) {
    throw new Error("Invalid dataset ID.");
  }

  return {
    question: text,
    dataset_id: id
  };
}

export async function sendAgentQuestion(
  question,
  datasetId = null
) {
  const request = createAgentRequest(
    question,
    datasetId
  );

  const response = await api.post(
    "/api/agent/chat",
    request
  );

  const result = response.data;

  const validStatuses = [
    "completed",
    "not_ready",
    "needs_data",
    "error"
  ];

  if (
    !result ||
    !validStatuses.includes(result.status) ||
    typeof result.answer !== "string"
  ) {
    throw new Error("Invalid AI Agent response.");
  }

  return result;
}

export default api;
