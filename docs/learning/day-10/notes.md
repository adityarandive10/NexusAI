# Day 10 — RAG Pipeline Orchestration

## Overview

Day 10 focused on integrating the existing NexusAI retrieval, context assembly, LLM generation, conversation memory, and citation validation components into a single RAG pipeline.

The objective was to build a maintainable, dependency-injected orchestration layer with explicit contracts, predictable error handling, and comprehensive tests.

## 1. Architecture Inspection

Before implementation, the existing components and their interfaces were inspected.

Key components:

- Search service: retrieves semantically relevant document chunks.
- Embedding service: generates query embeddings.
- Conversation memory: loads recent conversation messages.
- Context assembler: prepares retrieved chunks for the LLM.
- Generation service: generates an answer using the assembled context.
- Citation validator: checks whether answer citation IDs exist in the retrieved context.

The implementation follows the existing project conventions, including Pydantic v2 schemas, SQLAlchemy sessions, asynchronous service interfaces, and dependency injection.

## 2. Pipeline Schemas and Contracts

Implemented `app/modules/rag/pipeline_schemas.py`.

### RAGPipelineRequest

Defines the input contract for the pipeline:

- question
- organization_id
- workspace_id
- optional conversation_id
- top_k
- min_similarity

The request validates and normalizes the question, enforces retrieval parameter constraints, and is immutable after creation.

### RAGPipelineResult

Defines the pipeline output:

- answer
- sources
- citation_ids
- cited_sources
- invalid_citation_ids
- retrieval_count
- history_messages_used
- citations_valid
- has_citations
- is_fully_cited

These fields make retrieval and citation outcomes explicit to downstream consumers.

## 3. Core RAG Orchestrator

Implemented `app/modules/rag/orchestrator.py`.

The `RAGOrchestrator` coordinates the pipeline through injected dependencies.

### Pipeline execution flow

1. Receive and validate the pipeline request.
2. Load conversation history when a conversation ID is supplied.
3. Perform workspace-scoped semantic search.
4. Assemble the retrieved chunks into bounded context.
5. Generate an answer using the question, context, and conversation history.
6. Validate citation IDs against the assembled context.
7. Construct and return the pipeline result.

The orchestrator keeps coordination separate from the responsibilities of individual services.

### Tenant isolation

Retrieval receives both organization and workspace identifiers. The search service applies these filters to document retrieval, preventing results from unrelated tenants or workspaces from entering the pipeline.

## 4. Citation Validation and Reliability

The citation validator extracts citation identifiers from the generated answer and compares them with the identifiers available in the assembled context.

It reports:

- Extracted citation IDs
- Valid cited sources
- Invalid citation IDs
- Whether citations are valid
- Whether the answer has citations
- Whether all extracted citation IDs are valid and at least one citation exists

Important distinction: `is_fully_cited` verifies citation identifier validity and presence. It does not prove that every factual claim is semantically supported by its cited source.

## 5. Conversation Memory

Conversation memory loads recent messages using conversation, organization, and workspace scope.

The service applies message-count and token-budget limits before including history in generation.

Conversation history provides conversational continuity. Retrieved document context remains the factual evidence used for answering questions.

## 6. Error Handling

Pipeline errors are represented through dedicated exception types:

- `RAGPipelineError`
- `RAGRetrievalError`
- `RAGMemoryError`
- `RAGPipelineGenerationError`
- `RAGPipelineCitationError`

The orchestrator translates failures from individual pipeline stages into explicit pipeline-level errors.

This keeps error handling predictable and separates retrieval, memory, generation, and citation failures.

## 7. Testing and Edge Cases

Testing covered schemas, service behavior, orchestration, generation, context assembly, citation validation, and search behavior.

Important scenarios include:

- Empty retrieval results
- Missing conversation IDs
- Invalid citation IDs
- Memory failures
- Retrieval failures
- Generation failures
- Citation validation failures
- Query normalization
- Tenant and workspace filtering
- Minimum similarity filtering
- Non-finite search distances
- Conversation history in generation prompts
- Context size and source limits

### Final validation results

| Validation | Result |
|---|---|
| Ruff lint | Passed |
| Ruff formatting check | Passed |
| Python compilation | Passed |
| Full test suite | Passed |
| Tests passed | 212 |
| Tests skipped | 2 |
| Tests failed | 0 |

The pytest-asyncio fixture loop scope warning remains non-fatal and can be addressed through explicit test configuration.

## 8. Key Engineering Lessons

- Inspect existing service contracts before integrating components.
- Use dependency injection to keep orchestration testable.
- Keep pipeline input and output contracts explicit.
- Enforce tenant boundaries at the retrieval layer.
- Keep conversational history distinct from retrieved factual evidence.
- Bound context and conversation history to control model input size.
- Validate citation identifiers rather than trusting generated references.
- Test failure paths as well as successful execution paths.
- Distinguish citation identifier validity from semantic claim verification.

## Day 10 Outcome

The NexusAI RAG pipeline orchestration milestone is implemented and validated.

The system now has a coordinated flow connecting semantic retrieval, context assembly, conversation memory, LLM generation, and citation validation through a single orchestrator.

This provides a foundation for subsequent API integration, evaluation, observability, and reliability improvements.
