"use client";

export type DevConfig = {
  workspaceId: string;
  accessToken: string;
};

const STORAGE_KEY = "nexusai-dev-config";

export function getDevConfig(): DevConfig {
  if (typeof window === "undefined") {
    return { workspaceId: "", accessToken: "" };
  }

  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);

    if (!raw) {
      return { workspaceId: "", accessToken: "" };
    }

    return JSON.parse(raw) as DevConfig;
  } catch {
    return { workspaceId: "", accessToken: "" };
  }
}

export function saveDevConfig(config: DevConfig): void {
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(config));
}

export function clearDevConfig(): void {
  sessionStorage.removeItem(STORAGE_KEY);
}