"use client";

import { useState } from "react";

type HealthResponse = {
  status: string;
  service: string;
  environment: string;
  version: string;
};

export default function ApiCheckPage() {
  const [data, setData] = useState<HealthResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function checkBackend() {
    setLoading(true);
    setError("");
    setData(null);

    try {
      const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;

      if (!baseUrl) {
        throw new Error("Backend API URL is not configured.");
      }

      const response = await fetch(`${baseUrl}/api/v1/health`);

      if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
      }

      const result: HealthResponse = await response.json();
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen p-10">
      <div className="mx-auto max-w-2xl space-y-6">
        <h1 className="text-3xl font-bold">
          NexusAI Backend Connection
        </h1>

        <p>Test communication between Next.js and FastAPI.</p>

        <button
          onClick={checkBackend}
          disabled={loading}
          className="rounded-lg bg-blue-600 px-5 py-3 text-white disabled:opacity-50"
        >
          {loading ? "Connecting..." : "Test Backend Connection"}
        </button>

        {data && (
          <section className="rounded-lg border p-5">
            <h2 className="mb-3 text-xl font-semibold">
              Backend Response
            </h2>
            <pre className="whitespace-pre-wrap">
              {JSON.stringify(data, null, 2)}
            </pre>
          </section>
        )}

        {error && (
          <p className="rounded-lg border border-red-400 p-4 text-red-600">
            Connection failed: {error}
          </p>
        )}
      </div>
    </main>
  );
}