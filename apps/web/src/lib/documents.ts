import { apiFetch } from "./api";

export type DocumentStatus = string;

export interface Document {
  id: string;
  organization_id: string;
  workspace_id: string;
  uploaded_by: string;
  original_filename: string;
  file_extension: string;
  content_type: string;
  size_bytes: number;
  status: DocumentStatus;
  processing_error: string | null;
  created_at: string;
  updated_at: string;
  processed_at: string | null;
}

export interface DocumentListResponse {
  items: Document[];
  total: number;
}

const DOCUMENTS_BASE = "/api/v1/workspaces";

export async function getDocuments(
  workspaceId: string,
  accessToken: string,
  limit = 50,
  offset = 0,
): Promise<DocumentListResponse> {
  return apiFetch<DocumentListResponse>(
    `${DOCUMENTS_BASE}/${workspaceId}/documents?limit=${limit}&offset=${offset}`,
    {},
    accessToken,
  );
}

export async function uploadDocument(
  workspaceId: string,
  accessToken: string,
  file: File,
): Promise<Document> {
  const formData = new FormData();
  formData.append("file", file);

  return apiFetch<Document>(
    `${DOCUMENTS_BASE}/${workspaceId}/documents`,
    {
      method: "POST",
      body: formData,
    },
    accessToken,
  );
}

export async function getDocument(
  workspaceId: string,
  documentId: string,
  accessToken: string,
): Promise<Document> {
  return apiFetch<Document>(
    `${DOCUMENTS_BASE}/${workspaceId}/documents/${documentId}`,
    {},
    accessToken,
  );
}

export async function deleteDocument(
  workspaceId: string,
  documentId: string,
  accessToken: string,
): Promise<void> {
  return apiFetch<void>(
    `${DOCUMENTS_BASE}/${workspaceId}/documents/${documentId}`,
    {
      method: "DELETE",
    },
    accessToken,
  );
}