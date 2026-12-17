# NOVA Backend

The backend is the core intelligence and processing layer of **NOVA (Neural Omni Vector Assistant)**.

It connects NOVA's frontend applications with AI providers and the database. It manages users, conversations, messages, AI responses, and tool coordination.

The backend is designed to remain independent of the frontend's appearance. Changes to the user interface should not require changes to the backend unless the underlying functionality or API changes.

## Tech Stack

| Technology    | Purpose                           |
| ------------- | --------------------------------- |
| Python        | Main programming language         |
| FastAPI       | Backend API framework             |
| Groq          | Primary AI provider               |
| Google Gemini | Secondary AI provider             |
| MongoDB       | Database                          |
| PyMongo       | MongoDB connection and operations |
| Pydantic      | Data validation                   |
| PyJWT         | Authentication tokens             |
| Argon2        | Password hashing                  |

## Architecture

The backend is divided into modules with separate responsibilities:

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

### 1. Clone the Repository

```bash
git clone https://github.com/AbhishekSahaniBuilds/NOVA.git
cd NOVA/apps/backend
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file and copy the contents of `.env.example` into it.

Fill in the required configuration values, including database credentials, AI provider keys, and the JWT secret.

Never commit your actual `.env` file or expose credentials.

### 5. Run the Backend

```bash
python -m app.main
```

## API

The API base address depends on where the backend is running.

| Resource          | Path             |
| ----------------- | ---------------- |
| API documentation | `/docs`          |
| Health check      | `/api/v1/health` |

The health endpoint can be used to check the backend and its connected services.

## Documentation

For detailed information about the backend architecture, AI workflows, database, configuration, and development, visit the NOVA documentation website.

## Project Information

---

Project: NOVA

Author: Abhishek Sahani

Version: v1

License:

Repository:

Documentation: https://abhisheksahanibuilds.github.io/Doc-Stack/projects/NOVA/backend

---
