import ResearchEvidence from "./ResearchEvidence";
import BackendResults from "./BackendResults";
import { connectDataset } from "../services/platformService";
import { useRef, useState } from "react";

import {
  Database,
  CloudUpload,
  FolderOpen,
  FileSpreadsheet,
  CheckCircle2,
  AlertTriangle,
  Copy,
  Columns3,
  Trash2,
  RefreshCw,
  ShieldCheck,
  Info,
  LoaderCircle,
  X,
  Table2,
  ChevronLeft,
  ChevronRight
} from "lucide-react";

import { useDataset } from "../hooks/DatasetContext";

import {
  readDataset,
  assessDataset,
  formatFileSize
} from "../services/datasetService";

const PAGE_SIZE = 10;

export default function DatasetManagement() {
  const inputRef = useRef(null);
  const busyRef = useRef(false);

  const {
    dataset,
    quality,
    saveDataset,
    removeDataset
  } = useDataset();

  const [loading, setLoading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [page, setPage] = useState(1);

  async function handleFile(file) {
    if (!file || busyRef.current) return;

    busyRef.current = true;
    setLoading(true);
    setDragging(false);
    setError("");
    setSuccess("");

    try {
      const parsed = await readDataset(file);
      const assessment = assessDataset(parsed);

      let backendMessage = "";
      try {
        const result = await connectDataset(parsed);
        parsed.backendDatasetId = result.dataset_id;
        backendMessage = " Backend dataset registered successfully.";
      } catch (backendError) {
        backendMessage = " Local preview only: " + backendError.message;
      }

      saveDataset(parsed, assessment);
      setPage(1);
      setSuccess("Dataset loaded." + backendMessage);
    } catch (err) {
      setError(
        err.message || "Unable to process dataset."
      );
    } finally {
      busyRef.current = false;
      setLoading(false);

      if (inputRef.current) {
        inputRef.current.value = "";
      }
    }
  }

  function handleDrop(event) {
    event.preventDefault();
    setDragging(false);

    if (busyRef.current) return;

    if (event.dataTransfer.files.length !== 1) {
      setError("Upload one dataset at a time.");
      setSuccess("");
      return;
    }

    handleFile(event.dataTransfer.files[0]);
  }

  function handleRemove() {
    if (busyRef.current) return;

    removeDataset();
    setPage(1);
    setError("");
    setSuccess("");

    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  const metrics = [
    {
      label: "Total records",
      value: quality?.totalRecords,
      icon: Database
    },
    {
      label: "Detected columns",
      value: quality?.totalColumns,
      icon: Columns3
    },
    {
      label: "Missing cells",
      value: quality?.missingCells,
      icon: AlertTriangle,
      warning: (quality?.missingCells || 0) > 0
    },
    {
      label: "Duplicate records",
      value: quality?.duplicateRecords,
      icon: Copy,
      warning: (quality?.duplicateRecords || 0) > 0
    }
  ];

  const totalPages = dataset
    ? Math.ceil(dataset.rows.length / PAGE_SIZE)
    : 1;

  const currentPage = Math.min(page, totalPages);

  const visibleRows = dataset
    ? dataset.rows.slice(
        (currentPage - 1) * PAGE_SIZE,
        currentPage * PAGE_SIZE
      )
    : [];

  return (
    <section className="dataset-page">

      <header className="dataset-banner">

        <div>
          <span className="dataset-eyebrow">
            DATA INTELLIGENCE
          </span>

          <h1>Dataset Management</h1>

          <p>
            Upload, inspect and prepare AMR surveillance datasets.
          </p>
        </div>

        <div className="dataset-banner-icon">
          <Database size={38} strokeWidth={1.5}/>
        </div>

      </header>

      <div className="dataset-info">

        <Info size={18}/>

        <span>
          Files are processed locally in your browser.
          Scientific validation requires the backend pipeline.
          Do not upload identifiable patient information.
        </span>

      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".csv,.xlsx"
        hidden
        disabled={loading}
        onChange={event =>
          handleFile(event.target.files?.[0])
        }
      />

      <div
        className={
          `dataset-upload-zone ${dragging ? "dragging" : ""}`
        }
        aria-busy={loading}
        onDragOver={event => {
          event.preventDefault();

          if (!loading) {
            setDragging(true);
          }
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >

        <div className="upload-symbol">

          {loading ? (
            <LoaderCircle
              size={35}
              className="dataset-spinner"
            />
          ) : (
            <CloudUpload size={38} strokeWidth={1.5}/>
          )}

        </div>

        <h2>
          {loading
            ? "Processing dataset..."
            : "Drag and drop your dataset here"}
        </h2>

        <p>
          CSV or XLSX files up to 20 MB
        </p>

        <button
          className="dataset-primary-button"
          disabled={loading}
          onClick={() => inputRef.current?.click()}
        >

          <FolderOpen size={18}/>

          {dataset ? "Replace dataset" : "Browse files"}

        </button>

        <small>
          First Excel worksheet only.
          Maximum 100,000 records and 250 columns.
        </small>

      </div>

      {error && (

        <div className="dataset-message error" role="alert">

          <AlertTriangle size={20}/>

          <span>{error}</span>

          <button
            aria-label="Dismiss error"
            onClick={() => setError("")}
          >
            <X size={17}/>
          </button>

        </div>

      )}

      {success && (

        <div className="dataset-message success" role="status">

          <CheckCircle2 size={20}/>

          <span>{success}</span>

          <button
            aria-label="Dismiss message"
            onClick={() => setSuccess("")}
          >
            <X size={17}/>
          </button>

        </div>

      )}

      {dataset && (

        <article className="dataset-file-card">

          <div className="dataset-file-icon">
            <FileSpreadsheet size={28}/>
          </div>

          <div className="dataset-file-details">

            <h3>{dataset.name}</h3>

            <p>
              {dataset.extension.toUpperCase()}
              {" | "}
              {formatFileSize(dataset.size)}
              {" | "}
              {dataset.rows.length.toLocaleString()}
              {" records"}
            </p>

          </div>

          <div className="dataset-file-actions">

            <button
              className="dataset-outline-button"
              disabled={loading}
              onClick={() => inputRef.current?.click()}
            >
              <RefreshCw size={16}/>
              Replace
            </button>

            <button
              className="dataset-remove-button"
              disabled={loading}
              onClick={handleRemove}
            >
              <Trash2 size={16}/>
              Remove
            </button>

          </div>

        </article>

      )}

      <div className="dataset-metric-grid">

        {metrics.map(
          ({label, value, icon: Icon, warning}) => (

            <article
              className="dataset-metric-card"
              key={label}
            >

              <div className={
                `dataset-metric-icon ${warning ? "warning" : ""}`
              }>
                <Icon size={23}/>
              </div>

              <div>

                <p>{label}</p>

                <strong>
                  {value === undefined
                    ? "--"
                    : value.toLocaleString()}
                </strong>

              </div>

            </article>

          )
        )}

      </div>

      <article className="dataset-card">

        <div className="dataset-card-header">

          <div>

            <h2>
              <Table2 size={21}/>
              Dataset preview
            </h2>

            <p>
              Inspect uploaded records and column structure.
            </p>

          </div>

          {dataset && (
            <span className="dataset-format-label">
              {dataset.headers.length} columns
            </span>
          )}

        </div>

        {!dataset ? (

          <div className="dataset-empty">

            <FileSpreadsheet size={48} strokeWidth={1.2}/>

            <h3>No dataset uploaded</h3>

            <p>
              Upload a dataset to preview its contents.
            </p>

          </div>

        ) : (

          <>

            <div className="dataset-table-scroll">

              <table className="dataset-table">

                <thead>

                  <tr>

                    <th scope="col">#</th>

                    {dataset.headers.map(header => (

                      <th scope="col" key={header}>
                        {header}
                      </th>

                    ))}

                  </tr>

                </thead>

                <tbody>

                  {visibleRows.map((row, index) => (

                    <tr key={
                      (currentPage - 1) * PAGE_SIZE + index
                    }>

                      <td>
                        {(currentPage - 1) * PAGE_SIZE + index + 1}
                      </td>

                      {row.map((value, columnIndex) => (

                        <td key={columnIndex}>

                          {value === "" ? (

                            <span className="missing-cell">
                              Missing
                            </span>

                          ) : value}

                        </td>

                      ))}

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

            <div className="dataset-pagination">

              <span>
                Showing {(currentPage - 1) * PAGE_SIZE + 1}
                {" - "}
                {Math.min(
                  currentPage * PAGE_SIZE,
                  dataset.rows.length
                )}
                {" of "}
                {dataset.rows.length.toLocaleString()}
                {" records"}
              </span>

              <div>

                <button
                  className="dataset-outline-button"
                  aria-label="Previous page"
                  disabled={currentPage <= 1}
                  onClick={() => setPage(currentPage - 1)}
                >
                  <ChevronLeft size={17}/>
                </button>

                <span>
                  {currentPage} / {totalPages}
                </span>

                <button
                  className="dataset-outline-button"
                  aria-label="Next page"
                  disabled={currentPage >= totalPages}
                  onClick={() => setPage(currentPage + 1)}
                >
                  <ChevronRight size={17}/>
                </button>

              </div>

            </div>

          </>

        )}

      </article>

      <article className="dataset-card">

        <div className="dataset-card-header">

          <div>

            <h2>
              <ShieldCheck size={22}/>
              Preliminary data quality
            </h2>

            <p>
              Structural checks before scientific validation.
            </p>

          </div>

        </div>

        {!quality ? (

          <div className="dataset-empty">

            <ShieldCheck size={45} strokeWidth={1.2}/>

            <h3>Awaiting dataset</h3>

            <p>
              Quality indicators will appear after upload.
            </p>

          </div>

        ) : (

          <div className="dataset-quality-content">

            <div className="quality-summary-grid">

              {[
                {
                  label: "Cell completeness",
                  value: quality.completeness,
                  detail: `${quality.missingCells} empty cells`
                },
                {
                  label: "Record uniqueness",
                  value: quality.uniqueness,
                  detail: `${quality.duplicateRecords} repeated records`
                }
              ].map(item => (

                <div
                  className="quality-summary-item"
                  key={item.label}
                >

                  <div className="quality-summary-title">

                    <span>{item.label}</span>

                    <strong>{item.value}%</strong>

                  </div>

                  <div
                    className="quality-progress"
                    role="progressbar"
                    aria-label={item.label}
                    aria-valuenow={item.value}
                    aria-valuemin={0}
                    aria-valuemax={100}
                  >

                    <div style={{
                      width: `${item.value}%`
                    }}/>

                  </div>

                  <small>{item.detail}</small>

                </div>

              ))}

            </div>

            <div className="dataset-quality-note">

              <Info size={20}/>

              <span>

                {quality.recordsWithoutBasicIssues}
                {" records without detected empty cells or repeated rows. "}

                {quality.incompleteRecords}
                {" incomplete records. "}

                {quality.duplicateRecords}
                {" repeated records. "}

                These checks do not establish scientific validity.

              </span>

            </div>

            <h3 className="column-quality-heading">
              Column-level assessment
            </h3>

            <div className="dataset-table-scroll">

              <table className="dataset-table">

                <thead>

                  <tr>
                    <th scope="col">Column</th>
                    <th scope="col">Populated</th>
                    <th scope="col">Missing</th>
                    <th scope="col">Completeness</th>
                  </tr>

                </thead>

                <tbody>

                  {quality.columnQuality.map(column => (

                    <tr key={column.name}>

                      <td>{column.name}</td>

                      <td>{column.populated}</td>

                      <td>

                        <span className={
                          column.missing > 0
                            ? "missing-cell"
                            : ""
                        }>

                          {column.missing}

                        </span>

                      </td>

                      <td>

                        {(
                          column.populated /
                          quality.totalRecords * 100
                        ).toFixed(1)}%

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

            <div className="dataset-info">

              <Info size={18}/>

              <span>
                No records have been automatically deleted
                or corrected. Missing values and repeated
                records require appropriate review.
              </span>

            </div>

          </div>

        )}

      </article>

      <article className="dataset-integration-card">

        <div className="dataset-metric-icon">
          <Database size={23}/>
        </div>

        <div>

          <h3>Data engineering integration</h3>

          <p>
            {dataset?.backendDatasetId
      ? "Aggregate dataset registered with backend structural validation. Source and clinical validation remain pending."
      : "Local preview available. Backend registration requires compatible aggregate surveillance data."}
          </p>

        </div>

        <span className="integration-pending">
          {dataset?.backendDatasetId ? "Dataset registered" : "Local preview"}
        </span>

      </article>

    <BackendResults dataset={dataset} />
<ResearchEvidence />
</section>
  );
}
