# NOVA Server

The **NOVA Server** handles the core processing behind NOVA (Neural Omni Vector Assistant). It connects applications to AI providers and the database, managing authentication, conversations, messages, AI responses, and tool coordination.

It is built with a modular structure, keeping API endpoints, application logic, AI workflows, and database operations organized and maintainable.

For project-level context, see the [NOVA project README](../../README.md).

## Tech Stack

| Technology    | Purpose                   |
| ------------- | ------------------------- |
| Python        | Main programming language |
| FastAPI       | NOVA Server API framework |
| Groq          | Primary AI provider       |
| Google Gemini | Secondary AI provider     |
| MongoDB       | Database                  |
| PyJWT         | Authentication tokens     |
| Argon2        | Password hashing          |

## Architecture

NOVA Server is organized into modules with clearly defined responsibilities.

| Module     | Responsibility                                |
| ---------- | --------------------------------------------- |
| `api`      | API versions, routes, and endpoints           |
| `agents`   | AI and task-related workflows                 |
| `services` | Application logic and coordination            |
| `database` | Database models and operations                |
| `core`     | Configuration, security, logging, and startup |
| `tools`    | Tool definitions and registration             |
| `prompts`  | AI system prompts                             |
| `models`   | AI input and output structures                |

## Frontend Identification and Capabilities

Every request to `/api/v1` must include `X-NOVA-Client`. NOVA Web sends
`X-NOVA-Client: web`, and NOVA Desktop uses `X-NOVA-Client: desktop`.

The server validates the header through a centralized FastAPI dependency and
stores a `FrontendContext` on the request. The header identifies the requested
frontend context; it is not authentication. Authorization and account checks
remain separate, and a desktop identifier alone does not grant access to
sensitive operations.

Frontend capabilities are registered centrally in `app/core/frontend.py`.
Currently:

| Frontend | Capabilities |
| -------- | ------------ |
| `web`    | Standard conversational and account functionality |
| `desktop` | Standard functionality plus `control_mode` |

Control Mode requests from web clients are rejected with HTTP 403. Desktop
requests can request Control Mode only after normal authentication and
authorization. NOVA Server does not execute native desktop operations; desktop
execution remains in the desktop application layer.

To register a future frontend, add it to `FrontendIdentifier` and add its
capability set to `FRONTEND_CAPABILITIES`. To introduce a new capability, add
it to `FrontendCapability`, assign it to the appropriate frontend capability
sets, and gate the relevant route or service with
`require_frontend_capability`.

## Getting Started

### Requirements

- Python
- MongoDB connection
- Groq API key
- Google AI Studio API key (optional for Gemini integration)

### 1. Clone the Repository (if not already cloned)

```bash
git clone https://github.com/AbhishekSahaniBuilds/NOVA.git
cd NOVA/apps/nova-server
```

### 2. Create a Virtual Environment

**Windows:**

```powershell
python -m venv .venv
```

**macOS / Linux:**

```bash
python3 -m venv .venv
```

#### Activate the Virtual Environment

**Windows:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file and copy the contents of `.env.example` into it.

Fill in the required values, including database credentials, AI provider keys, and the JWT secret.

### 5. Run NOVA Server

```bash
python -m app.main
```

Alternatively, start the application directly with Uvicorn:

```bash
python -m uvicorn app.main:app --reload
```

## API

The API base address depends on where NOVA Server is running.

| Resource          | Path             |
| ----------------- | ---------------- |
| API documentation | `/docs`          |
| Health check      | `/api/v1/health` |

The health endpoint provides information about NOVA Server and the status of its connected services.

The health status is `ok` only when MongoDB and Groq are connected. Gemini is reported separately and is optional.

## Project Information

- **Project:** NOVA
- **Component:** NOVA Server
- **Author:** Abhishek Sahani
- **Version:** 1.0.0
- **API Version:** v1
- **Repository:** [NOVA on GitHub](https://github.com/AbhishekSahaniBuilds/NOVA)
- **Documentation:** [NOVA project README](../../README.md)

## License

**Proprietary — Local & Non-Commercial Use Only**

Copyright © 2026 Abhishek Sahani. All rights reserved.

See the repository's [LICENSE](../../LICENSE) file for usage permissions and restrictions.

Third-party dependencies and assets remain subject to their respective licenses.
