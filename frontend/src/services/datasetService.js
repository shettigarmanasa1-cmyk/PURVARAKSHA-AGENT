import Papa from "papaparse";

export const MAX_FILE_SIZE = 20 * 1024 * 1024;
export const MAX_RECORDS = 100000;
export const MAX_COLUMNS = 250;

export function normalizeCell(value) {
  if (value === null || value === undefined) {
    return "";
  }

  if (value instanceof Date) {
    return value.toISOString();
  }

  return String(value).trim();
}

export function validateFile(file) {
  if (!file) {
    throw new Error("Please select a dataset.");
  }

  const extension = file.name
    .split(".")
    .pop()
    .toLowerCase();

  if (!["csv", "xlsx"].includes(extension)) {
    throw new Error(
      "Unsupported format. Upload a CSV or XLSX file."
    );
  }

  if (file.size === 0) {
    throw new Error("The selected file is empty.");
  }

  if (file.size > MAX_FILE_SIZE) {
    throw new Error("File exceeds the 20 MB limit.");
  }

  return extension;
}

export function prepareRows(rawRows) {
  if (!Array.isArray(rawRows)) {
    throw new Error("Invalid dataset structure.");
  }

  const rows = rawRows.filter(
    row =>
      Array.isArray(row) &&
      row.some(value => normalizeCell(value) !== "")
  );

  if (rows.length < 2) {
    throw new Error(
      "A header and at least one data record are required."
    );
  }

  const headers = rows[0].map(normalizeCell);

  if (headers.length > MAX_COLUMNS) {
    throw new Error(
      "Dataset exceeds the 250-column limit."
    );
  }

  if (headers.some(header => header === "")) {
    throw new Error("Empty column headings detected.");
  }

  const normalizedHeaders = headers.map(
    header => header.toLowerCase()
  );

  if (
    new Set(normalizedHeaders).size !==
    normalizedHeaders.length
  ) {
    throw new Error("Duplicate column headings detected.");
  }

  const dataRows = rows.slice(1);

  if (dataRows.length > MAX_RECORDS) {
    throw new Error(
      "Dataset exceeds the 100,000-record local limit."
    );
  }

  if (
    dataRows.some(
      row =>
        row.length > headers.length &&
        row.slice(headers.length).some(
          value => normalizeCell(value) !== ""
        )
    )
  ) {
    throw new Error(
      "Some records contain more fields than the header."
    );
  }

  const normalizedRows = dataRows.map(
    row =>
      headers.map(
        (_, index) => normalizeCell(row[index])
      )
  );

  return {
    headers,
    rows: normalizedRows
  };
}

export function parseCSVText(text) {
  const result = Papa.parse(text, {
    header: false,
    skipEmptyLines: "greedy",
    dynamicTyping: false
  });

  const errors = result.errors.filter(
    error => error.code !== "UndetectableDelimiter"
  );

  if (errors.length) {
    throw new Error(
      "CSV parsing failed: " + errors[0].message
    );
  }

  return prepareRows(result.data);
}

export async function readDataset(file) {
  const extension = validateFile(file);

  let prepared;

  if (extension === "csv") {
    const text = await file.text();
    prepared = parseCSVText(text);
  } else {
    const module = await import(
      "read-excel-file/browser"
    );

    const rawRows = await module.default(file);

    prepared = prepareRows(rawRows);
  }

  return {
    name: file.name,
    size: file.size,
    extension,
    headers: prepared.headers,
    rows: prepared.rows,
    uploadedAt: new Date().toISOString()
  };
}

export function assessDataset(dataset) {
  const { headers, rows } = dataset;

  let missingCells = 0;
  let incompleteRecords = 0;
  let duplicateRecords = 0;
  let recordsWithoutBasicIssues = 0;

  const seen = new Set();

  const columnQuality = headers.map(name => ({
    name,
    missing: 0,
    populated: 0
  }));

  for (const row of rows) {
    let incomplete = false;

    row.forEach((value, index) => {
      if (normalizeCell(value) === "") {
        missingCells++;
        incomplete = true;
        columnQuality[index].missing++;
      } else {
        columnQuality[index].populated++;
      }
    });

    if (incomplete) {
      incompleteRecords++;
    }

    const signature = JSON.stringify(row);
    const duplicate = seen.has(signature);

    if (duplicate) {
      duplicateRecords++;
    } else {
      seen.add(signature);
    }

    if (!incomplete && !duplicate) {
      recordsWithoutBasicIssues++;
    }
  }

  const totalCells = rows.length * headers.length;

  const completeness = totalCells
    ? ((totalCells - missingCells) / totalCells) * 100
    : 0;

  const uniqueness = rows.length
    ? ((rows.length - duplicateRecords) / rows.length) * 100
    : 0;

  return {
    totalRecords: rows.length,
    totalColumns: headers.length,
    missingCells,
    incompleteRecords,
    duplicateRecords,
    recordsWithoutBasicIssues,
    completeness: Number(completeness.toFixed(2)),
    uniqueness: Number(uniqueness.toFixed(2)),
    columnQuality
  };
}

export function formatFileSize(bytes) {
  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
