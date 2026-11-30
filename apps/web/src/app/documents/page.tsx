"use client";

import { ChangeEvent, FormEvent, useEffect, useMemo, useState } from "react";
import {
  deleteDocument,
  DocumentChunk,
  getDocumentChunks,
  getDocuments,
  searchWorkspace,
  SemanticSearchResult,
  uploadDocument,
  Document,
} from "@/lib/documents";
import {
  ApiError,
  getCurrentUser,
  getDevelopmentConfig,
} from "@/lib/api";
import {
  clearDevConfig,
  developmentConnectionEnabled,
  getDevConfig,
  saveDevConfig,
  DevConfig,
} from "@/lib/dev-config";

const PAGE_SIZE = 20;

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(value: string): string {
  return new Date(value).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function statusStyle(status: string): string {
  switch (status.toLowerCase()) {
    case "completed":
      return "bg-green-100 text-green-700";
    case "processing":
      return "bg-blue-100 text-blue-700";
    case "queued":
      return "bg-yellow-100 text-yellow-700";
    case "failed":
      return "bg-red-100 text-red-700";
    case "uploaded":
      return "bg-gray-100 text-gray-700";
    default:
      return "bg-gray-100 text-gray-700";
  }
}

function getFileIcon(extension: string): string {
  switch (extension.replace(/^\./, "").toLowerCase()) {
    case "pdf":
      return "PDF";
    case "docx":
      return "DOC";
    case "txt":
      return "TXT";
    default:
      return extension.toUpperCase();
  }
}

export default function DocumentsPage() {
  const [config, setConfig] = useState<DevConfig>({
    workspaceId: "",
    accessToken: "",
  });

  const [configured, setConfigured] = useState(false);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);

  const [search, setSearch] = useState("");
  const [semanticQuery, setSemanticQuery] = useState("");
  const [semanticResults, setSemanticResults] = useState<
    SemanticSearchResult[]
  >([]);
  const [semanticLoading, setSemanticLoading] = useState(false);
  const [semanticError, setSemanticError] = useState("");
  const [semanticSearched, setSemanticSearched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showConfig, setShowConfig] = useState(true);
  const [previewDocument, setPreviewDocument] = useState<Document | null>(null);
  const [previewChunks, setPreviewChunks] = useState<DocumentChunk[]>([]);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState("");

  function displayError(err: unknown): string {
    if (err instanceof ApiError) {
      return err.requestId
        ? `${err.message} (Request ID: ${err.requestId})`
        : err.message;
    }

    return err instanceof Error ? err.message : "The request failed.";
  }

  async function loadDocuments(
    currentConfig: DevConfig = config,
    currentPage: number = page,
  ): Promise<boolean> {
    if (!currentConfig.workspaceId || !currentConfig.accessToken) {
      setError("Enter your workspace ID and access token first.");
      setConfigured(false);
      return false;
    }

    setLoading(true);
    setError("");

    try {
      const result = await getDocuments(
        currentConfig.workspaceId,
        currentConfig.accessToken,
        PAGE_SIZE,
        currentPage * PAGE_SIZE,
      );

      setDocuments(result.items);
      setTotal(result.total);
      setConfigured(true);
      return true;
    } catch (err) {
      setConfigured(false);
      setError(displayError(err));
      return false;
    } finally {
      setLoading(false);
    }
  }

  async function handleSemanticSearch(
    event: FormEvent<HTMLFormElement>,
  ): Promise<void> {
    event.preventDefault();
    const query = semanticQuery.trim();

    if (!configured) {
      setSemanticError("Connect an authorized workspace before searching.");
      return;
    }
    if (!query) {
      setSemanticError("Enter a question or phrase to search.");
      return;
    }

    setSemanticLoading(true);
    setSemanticError("");
    setSemanticResults([]);
    setSemanticSearched(false);

    try {
      const response = await searchWorkspace(
        config.workspaceId,
        config.accessToken,
        { query, top_k: 5 },
      );
      setSemanticResults(response.results);
      setSemanticSearched(true);
    } catch (err) {
      setSemanticError(displayError(err));
    } finally {
      setSemanticLoading(false);
    }
  }

  async function connectConfiguration(
    currentConfig: DevConfig,
    persist: boolean,
  ): Promise<void> {
    setLoading(true);
    setError("");
    setSuccess("");

    try {
      await getCurrentUser(currentConfig.accessToken);
      const result = await getDocuments(
        currentConfig.workspaceId,
        currentConfig.accessToken,
        PAGE_SIZE,
        0,
      );

      if (persist) {
        saveDevConfig(currentConfig);
        setSuccess("Connected. Configuration is saved for this browser session.");
      }

      setConfig(currentConfig);
      setDocuments(result.items);
      setTotal(result.total);
      setPage(0);
      setConfigured(true);
      setShowConfig(false);
      setSemanticResults([]);
      setSemanticSearched(false);
      setSemanticError("");
    } catch (err) {
      setConfigured(false);
      setShowConfig(true);
      setError(displayError(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!developmentConnectionEnabled) return;

    const stored = getDevConfig();

    if (stored.workspaceId && stored.accessToken) {
      void Promise.resolve().then(() => {
        setConfig(stored);
        void connectConfiguration(stored, false);
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (
      !configured ||
      !documents.some((document) =>
        ["uploaded", "queued", "processing"].includes(
          document.status.toLowerCase(),
        ),
      )
    ) {
      return;
    }

    const intervalId = window.setInterval(() => {
      void getDocuments(
        config.workspaceId,
        config.accessToken,
        PAGE_SIZE,
        page * PAGE_SIZE,
      )
        .then((result) => {
          setDocuments(result.items);
          setTotal(result.total);
        })
        .catch((err) => {
          console.error("Document status refresh failed", err);
        });
    }, 5000);

    return () => window.clearInterval(intervalId);
  }, [configured, config, documents, page]);

  async function handlePreviewChunks(document: Document) {
    setPreviewDocument(document);
    setPreviewChunks([]);
    setPreviewError("");
    setPreviewLoading(true);

    try {
      const result = await getDocumentChunks(
        config.workspaceId,
        document.id,
        config.accessToken,
      );
      setPreviewChunks(result.items);
    } catch (err) {
      setPreviewError(displayError(err));
    } finally {
      setPreviewLoading(false);
    }
  }

  async function handleSaveConfig() {
    if (!developmentConnectionEnabled) {
      setError("Development connection is disabled outside development.");
      return;
    }

    if (!config.workspaceId.trim() || !config.accessToken.trim()) {
      setError("Both workspace ID and access token are required.");
      return;
    }

    const workspaceId = config.workspaceId.trim();
    if (
      !/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
        workspaceId,
      )
    ) {
      setError("Enter a valid workspace UUID.");
      return;
    }

    const cleaned: DevConfig = {
      workspaceId,
      accessToken: config.accessToken.trim(),
    };

    await connectConfiguration(cleaned, true);
  }

  async function handleLoadDevelopmentConfig() {
    setLoading(true);
    setError("");
    setSuccess("");

    try {
      const result = await getDevelopmentConfig();
      const cleaned: DevConfig = {
        workspaceId: result.workspace_uuid,
        accessToken: result.access_token,
      };
      setConfig(cleaned);
      await connectConfiguration(cleaned, true);
    } catch (err) {
      setConfigured(false);
      setError(displayError(err));
    } finally {
      setLoading(false);
    }
  }

  function handleClearConfig() {
    clearDevConfig();

    setConfig({
      workspaceId: "",
      accessToken: "",
    });

    setConfigured(false);
    setShowConfig(true);
    setDocuments([]);
    setTotal(0);
    setPage(0);
    setSelectedFile(null);
    setUploadProgress(0);
    setSemanticQuery("");
    setSemanticResults([]);
    setSemanticSearched(false);
    setSemanticError("");
    setError("");
    setSuccess("Configuration cleared.");
  }

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];

    if (!file) return;
    setSelectedFile(file);
    setError("");
    setSuccess("");

    if (!configured) {
      setError("Configure your workspace and token first.");
      setSelectedFile(null);
      event.target.value = "";
      return;
    }

    const allowedExtensions = [".pdf", ".docx", ".txt"];

    const extension = file.name
      .substring(file.name.lastIndexOf("."))
      .toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setError("Only PDF, DOCX, and TXT files are supported.");
      setSelectedFile(null);
      event.target.value = "";
      return;
    }

    if (file.size === 0) {
      setError("The selected file is empty.");
      setSelectedFile(null);
      event.target.value = "";
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("File size must not exceed 10 MB.");
      setSelectedFile(null);
      event.target.value = "";
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    try {
      await uploadDocument(
        config.workspaceId,
        config.accessToken,
        file,
        setUploadProgress,
      );

      setSuccess(
        `"${file.name}" was stored. Its processing status is shown in the list.`,
      );
      setPage(0);

      await loadDocuments(config, 0);
    } catch (err) {
      setError(displayError(err));
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  }

  async function handleDelete(document: Document) {
    const confirmed = window.confirm(
      `Delete "${document.original_filename}"? This action cannot be undone.`,
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");

    try {
      await deleteDocument(
        config.workspaceId,
        document.id,
        config.accessToken,
      );

      setSuccess(`${document.original_filename} deleted.`);

      const nextPage =
        documents.length === 1 && page > 0
          ? page - 1
          : page;

      setPage(nextPage);

      await loadDocuments(config, nextPage);
    } catch (err) {
      setError(displayError(err));
    }
  }

  function handlePageChange(nextPage: number) {
    if (nextPage < 0 || nextPage >= totalPages) return;

    setPage(nextPage);
    void loadDocuments(config, nextPage);
  }

  const filteredDocuments = useMemo(() => {
    const query = search.toLowerCase().trim();

    if (!query) return documents;

    return documents.filter((document) =>
      document.original_filename.toLowerCase().includes(query),
    );
  }, [documents, search]);

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <main className="min-h-screen bg-gray-50 text-gray-900">
      <div className="mx-auto max-w-7xl space-y-8 p-6 md:p-10">
        {/* Page Header */}
        <header className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-medium text-blue-600">
              NexusAI Workspace
            </p>

            <h1 className="mt-1 text-3xl font-bold tracking-tight">
              Documents
            </h1>

            <p className="mt-2 text-gray-500">
              Upload, manage, and prepare your knowledge for AI processing.
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              onClick={handleLoadDevelopmentConfig}
              disabled={loading}
              className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-2.5 text-sm font-medium text-blue-700 hover:bg-blue-100"
            >
              {loading ? "Preparing..." : "Use local development connection"}
            </button>

            <button
              onClick={() => void loadDocuments(config, page)}
              disabled={loading || !configured}
              className="rounded-lg border bg-white px-4 py-2.5 text-sm font-medium hover:bg-gray-100 disabled:opacity-50"
            >
              {loading ? "Refreshing..." : "Refresh"}
            </button>

            <label
              className={`cursor-pointer rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700 ${
                uploading || !configured
                  ? "pointer-events-none opacity-50"
                  : ""
              }`}
            >
              {uploading ? "Uploading..." : "+ Upload document"}

              <input
                type="file"
                accept=".pdf,.docx,.txt"
                className="hidden"
                onChange={handleUpload}
                disabled={uploading || !configured}
              />
            </label>
          </div>
        </header>

        {/* Error Message */}
        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <strong>Error:</strong> {error}
          </div>
        )}

        {/* Success Message */}
        {success && (
          <div className="rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-700">
            {success}
          </div>
        )}

        <section className="rounded-2xl border bg-white p-5 shadow-sm">
          <div className="mb-4">
            <h2 className="font-semibold">Semantic Search</h2>
            <p className="mt-1 text-sm text-gray-500">
              Find relevant passages in completed documents in this workspace.
            </p>
          </div>

          <form
            className="flex flex-col gap-3 sm:flex-row"
            onSubmit={handleSemanticSearch}
          >
            <label htmlFor="semantic-query" className="sr-only">
              Search document content
            </label>
            <input
              id="semantic-query"
              value={semanticQuery}
              onChange={(event) => {
                setSemanticQuery(event.target.value);
                setSemanticError("");
              }}
              maxLength={8000}
              placeholder="Ask a question or describe what you need..."
              disabled={!configured || semanticLoading}
              className="min-w-0 flex-1 rounded-lg border px-4 py-2.5 text-sm outline-none focus:border-blue-500 disabled:bg-gray-50"
            />
            <button
              type="submit"
              disabled={!configured || semanticLoading}
              className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {semanticLoading ? "Searching..." : "Search knowledge"}
            </button>
          </form>

          {!configured && (
            <p className="mt-3 text-sm text-gray-500">
              Connect a workspace to search its processed documents.
            </p>
          )}
          {semanticError && (
            <p className="mt-3 text-sm text-red-700" role="alert">
              {semanticError}
            </p>
          )}
          {semanticLoading && (
            <p className="mt-4 text-sm text-gray-500" aria-live="polite">
              Searching authorized workspace content...
            </p>
          )}
          {semanticSearched && semanticResults.length === 0 && (
            <p className="mt-4 text-sm text-gray-500" aria-live="polite">
              No matching processed passages were found.
            </p>
          )}
          {semanticResults.length > 0 && (
            <div className="mt-5 space-y-3" aria-live="polite">
              {semanticResults.map((result) => (
                <article
                  key={result.chunk_id}
                  className="rounded-xl border bg-gray-50 p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-medium">{result.document_name}</p>
                    <p className="text-xs text-gray-500">
                      Chunk {result.chunk_index + 1} · Similarity{" "}
                      {result.similarity_score.toFixed(3)}
                    </p>
                  </div>
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-700">
                    {result.content}
                  </p>
                </article>
              ))}
            </div>
          )}
        </section>

        {previewDocument && (
          <section
            className="rounded-2xl border bg-white shadow-sm"
            aria-live="polite"
          >
            <div className="flex items-center justify-between border-b p-5">
              <div>
                <h2 className="font-semibold">Document chunks</h2>
                <p className="mt-1 text-sm text-gray-500">
                  {previewDocument.original_filename}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setPreviewDocument(null)}
                className="text-sm font-medium text-blue-600"
              >
                Close
              </button>
            </div>

            {previewLoading ? (
              <div className="p-8 text-center text-sm text-gray-500">
                Loading chunks...
              </div>
            ) : previewError ? (
              <div className="p-5 text-sm text-red-700">{previewError}</div>
            ) : previewChunks.length === 0 ? (
              <div className="p-8 text-center text-sm text-gray-500">
                This document has no processed chunks.
              </div>
            ) : (
              <div className="max-h-[420px] space-y-3 overflow-y-auto p-5">
                {previewChunks.map((chunk) => (
                  <article
                    key={chunk.id}
                    className="rounded-xl border bg-gray-50 p-4"
                  >
                    <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                      Chunk {chunk.chunk_index + 1}
                    </p>
                    <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-700">
                      {chunk.content}
                    </p>
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        {/* Development Configuration */}
        {developmentConnectionEnabled ? (
          <section className="rounded-2xl border bg-white shadow-sm">
            <div className="flex items-center justify-between border-b p-5">
              <div>
                <h2 className="font-semibold">Development Connection</h2>

                <p className="mt-1 text-sm text-gray-500">
                  Configure API access for document testing.
                </p>
              </div>

              <button
                onClick={() => {
                  if (!showConfig) {
                    setConfigured(false);
                    setSuccess("");
                  }
                  setShowConfig(!showConfig);
                }}
                disabled={loading}
                className="text-sm font-medium text-blue-600"
              >
                {showConfig ? "Hide" : "Configure"}
              </button>
            </div>

            {showConfig && (
              <div className="space-y-4 p-5">
                <div>
                  <label className="mb-1.5 block text-sm font-medium">
                    Workspace UUID
                  </label>

                  <input
                    type="text"
                    value={config.workspaceId}
                    disabled={loading}
                    onChange={(event) => {
                      setConfig((previous) => ({
                        ...previous,
                        workspaceId: event.target.value,
                      }));
                      setConfigured(false);
                      setSuccess("");
                    }}
                    placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                    autoComplete="off"
                    className="w-full rounded-lg border px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium">
                    Access Token
                  </label>

                  <input
                    type="password"
                    value={config.accessToken}
                    disabled={loading}
                    onChange={(event) => {
                      setConfig((previous) => ({
                        ...previous,
                        accessToken: event.target.value,
                      }));
                      setConfigured(false);
                      setSuccess("");
                    }}
                    placeholder="Paste your development Bearer token"
                    autoComplete="off"
                    className="w-full rounded-lg border px-3 py-2.5 font-mono text-xs outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
                </div>

                <div className="flex flex-wrap gap-3">
                  <button
                    onClick={handleSaveConfig}
                    disabled={loading}
                    className="rounded-lg bg-gray-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-gray-800"
                  >
                    {loading ? "Connecting..." : "Save & Connect"}
                  </button>

                  <button
                    onClick={handleClearConfig}
                    disabled={loading}
                    className="rounded-lg border px-4 py-2.5 text-sm font-medium hover:bg-gray-50"
                  >
                    Clear configuration
                  </button>
                </div>

                <p className="text-xs text-amber-700">
                  Development only: the token is stored in sessionStorage only
                  after the backend validates it and the workspace. Never use
                  this token-storage approach for production authentication.
                </p>
              </div>
            )}

            {!showConfig && configured && (
              <div className="flex flex-wrap items-center justify-between gap-3 p-5">
                <div className="flex items-center gap-2 text-sm">
                  <span className="h-2.5 w-2.5 rounded-full bg-green-500" />

                  <span className="font-medium">Connected</span>

                  <span className="text-gray-500">
                    Workspace: {config.workspaceId}
                  </span>
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={() => {
                      setShowConfig(true);
                      setConfigured(false);
                      setSuccess("");
                    }}
                    className="text-sm text-blue-600 hover:underline"
                  >
                    Edit configuration
                  </button>

                  <button
                    onClick={handleClearConfig}
                    className="text-sm text-red-600 hover:underline"
                  >
                    Disconnect
                  </button>
                </div>
              </div>
            )}
          </section>
        ) : (
          <section className="rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-900">
            The development token connection is disabled in production.
            Production login is not yet connected to this page.
          </section>
        )}

        {selectedFile && (
          <section className="rounded-xl border bg-white p-4 text-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="min-w-0 truncate font-medium">
                {selectedFile.name}
              </span>
              <span className="text-gray-500">
                {uploading
                  ? `Uploading ${uploadProgress}%`
                  : formatBytes(selectedFile.size)}
              </span>
            </div>
            {uploading && (
              <div
                className="mt-3 h-2 overflow-hidden rounded-full bg-gray-100"
                role="progressbar"
                aria-label="Upload progress"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={uploadProgress}
              >
                <div
                  className="h-full rounded-full bg-blue-600 transition-all"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            )}
          </section>
        )}

        {/* Statistics */}
        <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <p className="text-sm text-gray-500">Total Documents</p>

            <p className="mt-2 text-3xl font-bold">
              {configured ? total : "—"}
            </p>
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <p className="text-sm text-gray-500">Current Page</p>

            <p className="mt-2 text-3xl font-bold">
              {configured ? page + 1 : "—"}
            </p>
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <p className="text-sm text-gray-500">Supported Formats</p>

            <p className="mt-2 text-lg font-semibold">
              PDF · DOCX · TXT
            </p>
          </div>
        </section>

        {/* Documents Table */}
        <section className="overflow-hidden rounded-2xl border bg-white shadow-sm">
          <div className="flex flex-col gap-4 border-b p-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-lg font-semibold">All Documents</h2>

              <p className="mt-1 text-sm text-gray-500">
                {configured
                  ? `${total} document${total === 1 ? "" : "s"} in this workspace`
                  : "Connect a workspace to view its documents"}
              </p>
            </div>

            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search documents..."
              className="w-full rounded-lg border px-4 py-2.5 text-sm outline-none focus:border-blue-500 sm:max-w-xs"
            />
          </div>

          {/* Loading State */}
          {loading ? (
            <div className="p-16 text-center text-gray-500">
              Loading documents...
            </div>
          ) : !configured ? (
            /* Configuration State */
            <div className="p-16 text-center">
              <div className="text-4xl">📁</div>

              <h3 className="mt-4 font-semibold">
                Connect your workspace
              </h3>

              <p className="mt-2 text-sm text-gray-500">
                Enter your workspace UUID and access token above to load
                documents.
              </p>
            </div>
          ) : filteredDocuments.length === 0 ? (
            /* Empty State */
            <div className="p-16 text-center">
              <div className="text-4xl">📄</div>

              <h3 className="mt-4 font-semibold">
                {search ? "No matching documents" : "No documents yet"}
              </h3>

              <p className="mt-2 text-sm text-gray-500">
                {search
                  ? "Try a different search term."
                  : "Upload your first document to get started."}
              </p>
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[700px] text-left">
                  <thead className="bg-gray-50 text-xs uppercase tracking-wider text-gray-500">
                    <tr>
                      <th className="px-5 py-4 font-medium">
                        Document
                      </th>

                      <th className="px-5 py-4 font-medium">
                        Size
                      </th>

                      <th className="px-5 py-4 font-medium">
                        Status
                      </th>

                      <th className="px-5 py-4 font-medium">
                        Uploaded
                      </th>

                      <th className="px-5 py-4 text-right font-medium">
                        Action
                      </th>
                    </tr>
                  </thead>

                  <tbody className="divide-y">
                    {filteredDocuments.map((document) => (
                      <tr
                        key={document.id}
                        className="transition hover:bg-gray-50"
                      >
                        <td className="px-5 py-4">
                          <div className="flex items-center gap-3">
                            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-xs font-bold text-blue-700">
                              {getFileIcon(document.file_extension)}
                            </div>

                            <div className="min-w-0">
                              <p className="truncate font-medium">
                                {document.original_filename}
                              </p>

                              <p className="mt-1 text-xs text-gray-500">
                                {document.file_extension
                                  .replace(/^\./, "")
                                  .toUpperCase()}{" "}
                                ·{" "}
                                {document.content_type}
                              </p>

                              {document.processing_error && (
                                <p className="mt-1 text-xs text-red-600">
                                  {document.processing_error}
                                </p>
                              )}
                              {document.status.toLowerCase() === "completed" && (
                                <p className="mt-1 text-xs text-gray-500">
                                  {document.chunk_count ?? 0} chunk
                                  {document.chunk_count === 1 ? "" : "s"}
                                </p>
                              )}
                            </div>
                          </div>
                        </td>

                        <td className="px-5 py-4 text-sm text-gray-600">
                          {formatBytes(document.size_bytes)}
                        </td>

                        <td className="px-5 py-4">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${statusStyle(
                              document.status,
                            )}`}
                          >
                            {["uploaded", "queued", "processing"].includes(
                              document.status.toLowerCase(),
                            ) && (
                              <span
                                className="mr-1.5 inline-block h-2 w-2 animate-pulse rounded-full bg-current"
                                aria-hidden="true"
                              />
                            )}
                            {document.status}
                          </span>
                        </td>

                        <td className="px-5 py-4 text-sm text-gray-600">
                          {formatDate(document.created_at)}
                        </td>

                        <td className="px-5 py-4 text-right">
                          {document.status.toLowerCase() === "completed" &&
                            document.chunk_count > 0 && (
                              <button
                                type="button"
                                onClick={() => void handlePreviewChunks(document)}
                                className="mr-2 rounded-lg px-3 py-2 text-sm font-medium text-blue-600 hover:bg-blue-50"
                              >
                                View chunks
                              </button>
                            )}
                          <button
                            onClick={() => void handleDelete(document)}
                            className="rounded-lg px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50"
                          >
                            Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Pagination */}
              <div className="flex flex-col gap-3 border-t p-5 sm:flex-row sm:items-center sm:justify-between">
                <p className="text-sm text-gray-500">
                  Page {page + 1} of {totalPages}
                </p>

                <div className="flex gap-2">
                  <button
                    onClick={() => handlePageChange(page - 1)}
                    disabled={page === 0 || loading}
                    className="rounded-lg border px-4 py-2 text-sm disabled:opacity-40"
                  >
                    Previous
                  </button>

                  <button
                    onClick={() => handlePageChange(page + 1)}
                    disabled={page + 1 >= totalPages || loading}
                    className="rounded-lg border px-4 py-2 text-sm disabled:opacity-40"
                  >
                    Next
                  </button>
                </div>
              </div>
            </>
          )}
        </section>

        {/* Footer */}
        <footer className="text-center text-xs text-gray-400">
          NexusAI Document Management · Backend-connected development interface
        </footer>
      </div>
    </main>
  );
}