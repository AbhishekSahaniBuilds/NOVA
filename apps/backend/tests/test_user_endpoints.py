import asyncio
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from argon2 import PasswordHasher
from bson import ObjectId
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.routes import auth as auth_routes
from app.api.v1.routes import users as user_routes
from app.api.v1.schemas.auth import RegisterUserSchema
from app.core.security import verify_password
from app.services import auth_service, user_service


class FakeSession:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False

    async def with_transaction(self, callback):
        return await callback(self)


class UserEndpointTests(unittest.TestCase):
    def setUp(self):
        self.user_id = ObjectId()
        self.other_user_id = ObjectId()
        self.password = "ValidPass1"
        now = datetime.now(timezone.utc)
        self.current_user = {
            "_id": self.user_id,
            "username": "current_user",
            "password_hash": PasswordHasher().hash(self.password),
            "created_at": now,
            "updated_at": now,
            "token_version": 0,
        }

        self.app = FastAPI()
        self.app.include_router(auth_routes.router, prefix="/auth")
        self.app.include_router(user_routes.router, prefix="/users")
        self.app.state.mongodb_database = object()
        self.app.dependency_overrides[get_current_user] = lambda: self.current_user
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()

    def test_registration_hashes_valid_password(self):
        session = FakeSession()
        database = MagicMock()
        database.client.start_session.return_value = session
        user_id = ObjectId()
        create_user = AsyncMock(
            return_value={"success": True, "user_id": user_id}
        )

        with (
            patch(
                "app.services.auth_service.user_operations.get_user_by_username",
                new=AsyncMock(
                    return_value={"success": False, "error": "User does not exist"}
                ),
            ),
            patch(
                "app.services.auth_service.user_operations.create_user",
                new=create_user,
            ),
            patch(
                "app.services.auth_service.user_context_operations.create_user_context",
                new=AsyncMock(return_value={"success": True}),
            ),
            patch(
                "app.services.auth_service.user_settings_operations.create_user_settings",
                new=AsyncMock(return_value={"success": True}),
            ),
        ):
            result = asyncio.run(
                auth_service.register_user(
                    database,
                    RegisterUserSchema(username="new_user", password=self.password),
                )
            )

        self.assertTrue(result["success"])
        stored_user = create_user.await_args.kwargs["user_data"]
        self.assertNotEqual(stored_user.password_hash, self.password)
        verification = asyncio.run(
            verify_password(self.password, stored_user.password_hash)
        )
        self.assertTrue(verification["is_valid"])

    def test_registration_rejects_invalid_password(self):
        with patch("app.services.auth_service.register_user") as register:
            response = self.client.post(
                "/auth/register",
                json={"username": "new_user", "password": "short"},
            )

        self.assertEqual(response.status_code, 422)
        register.assert_not_called()

    def test_registration_endpoint_accepts_valid_password(self):
        user_id = ObjectId()
        with patch(
            "app.api.v1.routes.auth.auth_service.register_user",
            new=AsyncMock(
                return_value={
                    "success": True,
                    "user_id": user_id,
                    "message": "User registered successfully",
                }
            ),
        ):
            response = self.client.post(
                "/auth/register",
                json={"username": "new_user", "password": self.password},
            )

        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.json())

    def test_current_user_response_excludes_password_hash(self):
        response = self.client.get("/users/me")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user"]["username"], "current_user")
        self.assertNotIn("password_hash", response.json()["user"])

    def test_username_update_uses_authenticated_user(self):
        service_result = {
            "success": True,
            "user": {"id": str(self.user_id), "username": "changed_name"},
        }
        with patch(
            "app.api.v1.routes.users.user_service.update_user_profile",
            new=AsyncMock(return_value=service_result),
        ) as update:
            response = self.client.patch(
                "/users/me",
                json={"username": "changed_name"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(update.await_args.kwargs["current_user"], self.current_user)

    def test_password_update_with_correct_current_password(self):
        updated_at = datetime.now(timezone.utc)
        update = AsyncMock(
            return_value={
                "success": True,
                "user": {
                    "_id": self.user_id,
                    "username": self.current_user["username"],
                    "created_at": self.current_user["created_at"],
                    "updated_at": updated_at,
                    "password_hash": "not-returned",
                },
            }
        )
        with patch("app.services.user_service.user_operations.update_user", new=update):
            result = asyncio.run(
                user_service.update_user_profile(
                    database=object(),
                    current_user=self.current_user,
                    update_data={
                        "current_password": self.password,
                        "new_password": "NewValidPass2",
                    },
                )
            )

        self.assertTrue(result["success"])
        self.assertNotIn("password_hash", result["user"])
        self.assertTrue(update.await_args.kwargs["revoke_sessions"])
        updated_hash = update.await_args.kwargs["update_data"]["password_hash"]
        self.assertTrue(
            asyncio.run(verify_password("NewValidPass2", updated_hash))["is_valid"]
        )

    def test_password_update_rejects_incorrect_current_password(self):
        with patch(
            "app.services.user_service.user_operations.update_user",
            new=AsyncMock(),
        ) as update:
            result = asyncio.run(
                user_service.update_user_profile(
                    database=object(),
                    current_user=self.current_user,
                    update_data={
                        "current_password": "IncorrectPass9",
                        "new_password": "NewValidPass2",
                    },
                )
            )

        self.assertEqual(result["error"], "Current password is incorrect")
        update.assert_not_awaited()

    def test_password_update_incorrect_password_returns_bad_request(self):
        response = self.client.patch(
            "/users/me",
            json={
                "current_password": "IncorrectPass9",
                "new_password": "NewValidPass2",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_password_update_rejects_invalid_new_password(self):
        with patch(
            "app.services.user_service.update_user_profile",
            new=AsyncMock(),
        ) as update:
            response = self.client.patch(
                "/users/me",
                json={
                    "current_password": self.password,
                    "new_password": "short",
                },
            )

        self.assertEqual(response.status_code, 422)
        update.assert_not_awaited()

    def test_account_deletion_with_correct_password_removes_owned_data(self):
        session = FakeSession()
        database = MagicMock()
        database.client.start_session.return_value = session
        with (
            patch(
                "app.services.user_service.message_operations.delete_user_messages",
                new=AsyncMock(return_value={"success": True, "deleted_count": 1}),
            ),
            patch(
                "app.services.user_service.conversation_operations.delete_user_conversations",
                new=AsyncMock(return_value={"success": True, "deleted_count": 1}),
            ),
            patch(
                "app.services.user_service.user_context_operations.delete_user_context",
                new=AsyncMock(return_value={"success": True}),
            ),
            patch(
                "app.services.user_service.user_settings_operations.delete_user_settings",
                new=AsyncMock(return_value={"success": True}),
            ),
            patch(
                "app.services.user_service.user_operations.delete_user",
                new=AsyncMock(return_value={"success": True}),
            ) as delete_user,
        ):
            result = asyncio.run(
                user_service.delete_user_profile(
                    database=database,
                    user=self.current_user,
                    current_password=self.password,
                )
            )

        self.assertTrue(result["success"])
        self.assertEqual(result["deleted_user_id"], str(self.user_id))
        self.assertEqual(delete_user.await_args.kwargs["user_id"], self.user_id)

    def test_account_deletion_rejects_incorrect_password_without_deleting(self):
        with patch(
            "app.services.user_service.user_operations.delete_user",
            new=AsyncMock(),
        ) as delete:
            result = asyncio.run(
                user_service.delete_user_profile(
                    database=object(),
                    user=self.current_user,
                    current_password="IncorrectPass9",
                )
            )

        self.assertEqual(result["error"], "Current password is incorrect")
        delete.assert_not_awaited()

    def test_account_deletion_incorrect_password_returns_bad_request(self):
        response = self.client.request(
            "DELETE",
            "/users/me",
            json={"current_password": "IncorrectPass9"},
        )

        self.assertEqual(response.status_code, 400)

    def test_account_deletion_requires_password(self):
        response = self.client.request("DELETE", "/users/me", json={})

        self.assertEqual(response.status_code, 422)

    def test_account_deletion_requires_authentication(self):
        app = FastAPI()
        app.include_router(user_routes.router, prefix="/users")
        app.state.mongodb_database = object()

        with TestClient(app) as client:
            response = client.request(
                "DELETE",
                "/users/me",
                json={"current_password": self.password},
            )

        self.assertEqual(response.status_code, 401)

    def test_account_deletion_ignores_manipulated_user_id(self):
        with patch(
            "app.api.v1.routes.users.user_service.delete_user_profile",
            new=AsyncMock(
                return_value={
                    "success": True,
                    "deleted_user_id": str(self.user_id),
                }
            ),
        ) as delete:
            response = self.client.request(
                "DELETE",
                f"/users/me?user_id={self.other_user_id}",
                json={"current_password": self.password},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(delete.await_args.kwargs["user"], self.current_user)
        self.assertEqual(
            delete.await_args.kwargs["current_password"],
            self.password,
        )

    def test_profile_update_rejects_another_user_id(self):
        with patch(
            "app.api.v1.routes.users.user_service.update_user_profile",
            new=AsyncMock(),
        ) as update:
            response = self.client.patch(
                "/users/me",
                json={
                    "username": "changed_name",
                    "user_id": str(self.other_user_id),
                },
            )

        self.assertEqual(response.status_code, 422)
        update.assert_not_awaited()

    def test_database_failure_returns_service_unavailable(self):
        with patch(
            "app.api.v1.routes.users.user_service.update_user_profile",
            new=AsyncMock(
                return_value={"success": False, "error": "Failed to update user"}
            ),
        ):
            response = self.client.patch("/users/me", json={"username": "next_name"})

        self.assertEqual(response.status_code, 503)

    def test_unexpected_update_error_remains_server_error(self):
        app = FastAPI()
        app.include_router(user_routes.router, prefix="/users")
        app.state.mongodb_database = object()
        app.dependency_overrides[get_current_user] = lambda: self.current_user

        with (
            TestClient(app, raise_server_exceptions=False) as client,
            patch(
                "app.api.v1.routes.users.user_service.update_user_profile",
                new=AsyncMock(side_effect=RuntimeError("database unavailable")),
            ),
        ):
            response = client.patch("/users/me", json={"username": "next_name"})

        self.assertEqual(response.status_code, 500)


if __name__ == "__main__":
    unittest.main()
