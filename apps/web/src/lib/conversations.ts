
import { apiFetch } from "./api";

export interface Conversation {
  id: string;
  organization_id: string;
  workspace_id: string;
  created_by: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationListResponse {
  items: Conversation[];
  total: number;
}

export interface Message {
  id: string;
  organization_id: string;
  workspace_id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  sequence_number: number;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface MessageListResponse {
  items: Message[];
  total: number;
}

export interface CitationSource {
  citation_id: string;
  chunk_id: string;
  document_id: string;
  document_name: string;
  chunk_index: number;
  similarity_score: number;
}

export interface CitationMetadata {
  citation_ids: string[];
  cited_sources: CitationSource[];
  invalid_citation_ids: string[];
  citations_valid: boolean;
  has_citations: boolean;
  is_fully_cited: boolean;
}

export interface SendMessageResponse {
  user_message: Message;
  assistant_message: Message;
  citations: CitationMetadata;
  retrieval_count: number;
  history_messages_used: number;
}

const conversationPath = (workspaceId: string) =>
  `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/conversations`;

export function listConversations(
  workspaceId: string,
  accessToken: string,
): Promise<ConversationListResponse> {
  return apiFetch<ConversationListResponse>(
    `${conversationPath(workspaceId)}?limit=50&offset=0`,
    {},
    accessToken,
  );
}

export function createConversation(
  workspaceId: string,
  accessToken: string,
  title = "New conversation",
): Promise<Conversation> {
  return apiFetch<Conversation>(
    conversationPath(workspaceId),
    {
      method: "POST",
      body: JSON.stringify({ title }),
    },
    accessToken,
  );
}

export function getConversationMessages(
  workspaceId: string,
  conversationId: string,
  accessToken: string,
): Promise<MessageListResponse> {
  return apiFetch<MessageListResponse>(
    `${conversationPath(workspaceId)}/${encodeURIComponent(conversationId)}/messages?limit=100&offset=0`,
    {},
    accessToken,
  );
}

export function sendConversationMessage(
  workspaceId: string,
  conversationId: string,
  accessToken: string,
  content: string,
): Promise<SendMessageResponse> {
  return apiFetch<SendMessageResponse>(
    `${conversationPath(workspaceId)}/${encodeURIComponent(conversationId)}/messages`,
    {
      method: "POST",
      body: JSON.stringify({
        content,
        top_k: 5,
      }),
    },
    accessToken,
  );
}
