const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");
const API_REQUEST_TIMEOUT_MS = 30_000;

type ApiErrorResponse = {
  error?: {
    code?: string;
    message?: string;
    request_id?: string;
  };
  detail?: string;
};

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code?: string,
    public requestId?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function getApiUrl(path: string): string {
  return `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
}

function parseApiError(body: string, status: number): ApiError {
  try {
    const data = JSON.parse(body) as ApiErrorResponse;
    return new ApiError(
      data.error?.message ?? data.detail ?? `Request failed (${status})`,
      status,
      data.error?.code,
      data.error?.request_id,
    );
  } catch {
    return new ApiError(`Request failed (${status})`, status);
  }
}

function networkError(url: string, error: unknown): ApiError {
  console.error("NexusAI API request could not reach the server", {
    url,
    error,
  });
  return new ApiError(
    `Could not connect to the NexusAI API at ${API_BASE_URL}. Check that the backend is running and that its CORS origins include this web app.`,
    0,
    "NETWORK_ERROR",
  );
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  accessToken?: string,
): Promise<T> {
  const headers = new Headers(options.headers);

  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  const url = getApiUrl(path);
  const controller = new AbortController();
  let timedOut = false;
  const timeoutId = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, API_REQUEST_TIMEOUT_MS);
  const forwardAbort = () => controller.abort();

  if (options.signal?.aborted) {
    controller.abort();
  } else {
    options.signal?.addEventListener("abort", forwardAbort, { once: true });
  }

  let response: Response;

  try {
    response = await fetch(url, {
      ...options,
      headers,
      signal: controller.signal,
    });
  } catch (error) {
    if (timedOut) {
      throw new ApiError(
        "The API request timed out. Check the backend and try again.",
        0,
        "TIMEOUT",
      );
    }
    if (controller.signal.aborted) {
      throw new ApiError("The API request was cancelled.", 0, "REQUEST_CANCELLED");
    }
    throw networkError(url, error);
  } finally {
    clearTimeout(timeoutId);
    options.signal?.removeEventListener("abort", forwardAbort);
  }

  if (!response.ok) {
    throw parseApiError(await response.text(), response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export function apiUpload<T>(
  path: string,
  file: File,
  accessToken: string,
  onProgress?: (progress: number) => void,
): Promise<T> {
  const url = getApiUrl(path);

  return new Promise<T>((resolve, reject) => {
    const request = new XMLHttpRequest();
    const formData = new FormData();
    formData.append("file", file);

    request.open("POST", url);
    request.timeout = 120_000;
    request.setRequestHeader("Authorization", `Bearer ${accessToken}`);

    request.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable) {
        onProgress?.(Math.round((event.loaded / event.total) * 100));
      }
    });

    request.addEventListener("load", () => {
      if (request.status < 200 || request.status >= 300) {
        reject(parseApiError(request.responseText, request.status));
        return;
      }

      try {
        resolve(JSON.parse(request.responseText) as T);
      } catch {
        reject(
          new ApiError(
            "The API returned an invalid upload response.",
            request.status,
            "INVALID_RESPONSE",
          ),
        );
      }
    });

    request.addEventListener("error", (error) => {
      reject(networkError(url, error));
    });

    request.addEventListener("timeout", () => {
      reject(
        new ApiError(
          "The upload timed out. Check your connection and try again.",
          0,
          "TIMEOUT",
        ),
      );
    });

    request.addEventListener("abort", () => {
      reject(
        new ApiError("The upload was cancelled.", 0, "UPLOAD_CANCELLED"),
      );
    });

    request.send(formData);
  });
}

export interface AuthenticatedUser {
  id: string;
  email: string;
  full_name: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  environment: string;
  version: string;
}

export function getCurrentUser(accessToken: string): Promise<AuthenticatedUser> {
  return apiFetch<AuthenticatedUser>("/api/v1/auth/me", {}, accessToken);
}

export interface DevelopmentConfig {
  workspace_uuid: string;
  access_token: string;
  expires_at: string;
  environment: string;
}

export function getDevelopmentConfig(): Promise<DevelopmentConfig> {
  return apiFetch<DevelopmentConfig>(
    "/api/v1/auth/development/config",
  );
}

export function getApiHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/api/v1/health");
}
