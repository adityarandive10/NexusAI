import { apiFetch, apiUpload } from "./api";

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
  chunk_count: number;
}

export interface DocumentChunk {
  id: string;
  document_id: string;
  chunk_index: number;
  content: string;
  created_at: string;
}

export interface DocumentChunkListResponse {
  items: DocumentChunk[];
  total: number;
}

export interface DocumentListResponse {
  items: Document[];
  total: number;
}

export interface SemanticSearchRequest {
  query: string;
  top_k?: number;
  min_similarity?: number;
}

export interface SemanticSearchResult {
  chunk_id: string;
  document_id: string;
  document_name: string;
  chunk_index: number;
  content: string;
  similarity_score: number;
  cosine_distance: number;
  created_at: string;
}

export interface SemanticSearchResponse {
  query: string;
  results: SemanticSearchResult[];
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
  onProgress?: (progress: number) => void,
): Promise<Document> {
  return apiUpload<Document>(
    `${DOCUMENTS_BASE}/${workspaceId}/documents`,
    file,
    accessToken,
    onProgress,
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

export async function getDocumentChunks(
  workspaceId: string,
  documentId: string,
  accessToken: string,
  limit = 50,
  offset = 0,
): Promise<DocumentChunkListResponse> {
  return apiFetch<DocumentChunkListResponse>(
    `${DOCUMENTS_BASE}/${workspaceId}/documents/${documentId}/chunks?limit=${limit}&offset=${offset}`,
    {},
    accessToken,
  );
}

export async function searchWorkspace(
  workspaceId: string,
  accessToken: string,
  request: SemanticSearchRequest,
): Promise<SemanticSearchResponse> {
  return apiFetch<SemanticSearchResponse>(
    `${DOCUMENTS_BASE}/${workspaceId}/search`,
    {
      method: "POST",
      body: JSON.stringify(request),
    },
    accessToken,
  );
}