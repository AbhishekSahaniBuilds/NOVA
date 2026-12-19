# NOVA Backend

The **NOVA Backend** handles the core processing behind NOVA (Neural Omni Vector Assistant). It connects applications to AI providers and the database, managing authentication, conversations, messages, AI responses, and tool coordination.

It is built with a modular structure, keeping API endpoints, application logic, AI workflows, and database operations organized and maintainable.

For detailed information about its architecture, AI workflows, database, configuration, and development, visit the [NOVA Backend Documentation](https://abhisheksahanibuilds.github.io/Doc-Stack/projects/NOVA/backend).

## Tech Stack

| Technology    | Purpose                   |
| ------------- | ------------------------- |
| Python        | Main programming language |
| FastAPI       | Backend API framework     |
| Groq          | Primary AI provider       |
| Google Gemini | Secondary AI provider     |
| MongoDB       | Database                  |
| PyJWT         | Authentication tokens     |
| Argon2        | Password hashing          |

## Architecture

The backend is organized into modules with clearly defined responsibilities.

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

## Getting Started

### Requirements

- Python
- MongoDB connection
- Groq API key
- Google AI Studio API key

### 1. Clone the Repository (if not already cloned)

```bash
git clone https://github.com/AbhishekSahaniBuilds/NOVA.git
cd NOVA/apps/backend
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
.venv\Scripts\activate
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

### 5. Run the Backend

```bash
python -m app.main
```

Alternatively, start the application directly with Uvicorn:

```bash
python -m uvicorn app.main:app --reload
```

## API

The API base address depends on where the backend is running.

| Resource          | Path             |
| ----------------- | ---------------- |
| API documentation | `/docs`          |
| Health check      | `/api/v1/health` |

The health endpoint provides information about the backend and the status of its connected services.

## Project Information

- **Project:** NOVA
- **Component:** Backend
- **Author:** Abhishek Sahani
- **Version:** v1
- **Repository:** [NOVA on GitHub](https://github.com/AbhishekSahaniBuilds/NOVA)
- **Documentation:** [NOVA Backend Documentation](https://abhisheksahanibuilds.github.io/Doc-Stack/projects/NOVA/backend)

## License

**Proprietary — Local & Non-Commercial Use Only**

Copyright © 2026 Abhishek Sahani. All rights reserved.

See the repository's [LICENCE](../../LICENCE) file for usage permissions and restrictions.

Third-party dependencies and assets remain subject to their respective licenses.
