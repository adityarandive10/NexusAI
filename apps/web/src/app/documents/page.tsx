"use client";

import { ChangeEvent, useEffect, useMemo, useState } from "react";
import {
  deleteDocument,
  getDocuments,
  uploadDocument,
  Document,
} from "@/lib/documents";
import {
  clearDevConfig,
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
    case "processed":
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
  switch (extension.toLowerCase()) {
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
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showConfig, setShowConfig] = useState(true);

  async function loadDocuments(
    currentConfig: DevConfig = config,
    currentPage: number = page,
  ) {
    if (!currentConfig.workspaceId || !currentConfig.accessToken) {
      setError("Enter your workspace ID and access token first.");
      return;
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
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load documents.",
      );
    } finally {
      setLoading(false);
    }
  }

  // Restore development configuration from sessionStorage.
  useEffect(() => {
    const stored = getDevConfig();

    if (stored.workspaceId && stored.accessToken) {
      /* eslint-disable react-hooks/set-state-in-effect */
      setConfig(stored);
      setConfigured(true);
      setShowConfig(false);
      /* eslint-enable react-hooks/set-state-in-effect */

      void loadDocuments(stored, 0);
    }
    // This effect intentionally runs once to restore the saved session.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleSaveConfig() {
    if (!config.workspaceId.trim() || !config.accessToken.trim()) {
      setError("Both workspace ID and access token are required.");
      return;
    }

    const cleaned: DevConfig = {
      workspaceId: config.workspaceId.trim(),
      accessToken: config.accessToken.trim(),
    };

    saveDevConfig(cleaned);

    setConfig(cleaned);
    setConfigured(true);
    setShowConfig(false);
    setPage(0);
    setSuccess("Development configuration saved for this session.");
    setError("");

    void loadDocuments(cleaned, 0);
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
    setError("");
    setSuccess("Configuration cleared.");
  }

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!configured) {
      setError("Configure your workspace and token first.");
      event.target.value = "";
      return;
    }

    const allowedExtensions = [".pdf", ".docx", ".txt"];

    const extension = file.name
      .substring(file.name.lastIndexOf("."))
      .toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setError("Only PDF, DOCX, and TXT files are supported.");
      event.target.value = "";
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("File size must not exceed 10 MB.");
      event.target.value = "";
      return;
    }

    setUploading(true);
    setError("");
    setSuccess("");

    try {
      await uploadDocument(
        config.workspaceId,
        config.accessToken,
        file,
      );

      setSuccess(`"${file.name}" uploaded successfully.`);
      setPage(0);

      await loadDocuments(config, 0);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Upload failed.",
      );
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
      setError(
        err instanceof Error
          ? err.message
          : "Delete failed.",
      );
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

        {/* Development Configuration */}
        <section className="rounded-2xl border bg-white shadow-sm">
          <div className="flex items-center justify-between border-b p-5">
            <div>
              <h2 className="font-semibold">Development Connection</h2>

              <p className="mt-1 text-sm text-gray-500">
                Configure API access for document testing.
              </p>
            </div>

            <button
              onClick={() => setShowConfig((previous) => !previous)}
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
                  value={config.workspaceId}
                  onChange={(event) =>
                    setConfig((previous) => ({
                      ...previous,
                      workspaceId: event.target.value,
                    }))
                  }
                  placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                  className="w-full rounded-lg border px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium">
                  Access Token
                </label>

                <textarea
                  value={config.accessToken}
                  onChange={(event) =>
                    setConfig((previous) => ({
                      ...previous,
                      accessToken: event.target.value,
                    }))
                  }
                  rows={3}
                  placeholder="Paste your development Bearer token"
                  className="w-full resize-y rounded-lg border px-3 py-2.5 font-mono text-xs outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              <div className="flex flex-wrap gap-3">
                <button
                  onClick={handleSaveConfig}
                  className="rounded-lg bg-gray-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-gray-800"
                >
                  Save & Connect
                </button>

                <button
                  onClick={handleClearConfig}
                  className="rounded-lg border px-4 py-2.5 text-sm font-medium hover:bg-gray-50"
                >
                  Clear configuration
                </button>
              </div>

              <p className="text-xs text-amber-700">
                Development only: the token is stored in sessionStorage
                and disappears when the browser session ends. Never use
                this token-storage approach for production authentication.
              </p>
            </div>
          )}

          {!showConfig && configured && (
            <div className="flex flex-wrap items-center justify-between gap-3 p-5">
              <div className="flex items-center gap-2 text-sm">
                <span className="h-2.5 w-2.5 rounded-full bg-green-500" />

                <span className="font-medium">Configured</span>

                <span className="text-gray-500">
                  Workspace: {config.workspaceId}
                </span>
              </div>

              <div className="flex gap-3">
                <button
                  onClick={() => setShowConfig(true)}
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

        {/* Statistics */}
        <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <p className="text-sm text-gray-500">Total Documents</p>

            <p className="mt-2 text-3xl font-bold">{total}</p>
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <p className="text-sm text-gray-500">Current Page</p>

            <p className="mt-2 text-3xl font-bold">
              {configured ? page + 1 : 0}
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
                {total} document{total === 1 ? "" : "s"} in this workspace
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
                                {document.file_extension.toUpperCase()} ·{" "}
                                {document.content_type}
                              </p>

                              {document.processing_error && (
                                <p className="mt-1 text-xs text-red-600">
                                  {document.processing_error}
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
                            {document.status}
                          </span>
                        </td>

                        <td className="px-5 py-4 text-sm text-gray-600">
                          {formatDate(document.created_at)}
                        </td>

                        <td className="px-5 py-4 text-right">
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