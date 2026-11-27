"use client";

export type DevConfig = {
  workspaceId: string;
  accessToken: string;
};

const STORAGE_KEY = "nexusai-dev-config";
export const developmentConnectionEnabled =
  process.env.NODE_ENV === "development";

export function getDevConfig(): DevConfig {
  if (typeof window === "undefined" || !developmentConnectionEnabled) {
    return { workspaceId: "", accessToken: "" };
  }

  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);

    if (!raw) {
      return { workspaceId: "", accessToken: "" };
    }

    const parsed: unknown = JSON.parse(raw);
    if (
      typeof parsed !== "object" ||
      parsed === null ||
      !("workspaceId" in parsed) ||
      !("accessToken" in parsed) ||
      typeof parsed.workspaceId !== "string" ||
      typeof parsed.accessToken !== "string"
    ) {
      return { workspaceId: "", accessToken: "" };
    }

    return {
      workspaceId: parsed.workspaceId,
      accessToken: parsed.accessToken,
    };
  } catch {
    return { workspaceId: "", accessToken: "" };
  }
}

export function saveDevConfig(config: DevConfig): void {
  if (!developmentConnectionEnabled) {
    throw new Error("Development connection is disabled outside development.");
  }
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(config));
}

export function clearDevConfig(): void {
  if (developmentConnectionEnabled && typeof window !== "undefined") {
    sessionStorage.removeItem(STORAGE_KEY);
  }
}