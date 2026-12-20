# NOVA

**One Intelligence. Infinite Control.**

NOVA (Neural Omni Vector Assistant) is an AI-powered ecosystem built to connect digital tools, services, and workflows through unified intelligence.

It aims to make digital work simpler by bringing different capabilities together, helping users interact with technology, manage tasks, and turn intentions into actions.

## Vision

The name NOVA represents four core ideas:

| Concept   | Meaning                                            |
| --------- | -------------------------------------------------- |
| Neural    | Intelligence, reasoning, and learning              |
| Omni      | Connectivity across tools, services, and platforms |
| Vector    | Direction, execution, and taking action            |
| Assistant | A unified digital companion                        |

The goal is to build more than an assistant that simply answers questions. NOVA is designed to connect capabilities, assist with digital work, and make everyday interactions with technology easier.

## Products & Components

NOVA includes applications and shared components that work together.

| Product / Component | Description                                                                                                        |
| ------------------- | ------------------------------------------------------------------------------------------------------------------ |
| **NOVA Web**        | A browser-based application for interacting with NOVA's capabilities.                                              |
| **NOVA Server**     | The server-side service currently powering NOVA Web, handling APIs, AI workflows, authentication, and data management. |

More products and capabilities may be introduced as development progresses.

## Architecture

The current repository is organized as follows:

```text
NOVA/
├── apps/
│   ├── nova-server/
│   └── nova-web/
├── packages/
│   └── brand-assets/
│       ├── fonts/
│       ├── icons/
│       ├── logos/
│       └── styles/
├── .gitignore
├── LICENSE
└── README.md
```

## Getting Started

Requirements depend on the application or component you want to work with.

### Requirements

For the currently available applications:

- Python
- Node.js and npm
- MongoDB
- Groq API key
- Google AI Studio API key (optional for Gemini integration)

### 1. Clone the Repository

```bash
git clone https://github.com/AbhishekSahaniBuilds/NOVA.git
cd NOVA
```

### 2. Set Up NOVA Server

Navigate to `apps/nova-server` and follow the setup instructions in its README.

[NOVA Server README](apps/nova-server/README.md)

### 3. Set Up NOVA Web

Navigate to `apps/nova-web` and follow the setup instructions in its README.

[NOVA Web README](apps/nova-web/README.md)

## Documentation

Component setup and technical details are documented in the component READMEs:

- [NOVA Server README](apps/nova-server/README.md)
- [NOVA Web README](apps/nova-web/README.md)

## Project Information

- **Project:** NOVA
- **Full Name:** Neural Omni Vector Assistant
- **Tagline:** One Intelligence. Infinite Control.
- **Author:** Abhishek Sahani
- **Repository:** [NOVA on GitHub](https://github.com/AbhishekSahaniBuilds/NOVA)
- **Documentation:** [NOVA Server README](apps/nova-server/README.md) and [NOVA Web README](apps/nova-web/README.md)

## License

**Proprietary — Local & Non-Commercial Use Only**

Copyright © 2026 Abhishek Sahani. All rights reserved.

NOVA is distributed under a custom proprietary license.

See the [LICENSE](LICENSE) file for usage permissions, restrictions, and other licensing terms.

Third-party components and assets remain subject to their respective licenses.
