# 🚀 NexusAI
### Intelligent Enterprise Knowledge, AI Assistant & Workflow Automation Platform

**Transform scattered enterprise data into actionable intelligence.**

NexusAI is an AI-powered enterprise platform designed to centralize organizational knowledge, enable intelligent document retrieval, automate business workflows, and provide secure AI assistance.

It combines Retrieval-Augmented Generation (RAG), AI agents, workflow orchestration, and enterprise-grade access control into one unified platform.

> **Project Status:** Initial Development  
> **Architecture:** Python-first Modular Monolith  
> **Primary Focus:** Applied AI, Backend Engineering, Enterprise RAG & Agentic AI

---

## 📖 Overview

Modern organizations store valuable information across PDFs, Word documents, spreadsheets, databases, and internal knowledge systems.

Finding relevant information, understanding documents, generating reports, and executing repetitive tasks often requires significant manual effort.

Generic AI assistants cannot reliably solve these problems because they lack access to private organizational knowledge, structured permissions, and business-specific workflows.

**NexusAI addresses this problem.**

It provides a centralized enterprise environment where users can:

- Upload and manage organizational documents.
- Ask questions and receive context-aware, source-cited answers.
- Search enterprise knowledge using hybrid retrieval.
- Build and execute intelligent AI agents.
- Automate multi-step business workflows.
- Review AI-generated insights and reports.
- Manage users, workspaces, permissions, and audit records.

---

## 🎯 Core Objectives

1. Centralize organizational knowledge.
2. Make enterprise information searchable through natural language.
3. Provide accurate, source-grounded AI responses.
4. Automate repetitive knowledge-intensive tasks.
5. Introduce human approval into sensitive AI workflows.
6. Maintain secure, tenant-aware access to organizational data.
7. Build a scalable foundation for enterprise AI applications.

---

## 🏗️ System Architecture

NexusAI follows a **Python-first modular monolith architecture** with independently running API and background-worker processes.

This approach keeps the initial system manageable while preserving clear module boundaries and the ability to scale individual runtime processes when necessary.

```text
                   Employee / Manager / Admin
                              |
                              ▼
                    Next.js Web Application
                              |
                              ▼
                       FastAPI Backend
                              |
             ┌────────────────┼────────────────┐
             │                │                │
             ▼                ▼                ▼
       Knowledge Hub     AI Assistant      Agent Studio
             │                │                │
             ▼                ▼                ▼
       Document          RAG Pipeline      Agent Execution
       Management        Retrieval         Tool Execution
             │                │                │
             └────────────────┼────────────────┘
                              |
                              ▼
                     Workflow Engine
                         LangGraph
                              |
                              ▼
                   Background Job Processing
                        Procrastinate
                              |
              ┌───────────────┴──────────────┐
              ▼                              ▼
        PostgreSQL                       Object Storage
        + pgvector                       Cloudflare R2
              |
              ▼
       Hybrid Search, Metadata,
       Conversations & Audit Data
```

### Architectural Principles

- Modular monolith before microservices.
- PostgreSQL as the primary source of truth.
- Tenant isolation through application authorization and PostgreSQL Row-Level Security.
- Background processing for long-running operations.
- Object storage for uploaded files.
- Human approval for sensitive workflow actions.
- Observable and testable AI pipelines.
- Secure handling of private enterprise information.

---

## 🧩 Core Modules

NexusAI is organized into ten major product modules.

| # | Module | Purpose |
|---|---|---|
| 1 | Authentication & Workspace Management | Identity, organizations, memberships and permissions |
| 2 | Knowledge Hub | Document upload, versioning and knowledge management |
| 3 | Enterprise AI Assistant | Context-aware conversations and cited answers |
| 4 | Agent Studio | Configure and execute intelligent AI agents |
| 5 | Workflow Automation | Orchestrate multi-step workflows and approvals |
| 6 | Business Intelligence | Reports, analytics and business insights |
| 7 | Data Engineering Pipeline | Document ingestion, extraction, chunking and indexing |
| 8 | Scheduling & Notifications | Scheduled jobs and workflow notifications |
| 9 | Administration & Security | RBAC, tenant isolation and audit management |
| 10 | Monitoring & Observability | Logs, traces, errors and AI evaluation |

---

## 🧠 AI & RAG Architecture

The Enterprise AI Assistant is designed around a Retrieval-Augmented Generation pipeline.

### Document Ingestion Pipeline

```text
Document Upload
      |
      ▼
File Validation
      |
      ▼
Text Extraction
      |
      ▼
Document Normalization
      |
      ▼
Text Chunking
      |
      ▼
Embedding Generation
      |
      ▼
PostgreSQL + pgvector
      |
      ▼
Search Index Ready
```

### Question Answering Pipeline

```text
User Question
      |
      ▼
Query Processing
      |
      ▼
Hybrid Retrieval
(Vector + Full-Text Search)
      |
      ▼
Reciprocal Rank Fusion
      |
      ▼
Relevant Context Selection
      |
      ▼
LLM Generation
      |
      ▼
Answer + Source Citations
```

### Planned RAG Capabilities

- Document-aware question answering.
- Semantic vector search.
- Full-text keyword search.
- Hybrid retrieval using Reciprocal Rank Fusion.
- Metadata-based filtering.
- Source-level citations.
- Document version tracking.
- Retrieval and generation evaluation.

---

## 🤖 Agentic AI & Workflow Automation

NexusAI is designed to move beyond simple question-answering systems.

The Agent Studio will provide a foundation for configuring agents that can interact with approved tools and perform structured tasks.

### Planned Agent Capabilities

- Tool-enabled AI agents.
- Structured inputs and outputs.
- Configurable agent instructions.
- Agent execution tracking.
- Permission-controlled tool access.
- Execution history and error handling.

### Workflow Orchestration

LangGraph will be used for stateful, multi-step workflows.

Planned capabilities include:

- Multi-step task execution.
- Conditional workflow branching.
- Persistent execution state.
- Human-in-the-loop approvals.
- Retry and failure handling.
- Workflow execution history.

**Important:** Write-capable or sensitive actions will require appropriate authorization and approval.

---

## 🛠️ Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| Next.js | Web application framework |
| React | UI development |
| TypeScript | Type safety |
| Tailwind CSS | Styling |
| shadcn/ui | UI components |

### Backend

| Technology | Purpose |
|---|---|
| Python | Primary backend language |
| FastAPI | REST API framework |
| Pydantic | Data validation |
| SQLAlchemy 2 | ORM |
| Alembic | Database migrations |

### AI & Machine Learning

| Technology | Purpose |
|---|---|
| OpenAI API | LLM and embedding integration |
| LangChain | Selective AI integrations |
| LangGraph | Stateful agent and workflow orchestration |
| RAG | Enterprise knowledge retrieval |
| pgvector | Vector similarity search |

### Database & Storage

| Technology | Purpose |
|---|---|
| PostgreSQL | Primary relational database |
| pgvector | Vector storage and similarity search |
| Cloudflare R2 | Document and object storage |
| Procrastinate | Background job processing |

### Infrastructure & Observability

| Technology | Purpose |
|---|---|
| Docker | Containerization |
| Docker Compose | Local environment orchestration |
| GitHub Actions | CI/CD |
| Sentry | Error monitoring |
| Langfuse | LLM observability and tracing |

---

## 🔐 Security & Enterprise Design

Security is a foundational part of NexusAI rather than an afterthought.

The backend now has a provider-agnostic OIDC/JWT authentication foundation.
No identity provider is selected. Protected endpoints require an issuer,
audience, and JWKS URI configured together; until configured, they fail closed.
`GET /api/v1/auth/me` returns the provisioned internal user for a valid bearer
token. External identities resolve only by issuer and subject. Users must be
provisioned and identities linked by a trusted administrative process; matching
email addresses never link accounts automatically.

Organization and workspace authorization dependencies check active
memberships and the existing role values (`owner`, `admin`, `member` and
`admin`, `editor`, `viewer`). They must be added to protected business routes
as those routes are introduced. Database Row-Level Security, provider-specific
login/callback flows, and account provisioning remain future work.

Configure OIDC settings in `apps/api/.env` using the placeholders documented
in `apps/api/.env.example`. Tokens and signing keys are never logged.

Further planned security capabilities include:

1. PostgreSQL Row-Level Security.
2. Secure document access.
3. Audit logging.
4. Controlled AI tool execution.
5. Human approval for sensitive operations.
6. Protection against prompt injection and untrusted document instructions.

---

## 📁 Project Structure

The repository follows a monorepo structure.

```text
NexusAI/
│
├── apps/
│   ├── web/                     # Next.js frontend
│   │   └── src/
│   │       ├── app/
│   │       ├── components/
│   │       ├── features/
│   │       ├── hooks/
│   │       └── lib/
│   │
│   └── api/                     # FastAPI backend
│       ├── app/
│       │   ├── core/
│       │   ├── modules/
│       │   ├── providers/
│       │   └── jobs/
│       ├── migrations/
│       ├── tests/
│       └── evals/
│
├── packages/
│   └── api-client/              # Generated TypeScript API client
│
├── docs/
│   ├── architecture/
│   ├── database/
│   ├── specifications/
│   ├── adr/
│   └── runbooks/
│
├── infrastructure/
│   ├── postgres/
│   ├── docker/
│   └── scripts/
│
├── tests/
│   └── e2e/
│
├── .github/
│   └── workflows/
│
├── docker-compose.yml
├── pnpm-workspace.yaml
├── package.json
├── .gitignore
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

The following tools will be required for local development:

| Tool | Purpose |
|---|---|
| Git | Version control |
| Python | Backend development |
| uv | Python dependency management |
| Node.js | Frontend development |
| pnpm | JavaScript package management |
| Docker Desktop | Container runtime |
| Docker Compose | Local service orchestration |

### Clone the Repository

```bash
git clone https://github.com/adityarandive10/NexusAI.git

cd NexusAI
```

### Development Setup

The current Docker Compose setup provides:

- PostgreSQL with pgvector.
- MinIO for S3-compatible local object storage.

The web app, API, and worker are not part of Compose yet and must be run
separately. Start the local data services with:

```bash
docker compose up -d
```

Compose binds service ports to localhost and uses development-only defaults.
Optional overrides can be set in a root `.env` based on `.env.example`. The API
database URL example is in `apps/api/.env.example`; do not overwrite an
existing local `.env` when configuring either file.
See [apps/api/README.md](apps/api/README.md) for backend background-job setup
and worker commands.

---

## 🧪 Testing & AI Evaluation

NexusAI will use multiple testing layers:

| Testing Layer | Objective |
|---|---|
| Unit Testing | Validate individual functions and modules |
| Integration Testing | Validate API, database and provider interactions |
| Security Testing | Verify authorization and tenant isolation |
| End-to-End Testing | Validate complete user workflows |
| Retrieval Evaluation | Measure retrieval relevance |
| Generation Evaluation | Measure answer quality and groundedness |

AI evaluation will be treated as an ongoing engineering process, not a one-time activity.

---

## 📈 Development Roadmap

| Phase | Milestone | Status |
|---|---|---|
| 1 | Requirements and architecture | In Progress |
| 2 | Repository and development environment | In Progress |
| 3 | Authentication and workspace management | Planned |
| 4 | Knowledge Hub and document ingestion | Planned |
| 5 | Enterprise RAG Assistant | Planned |
| 6 | Agent Studio | Planned |
| 7 | Workflow Automation | Planned |
| 8 | Analytics and reporting | Planned |
| 9 | Security hardening and evaluation | Planned |
| 10 | Deployment and production readiness | Planned |

---

## 🎯 Long-Term Vision

The long-term goal of NexusAI is to create a unified enterprise intelligence platform that connects organizational knowledge, AI reasoning, and business workflows.

Rather than building another generic chatbot, NexusAI aims to provide a secure and extensible foundation for organizations to:

- Understand their internal data.
- Make information accessible.
- Automate knowledge-intensive operations.
- Build intelligent AI-powered workflows.
- Maintain governance and control over AI execution.

---

## 👨‍💻 Development

NexusAI is being developed as an engineering-focused project with an emphasis on:

- Clean architecture.
- Maintainable backend systems.
- Database design and optimization.
- Applied AI and RAG.
- Agentic workflows.
- Security and multi-tenancy.
- Testing, observability and deployment.
- yaar, ye kya ho raha hai.
---

## 📜 License

is there the place 
---

**NexusAI — Connecting Enterprise Knowledge with Intelligent Action.**