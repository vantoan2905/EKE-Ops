# EKE Ops

**Enterprise Knowledge EvalOps** is a planned platform for building, securing, and evaluating AI assistants over enterprise documents. The goal is to compare retrieval and agent approaches while enforcing access rules wherever knowledge is read or exposed.

> **Project status:** Phase 1 in progress. The API supports demo-only identity and permission-aware document reads with audit records. A standalone UI demo is available; production authentication, retrieval, evaluation, and a backend-connected dashboard are still planned.

## What the project aims to do

- [ ] Ingest and version enterprise documents with tenant, owner, and classification metadata.
- [ ] Answer questions using authorized evidence from dense, hybrid, and eventually graph retrieval.
- [ ] Expose knowledge tools through MCP and orchestrate them with an agent that cites its sources.
- [ ] Run repeatable evaluations of retrieval quality, answer quality, latency, and cost.
- [ ] Record traces and audit events without exposing restricted content to unauthorized users.

## Current repository

```text
.
├── backend/              # Independent Python API, migrations, fixtures and tests
│   ├── src/eke_ops/      # API, identity, modules and infrastructure
│   ├── migrations/       # Alembic migrations
│   ├── mock_data/        # Development fixtures
│   ├── tests/            # Backend tests
│   ├── pyproject.toml    # Python dependencies
│   ├── Dockerfile        # Independently buildable API image
│   └── .env.example      # Backend settings
├── frontend/             # Independent React UI and Docker image
│   ├── src/
│   └── .env.example      # Frontend settings
├── compose.yaml          # Optional local orchestration
├── architecture.md       # Architecture and system flows
└── docs/                 # Decisions and UI screenshots
```

Both projects can be built and deployed separately. See the [backend README](backend/README.md) and [frontend README](frontend/README.md) for their own environment files, build commands and deployment instructions. Cross-origin browser access is supported through the backend's `CORS_ALLOWED_ORIGINS` setting; alternatively, route `/api` through a same-origin frontend proxy.

## View the UI demo

**Sign in**

![Demo sign-in screen](docs/images/ui-login.png)

**Knowledge assistant**

![Demo knowledge assistant](docs/images/ui-chat.png)

**Manager dashboard**

![Demo manager dashboard with sample data](docs/images/ui-dashboard.png)

The frontend is a standalone React demo. To run it locally, install Node.js 20.19+ or 22.12+ and npm, then run:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173), or the address printed by Vite. Register a demo account with an email, then choose a display name and role. You can explore the chat, role-based sample dashboard, and work management views, including sample approval requests.

The UI uses the backend for registration, login, session validation and logout. Start the API separately when running Vite; its development proxy forwards `/api` to `VITE_API_PROXY_TARGET` in `frontend/.env`. Accounts created by the earlier browser-only demo must be registered again. Chat, dashboards and work management still use fictional browser-local data; document management is a placeholder. See the [frontend README](frontend/README.md) for details and test commands.

The **OCR workspace** in the top navigation provides side-by-side document preview and editable Markdown. It accepts local PDF, PNG, JPEG and WebP files up to 25 MB; you can copy or export text entered in the editor. Files remain in the browser. OCR extraction is not connected yet.

## Run the full stack with Docker Compose

With Docker and the Compose plugin installed, run from the repository root:

```bash
cp .env.example .env
docker compose up --build -d
```

Skip `cp` if you already have an `.env` file you want to keep. The file contains the host bind address and ports (`BIND_ADDRESS`, `API_PORT`, `FRONTEND_PORT`, `POSTGRES_PORT`), database names and credentials, the local and container database URLs, frontend proxy addresses, JWT secret and demo settings. `.env` is not committed; `.env.example` documents local defaults.

`COMPOSE_DATABASE_URL` is for the API container, which reaches PostgreSQL through the Compose network. Keep it aligned with `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD`, and URL-encode credentials if needed. `VITE_API_BASE_URL` selects the browser API URL at frontend build time; `API_UPSTREAM` is the API service address used by Nginx in Compose. Independent backend and frontend processes read their own `.env` files. If ports or database credentials change, update the corresponding URLs and `DEMO_RESET_URL` too. Changing PostgreSQL credentials in `.env` does not change credentials already stored in an existing PostgreSQL volume.

Open the UI at [http://127.0.0.1:5173](http://127.0.0.1:5173) and the API documentation at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Compose starts PostgreSQL and applies migrations before starting the API. The development database is `eke_ops_dev`, with application tables in schema `eke_dev`. PostgreSQL is exposed on localhost port 5433 by default; set `POSTGRES_PORT` to change it. Data persists in the `postgres_data` volume. To stop the services, run `docker compose down`.

On the first start with an existing Compose volume, the initialization service copies the previous `eke_ops` database into `eke_ops_dev` before migrations rename its schema. The old database is kept as a snapshot and is not synchronized afterward. Stop clients that write to the old database during the transition. Existing `eke_ops_dev` databases are never replaced. For local API commands outside Compose, configure `backend/.env` to use `eke_ops_dev` on port 5433.

The UI uses the API for authentication. To load the document fixtures for the API, run:

```bash
docker compose exec -T api python mock_data/seed.py | docker compose exec -T postgres psql -X -v ON_ERROR_STOP=1 -U eke_ops -d eke_ops_dev
```

Login accounts are stored in `eke_dev.accounts`, and their sessions are stored in `eke_dev.account_sessions`. The `accounts.user_id` column links an account to a row in `eke_dev.users`, which contains the organization, role, departments and projects used by document authorization.

## Demo login API

With demo authentication enabled, `POST /auth/register` accepts `email`, `password` (at least eight characters), and `display_name`. `POST /auth/login` accepts the email and password and returns an eight-hour signed JWT bearer token. Use it with `GET /auth/me`; `POST /auth/logout` revokes it. These endpoints are available in Swagger. Emails are normalized, passwords are stored as salted PBKDF2 hashes, and session identifiers are stored as hashes in PostgreSQL. Existing opaque tokens are no longer accepted.

API endpoints require a valid JWT by default. Mark exceptions with `@public`, placed below the FastAPI route decorator:

```python
from eke_ops.infrastructure.auth.guard import public

@app.get("/example")
@public
def example():
    return {"message": "public"}
```

Registration, login and health are public; Swagger is available at `/docs`. Set `JWT_SECRET_KEY` to at least 32 bytes and keep it private. Compose provides a local demo default; replace it outside local development. This demo has no email verification or production identity provider. Compose enables demo authentication; outside Compose set `ENABLE_DEMO_AUTH=true` explicitly. Do not use real credentials.

### Demo password reset

The **Forgot password?** page requests a reset link from the API. With the account registered, find the local-only link in `docker compose logs api`, then open it in the browser and choose a new password. The link expires after 15 minutes, can be used once, and invalidates existing login sessions after the password changes. The same response is shown whether or not the email is registered.

Compose enables this demo feature with `ENABLE_DEMO_PASSWORD_RESET=true`; it is disabled by default outside Compose. `DEMO_RESET_URL` controls the browser URL in the link. The link is a credential and appears in the API logs: use this mechanism only with local demo accounts and do not expose the logs. No email is sent.

## Run the API locally

Start PostgreSQL using the root Compose setup or use an existing PostgreSQL server. Then configure and run the backend independently:

```bash
cd backend
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn eke_ops.api.app:app --reload
```

Use a `DATABASE_URL` reachable from the backend process. The API health endpoint is at http://127.0.0.1:8000/health and Swagger is at http://127.0.0.1:8000/docs. For independent container deployment and cross-origin access, see [backend/README.md](backend/README.md).

### Try Phase 1 document access

Register an account and load the demo fixture. An operator must link the account to an existing demo user in the database; self-registration cannot choose a document identity. For example, in a local database:

```sql
UPDATE eke_dev.accounts SET user_id = 'user-fin' WHERE email = 'demo@example.com';
```

Log in with that account and supply its JWT as `Authorization: Bearer <token>` when calling `/documents`. The server resolves the linked user and applies document policy; an account without a linked identity receives 403. Each document read decision is saved in `eke_dev.audit_events`. The old `X-Demo-User` header is ignored. Production OIDC authentication is not implemented.

`DATABASE_URL` uses SQLAlchemy's `postgresql+psycopg://` form. To load the synthetic demo fixture into the migrated database, use a libpq URL for `psql`:

```bash
export PSQL_DATABASE_URL=postgresql://eke_ops:eke_ops@localhost:5433/eke_ops_dev
uv run --directory backend python mock_data/seed.py | psql -X -v ON_ERROR_STOP=1 "$PSQL_DATABASE_URL"
psql -X "$PSQL_DATABASE_URL" -c 'SELECT count(*) FROM eke_dev.document_chunks;'
```

The migration creates the same initial demo tables as `mock_data/schema.sql`. Use `uv run alembic upgrade head` for application setup; `mock_data/schema.sql` remains a standalone fixture helper. Configuration is read from environment variables or `.env`. The implementation plan is in [PLAN.md](PLAN.md).

## Mock data

[`backend/mock_data/demo.json`](backend/mock_data/demo.json) contains synthetic organizations, users, access-scoped document chunks, evaluation cases, and an illustrative experiment run. It covers two tenants and three projects, including Engineering, Finance, Operations, and Security records. Four cases ask the same Atlas question as Engineering, Finance, a cross-functional user, and a user from another tenant; the other cases cover project and department-specific questions. Each case lists only the relevant evidence that user may access. These are fictional development records, loaded into PostgreSQL with the commands below; the application does not load them automatically yet.

```python
import json
from pathlib import Path

demo = json.loads(Path("backend/mock_data/demo.json").read_text())
print(demo["evaluation_dataset"]["cases"][0]["expected_answer"])
```

The fixture is intended for future ingestion, authorization, retrieval, and evaluation tests. Its names and contents are invented.

To load the fixture into PostgreSQL after the Phase 0 setup above, use the migrated database and the `PSQL_DATABASE_URL` value shown there. Seeding updates rows with the same fixture IDs.

```bash
uv run --directory backend alembic upgrade head
uv run --directory backend python mock_data/seed.py | psql -X -v ON_ERROR_STOP=1 "$PSQL_DATABASE_URL"
```

The tables live in the `eke_dev` schema. For example, inspect which chunks the Engineering user can read in the demo:

```sql
SELECT chunk_id, text
FROM eke_dev.authorized_chunks
WHERE user_id = 'user-eng';
```

The view illustrates tenant, project, and department filtering. It does not replace application authentication or database access controls.

### Large generated data

For load testing and for tests with many users, [`backend/mock_data/generate.py`](backend/mock_data/generate.py) builds a larger synthetic dataset with the same tables. It uses only the standard library. The output is deterministic for a given `--seed`, and generation fails if any expected evidence breaks the access rule used by `authorized_chunks`.

```bash
uv run --directory backend python mock_data/generate.py --scale large        # small | medium | large | xlarge
uv run --directory backend alembic upgrade head
psql -X -v ON_ERROR_STOP=1 "$PSQL_DATABASE_URL" -f backend/mock_data/generated/large/load.sql
```

| Scale | Orgs | Users | Documents | Eval cases | Experiment results |
| --- | --- | --- | --- | --- | --- |
| small | 2 | 50 | 160 | 80 | 320 |
| medium | 5 | 1,000 | 3,000 | 1,500 | 6,000 |
| large | 10 | 10,000 | 25,000 (~52k chunks) | 10,000 | 80,000 |
| xlarge | 20 | 100,000 | 100,000 | 40,000 | 320,000 |

Override any size with `--orgs`, `--users-per-org`, `--docs-per-org`, `--cases-per-org`, or `--runs-per-config`. Output goes to `backend/mock_data/generated/<scale>/` (git-ignored):

- `fixture.json` has the same records as `demo.json`, but `evaluation_datasets` and `experiments` are lists, and each experiment has a `runs` list. Each case also carries `case_type` (`authorized`, `denied`, `cross_tenant`, or `compound`) and `target_chunk_ids`, the chunks that answer the question whether or not the user may read them.
- `load.sql` uses `COPY` and replaces all rows whose IDs start with `gen-`, so it can be loaded next to the demo fixture and reloaded safely.

Project codenames repeat across tenants on purpose. Each experiment includes a `dense-unfiltered` configuration that ignores access rules and therefore retrieves forbidden chunks, which gives leak-detection tests known positives.

## Planned architecture

```mermaid
flowchart LR
    U[User or agent] --> API[Authenticated API / MCP server]
    API --> P[Authorization policy]
    P --> R[Authorized retrieval]
    R --> K[(Documents and indexes)]
    R --> A[Answer with citations]
    API --> E[Evaluation and traces]
    P --> L[Audit events]
```

The intended stack includes a Python API, Qdrant for vector search, BM25 for keyword search, and optional Neo4j for graph retrieval. An MCP server will expose authorized tools, while an agent will plan tool use and synthesize cited answers. These are design choices for the roadmap and may change as implementation proceeds.

## Security model

Security is part of retrieval, tool execution, and evaluation:

1. **Tenant isolation:** Resolve the tenant from the authenticated identity, not from an untrusted tool argument.
2. **RBAC:** Check whether a user may perform an action, such as `document:read` or `experiment:run`.
3. **ABAC:** Check whether that user may access a particular document based on classification, department, project, and other resource attributes.
4. **Filter before generation:** Only authorized evidence may enter retrieval results, graph paths, citations, or the model context.
5. **Audit and trace access:** Apply the same rules to prompts, retrieved chunks, evaluation datasets, and traces because they may contain sensitive text.

The initial role model is Platform Admin, Organization Admin, Knowledge Manager, AI Engineer, Evaluator, and Employee. Roles will be scoped to an organization; resource policies will narrow access further. Exact permissions and policies will be defined and tested during implementation.

## Development roadmap

The roadmap is ordered by dependencies. **P0** is required for the first complete demonstration; **P1** extends it. All items are planned unless marked otherwise.

| Phase | Priority | Planned capabilities | Completion signal |
| --- | --- | --- | --- |
| Identity and access | P0 | Organizations, workspaces, authentication, RBAC, ABAC, audit logs | Cross-tenant and unauthorized requests are denied and audited. |
| Knowledge ingestion | P0 | Document upload, parsing, chunking, metadata, versioning, indexing | Re-ingestion updates an index without duplicate chunks. |
| Retrieval | P0 | Permission-aware dense search, BM25, hybrid fusion, reranking | Ranked results contain stable source IDs and only authorized evidence. |
| Evaluation data | P0 | Versioned question sets, references, expected evidence | A dataset version can be reused unchanged across runs. |
| Agent and tools | P0 | MCP knowledge server, agent tool selection, cited answers | Direct MCP calls enforce policy; insufficient evidence produces a safe response. |
| Experiments | P0 | Repeatable runs, retrieval and answer metrics, traces | Runs preserve configuration and evaluator versions. |
| Dashboard | P0 | Compare quality, latency, cost, and failures | Results can be filtered by pipeline, dataset, and question type. |
| Hardening | P0 | Tenant isolation tests, prompt injection tests, deployment docs | A reviewer can launch the system and reproduce the demo. |
| Extensions | P1 | GraphRAG, MCP tool registry, CI regression thresholds | Graph evidence respects policy and CI flags a degraded configuration. |

The original feature plan maps to these phases as follows:

| IDs | Features |
| --- | --- |
| F01–F05 | Multi-tenancy, authentication, RBAC, ABAC, audit logs |
| F06–F10 | Sources, ingestion, dense retrieval, hybrid retrieval, GraphRAG |
| F11–F13 | MCP server, knowledge agent, tool registry and permissions |
| F14–F19 | Datasets, experiment runner, metrics, observability, dashboard, regression tests |
| F20–F21 | Security tests, deployment, documentation |

## Evaluation approach

Experiments will run different retrieval and agent configurations against the same versioned dataset. Planned retrieval metrics include Recall@K, MRR, and nDCG. Planned answer checks include correctness, faithfulness, and citation quality. Each run should retain its configuration, dataset version, evaluator version, latency, token usage, and cost estimates.

For access-controlled retrieval, Recall@K must use the **authorized relevant evidence set** for the user in that run. A system should not lose credit for excluding relevant documents the user is forbidden to see.

## Target demo

Ask the same cross-functional question as an Engineering user, a Finance user, and a user authorized for both areas. Compare the evidence each identity can access, the resulting cited answers, and the audit and evaluation records. This demonstrates both answer quality and the effect of access rules on retrieval.

## Contributing

This project is at the planning stage. Start with identity, tenant isolation, and authorization tests before adding retrieval or agent features. Keep the README aligned with implemented behavior as the platform grows.
