import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DEBUG", "false")
os.environ.setdefault("HOST", "127.0.0.1")
os.environ.setdefault("PORT", "8000")
os.environ.setdefault("ALLOW_ORIGINS", '["http://localhost"]')
os.environ.setdefault("MONGODB_USERNAME", "test")
os.environ.setdefault("MONGODB_PASSWORD", "test")
os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")
os.environ.setdefault("MONGODB_DATABASE", "test")
os.environ.setdefault("GROQ_API_KEY", "test")
os.environ.setdefault("GROQ_MODEL_PRIMARY", "test")
os.environ.setdefault("GROQ_MODEL_FALLBACK", "test")
os.environ.setdefault("GEMINI_API_KEY", "test")
os.environ.setdefault("GEMINI_MODEL_PRIMARY", "test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret")
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
os.environ.setdefault("REFRESH_TOKEN_EXPIRE_DAYS", "7")

from bson import ObjectId
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.dependencies.frontend import (
    FRONTEND_HEADER,
    get_frontend_context,
    require_frontend_capability,
)
from app.api.v1.routes.chat import chat
from app.api.v1.router import v1_api_router
from app.core.frontend import (
    FRONTEND_CAPABILITIES,
    FrontendCapability,
    FrontendContext,
    FrontendIdentifier,
)
from app.models.prompt import UserPrompt


class FrontendIdentificationTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()

        @app.get("/context")
        async def context(
            frontend_context=Depends(get_frontend_context),
        ):
            return {"frontend": frontend_context.identifier.value}

        self.client = TestClient(app)

    def test_web_and_desktop_identifiers_are_accepted(self):
        for frontend in ("web", "desktop"):
            with self.subTest(frontend=frontend):
                response = self.client.get(
                    "/context",
                    headers={FRONTEND_HEADER: frontend},
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["frontend"], frontend)

    def test_missing_malformed_and_unsupported_identifiers_are_rejected(self):
        cases = [
            ({}, "frontend_identifier_missing"),
            ({FRONTEND_HEADER: " "}, "frontend_identifier_invalid"),
            (
                {FRONTEND_HEADER: "mobile"},
                "frontend_identifier_unsupported",
            ),
        ]

        for headers, code in cases:
            with self.subTest(code=code):
                response = self.client.get("/context", headers=headers)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["detail"]["code"], code)

    def test_v1_router_requires_frontend_identification(self):
        app = FastAPI()
        app.include_router(v1_api_router, prefix="/api/v1")
        client = TestClient(app)

        missing_response = client.get("/api/v1/")
        valid_response = client.get(
            "/api/v1/",
            headers={FRONTEND_HEADER: "web"},
        )

        self.assertEqual(missing_response.status_code, 400)
        self.assertEqual(
            missing_response.json()["detail"]["code"],
            "frontend_identifier_missing",
        )
        self.assertEqual(valid_response.status_code, 200)

    def test_web_cannot_use_control_mode(self):
        frontend_context = FrontendContext(
            identifier=FrontendIdentifier.WEB,
            capabilities=FRONTEND_CAPABILITIES[FrontendIdentifier.WEB],
        )

        with self.assertRaises(HTTPException) as error:
            require_frontend_capability(
                frontend_context,
                FrontendCapability.CONTROL_MODE,
            )

        self.assertEqual(error.exception.status_code, 403)

    def test_desktop_can_use_control_mode(self):
        frontend_context = FrontendContext(
            identifier=FrontendIdentifier.DESKTOP,
            capabilities=FRONTEND_CAPABILITIES[FrontendIdentifier.DESKTOP],
        )

        require_frontend_capability(
            frontend_context,
            FrontendCapability.CONTROL_MODE,
        )

    def test_web_chat_request_is_rejected_before_processing(self):
        frontend_context = FrontendContext(
            identifier=FrontendIdentifier.WEB,
            capabilities=FRONTEND_CAPABILITIES[FrontendIdentifier.WEB],
        )
        prompt = UserPrompt(content="Open an application.", control_mode=True)

        with self.assertRaises(HTTPException) as error:
            asyncio.run(
                chat(
                    prompt=prompt,
                    request=None,
                    frontend_context=frontend_context,
                    current_user={"_id": ObjectId()},
                )
            )

        self.assertEqual(error.exception.status_code, 403)

    def test_desktop_chat_request_reaches_control_mode_processing(self):
        frontend_context = FrontendContext(
            identifier=FrontendIdentifier.DESKTOP,
            capabilities=FRONTEND_CAPABILITIES[FrontendIdentifier.DESKTOP],
        )
        prompt = UserPrompt(content="Open an application.", control_mode=True)
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    groq_client=None,
                    gemini_client=None,
                )
            )
        )
        process_result = {
            "success": True,
            "content": "Ready.",
            "tool_calls": [],
            "pending_tool_calls": [],
            "approval_required": False,
        }

        with (
            patch(
                "app.api.v1.routes.chat.get_database",
                return_value=None,
            ),
            patch(
                "app.api.v1.routes.chat.process_chat",
                new=AsyncMock(return_value=process_result),
            ) as process_chat,
        ):
            response = asyncio.run(
                chat(
                    prompt=prompt,
                    request=request,
                    frontend_context=frontend_context,
                    current_user={"_id": ObjectId()},
                )
            )

        self.assertTrue(response["success"])
        self.assertTrue(process_chat.await_args.kwargs["control_mode"])

    def test_desktop_header_does_not_bypass_authentication(self):
        request = Request(
            {
                "type": "http",
                "method": "GET",
                "path": "/",
                "headers": [
                    (b"x-nova-client", b"desktop"),
                ],
                "query_string": b"",
                "server": ("test", 80),
                "client": ("test", 123),
                "scheme": "http",
                "root_path": "",
            }
        )

        with self.assertRaises(HTTPException) as error:
            asyncio.run(
                get_current_user(
                    request=request,
                    credentials=None,
                )
            )

        self.assertEqual(error.exception.status_code, 401)

    def test_desktop_header_with_valid_authentication_is_allowed(self):
        request = Request(
            {
                "type": "http",
                "method": "GET",
                "path": "/",
                "headers": [
                    (b"x-nova-client", b"desktop"),
                ],
                "query_string": b"",
                "server": ("test", 80),
                "client": ("test", 123),
                "scheme": "http",
                "root_path": "",
            }
        )
        authenticated_user = {"_id": ObjectId()}

        with patch(
            "app.api.v1.dependencies.authentication._authenticate_user",
            new=AsyncMock(return_value=authenticated_user),
        ):
            result = asyncio.run(
                get_current_user(
                    request=request,
                    credentials=HTTPAuthorizationCredentials(
                        scheme="Bearer",
                        credentials="valid-token",
                    ),
                )
            )

        self.assertEqual(result, authenticated_user)


if __name__ == "__main__":
    unittest.main()
