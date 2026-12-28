# NOVA Web

**NOVA Web** provides a browser-based way to interact with NOVA (Neural Omni Vector Assistant).

It includes features such as AI conversations, account management, settings, and other available tools. The application communicates with NOVA Server through its API for authentication, data management, and AI processing.

The frontend is built with React and Vite, with a focus on a responsive interface, modular components, and maintainable application logic.

For project-level context, see the [NOVA project README](../../README.md).

## Tech Stack

| Technology               | Purpose                           |
| ------------------------ | --------------------------------- |
| JavaScript               | Main programming language         |
| React 19                 | UI library                        |
| Vite 8                   | Development server and build tool |
| React Router             | Application routing               |
| Vanilla CSS              | Component-level styling           |
| Lucide React             | Icons                             |
| React Markdown           | Markdown rendering                |
| React Syntax Highlighter | Code highlighting                 |
| KaTeX                    | Mathematical expression rendering |
| ESLint                   | Code linting                      |

## Architecture

NOVA Web is organized into modules with separate responsibilities.

| Module       | Responsibility                                 |
| ------------ | ---------------------------------------------- |
| `app`        | Application entry point and routing            |
| `components` | Reusable interface components and layouts      |
| `contexts`   | Shared application state and user settings     |
| `pages`      | Application pages and page-specific components |
| `services`   | API communication and application services     |
| `styles`     | Global styles and theme definitions            |

The application includes public-facing pages and authenticated user experiences.

The internal folder structure may evolve as development continues. The modules above describe the current organization and their responsibilities.

## Getting Started

### Requirements

- Node.js
- npm
- A running NOVA Server or an accessible server API

### 1. Clone the Repository (if not already cloned)

```bash
git clone https://github.com/AbhishekSahaniBuilds/NOVA.git
cd NOVA/apps/nova-web
```

### 2. Install Dependencies

```bash
npm install
```

### 3. Configure Environment Variables

NOVA Web provides separate environment examples for development and production.

Copy the appropriate example file.

**Development:**

```bash
cp .env.development.example .env.development
```

**Production:**

```bash
cp .env.production.example .env.production
```

**Windows PowerShell:**

```powershell
Copy-Item .env.development.example .env.development
Copy-Item .env.production.example .env.production
```

Configure the required environment variables, including the NOVA Server API address.

Set `VITE_API_URL` to the NOVA Server origin, such as `http://127.0.0.1:8000`. Do not include `/api/v1`; NOVA Web adds the API version path.

The centralized API client sends `X-NOVA-Client: web` with every request,
including streaming chat requests. This header identifies NOVA Web to the
server and does not replace authentication.

Never put private API keys, database credentials, or other server-side secrets in frontend environment variables. Vite exposes variables prefixed with `VITE_` to the browser.

### 4. Run the Development Server

```bash
npm run dev
```

Vite will start the development server and provide a local address.

### 5. Build for Production

```bash
npm run build
```

The production build is generated in the `dist` directory.

To preview the production build locally:

```bash
npm run preview
```

### 6. Run Linting

```bash
npm run lint
```

## Project Information

- **Project:** NOVA
- **Product:** NOVA Web
- **Author:** Abhishek Sahani
- **Version:** 0.1.0
- **Repository:** [NOVA on GitHub](https://github.com/AbhishekSahaniBuilds/NOVA)
- **Documentation:** [NOVA project README](../../README.md)

## License

**Proprietary — Local & Non-Commercial Use Only**

Copyright © 2026 Abhishek Sahani. All rights reserved.

See the repository's [LICENSE](../../LICENSE) file for usage permissions and restrictions.

Third-party dependencies and assets remain subject to their respective licenses.
