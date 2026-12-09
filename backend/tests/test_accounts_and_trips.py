"""针对账号与已保存行程接口的独立验收测试。

需要真实 MySQL 8：设置 TEST_DATABASE_URL 后运行
    python -m unittest tests.test_accounts_and_trips -v
测试会清空该库中的 users / trips 表，切勿指向开发库。
"""

import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

from app.config import settings
from app.db import database_engine
from app.models.persistence import Base

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise unittest.SkipTest("TEST_DATABASE_URL 未设置，跳过真实 MySQL 验收测试")

settings.database_url = TEST_DATABASE_URL
settings.auth_secret_key = "independent-review-secret-key-0123456789abcdef"
settings.auth_token_minutes = 120
settings.amap_api_key = "review-placeholder"
database_engine.cache_clear()

from app.api.main import app  # noqa: E402

PASSWORD = "ReviewPass_2026"


def make_plan(city="北京", start="2026-12-01", end="2026-12-02", description="第一天"):
    return {
        "city": city,
        "start_date": start,
        "end_date": end,
        "days": [
            {
                "date": start,
                "day_index": 0,
                "description": description,
                "transportation": "步行",
                "accommodation": "市中心酒店",
                "attractions": [],
                "meals": [],
            }
        ],
        "weather_info": [],
        "overall_suggestions": "提前预约",
        "budget": {
            "total_attractions": 0,
            "total_hotels": 0,
            "total_meals": 0,
            "total_transportation": 0,
            "total": 0,
        },
    }


class AccountsAndTripsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine = database_engine()
        if not inspect(engine).has_table("users"):
            Base.metadata.create_all(engine)
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def setUp(self):
        engine = database_engine()
        with engine.begin() as connection:
            connection.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            connection.execute(text("TRUNCATE TABLE trips"))
            connection.execute(text("TRUNCATE TABLE users"))
            connection.execute(text("SET FOREIGN_KEY_CHECKS=1"))

    # ---------- helpers ----------
    def register(self, username="alice_1", password=PASSWORD):
        return self.client.post(
            "/api/auth/register", json={"username": username, "password": password}
        )

    def login(self, username="alice_1", password=PASSWORD):
        return self.client.post(
            "/api/auth/login", json={"username": username, "password": password}
        )

    def token(self, username="alice_1", password=PASSWORD):
        response = self.login(username, password)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["access_token"]

    @staticmethod
    def auth(token):
        return {"Authorization": f"Bearer {token}"}

    def create_trip(self, token, plan=None, request_id=None):
        return self.client.post(
            "/api/trips",
            json={"plan": plan or make_plan(), "client_request_id": request_id or str(uuid4())},
            headers=self.auth(token),
        )

    # ---------- authentication ----------
    def test_register_returns_account_and_stores_original_password(self):
        response = self.register()
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(body, {"id": body["id"], "username": "alice_1"})
        self.assertNotIn("password", body)
        self.assertNotIn("password_hash", body)

        engine = database_engine()
        with engine.connect() as connection:
            stored = connection.execute(
                text("SELECT password FROM users WHERE username = 'alice_1'")
            ).scalar_one()
        self.assertEqual(stored, PASSWORD)

    def test_register_normalizes_and_rejects_duplicate_case(self):
        self.assertEqual(self.register("alice_1").status_code, 201)
        duplicate = self.register("  ALICE_1  ")
        self.assertEqual(duplicate.status_code, 409, duplicate.text)

    def test_legacy_password_converts_only_after_successful_login(self):
        self.assertEqual(self.register().status_code, 201)
        legacy_hash = PasswordHasher().hash(PASSWORD)
        engine = database_engine()
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE users SET password = :password WHERE username = 'alice_1'"),
                {"password": legacy_hash},
            )
        self.assertEqual(self.login(password="WrongPass_2026").status_code, 401)
        with engine.connect() as connection:
            self.assertEqual(connection.execute(
                text("SELECT password FROM users WHERE username = 'alice_1'")
            ).scalar_one(), legacy_hash)
        self.assertEqual(self.login().status_code, 200)
        with engine.connect() as connection:
            self.assertEqual(connection.execute(
                text("SELECT password FROM users WHERE username = 'alice_1'")
            ).scalar_one(), PASSWORD)
        self.assertEqual(self.login().status_code, 200)

    def test_register_validates_username_and_password(self):
        self.assertEqual(self.register("ab").status_code, 422)
        self.assertEqual(self.register("bad-name").status_code, 422)
        self.assertEqual(self.register("alice_1", "short").status_code, 422)

    def test_validation_error_never_echoes_password(self):
        secret = "Secret7"
        response = self.register("alice_1", secret)
        self.assertEqual(response.status_code, 422)
        self.assertNotIn(secret, response.text)

    def test_login_failures_are_generic_401(self):
        self.assertEqual(self.register().status_code, 201)
        wrong = self.login("alice_1", "WrongPass_2026")
        unknown = self.login("nobody_9", PASSWORD)
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(unknown.status_code, 401)
        self.assertEqual(wrong.json()["detail"], unknown.json()["detail"])

    def test_login_normalizes_username(self):
        self.assertEqual(self.register().status_code, 201)
        response = self.login("  ALICE_1  ")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["token_type"], "bearer")
        self.assertEqual(response.json()["expires_in"], 7200)

    def test_me_requires_valid_token(self):
        self.assertEqual(self.register().status_code, 201)
        token = self.token()
        self.assertEqual(self.client.get("/api/auth/me", headers=self.auth(token)).status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        self.assertEqual(
            self.client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code,
            401,
        )
        self.assertEqual(
            self.client.get("/api/auth/me", headers={"Authorization": "Token " + token}).status_code,
            401,
        )

    def test_expired_token_is_rejected(self):
        self.assertEqual(self.register().status_code, 201)
        user_id = self.client.get(
            "/api/auth/me", headers=self.auth(self.token())
        ).json()["id"]
        past = datetime.now(timezone.utc) - timedelta(minutes=5)
        expired = jwt.encode(
            {
                "sub": str(user_id),
                "iss": "helloagents-trip-planner",
                "iat": past - timedelta(minutes=1),
                "exp": past,
            },
            settings.auth_secret_key,
            algorithm="HS256",
        )
        response = self.client.get("/api/auth/me", headers=self.auth(expired))
        self.assertEqual(response.status_code, 401, response.text)

    # ---------- trips ----------
    def test_trip_crud_roundtrip_preserves_chinese_and_timestamps(self):
        self.assertEqual(self.register().status_code, 201)
        token = self.token()

        created = self.create_trip(token, make_plan(city="杭州西湖"))
        self.assertEqual(created.status_code, 201, created.text)
        record = created.json()
        self.assertEqual(record["plan"]["city"], "杭州西湖")
        self.assertEqual(record["plan"]["days"][0]["description"], "第一天")
        trip_id = record["id"]

        for field in ("created_at", "updated_at"):
            parsed = datetime.fromisoformat(record[field])
            self.assertIsNotNone(parsed.tzinfo, record[field])
            self.assertEqual(parsed.utcoffset(), timedelta(0))
            self.assertLess(abs((datetime.now(timezone.utc) - parsed).total_seconds()), 120)

        listed = self.client.get("/api/trips", headers=self.auth(token))
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(
            listed.json(),
            [
                {
                    "id": trip_id,
                    "city": "杭州西湖",
                    "start_date": "2026-12-01",
                    "end_date": "2026-12-02",
                    "created_at": record["created_at"],
                    "updated_at": record["updated_at"],
                }
            ],
        )

        detail = self.client.get(f"/api/trips/{trip_id}", headers=self.auth(token))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["plan"], record["plan"])

        updated_plan = make_plan(city="杭州西湖", description="修改后的第二天")
        updated = self.client.put(
            f"/api/trips/{trip_id}", json={"plan": updated_plan}, headers=self.auth(token)
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["plan"]["days"][0]["description"], "修改后的第二天")
        self.assertGreaterEqual(updated.json()["updated_at"], updated.json()["created_at"])

        deleted = self.client.delete(f"/api/trips/{trip_id}", headers=self.auth(token))
        self.assertEqual(deleted.status_code, 204, deleted.text)
        self.assertEqual(self.client.get(f"/api/trips/{trip_id}", headers=self.auth(token)).status_code, 404)
        self.assertEqual(self.client.get("/api/trips", headers=self.auth(token)).json(), [])

    def test_create_is_idempotent_per_owner_and_request_id(self):
        self.assertEqual(self.register().status_code, 201)
        token = self.token()
        request_id = str(uuid4())
        first = self.create_trip(token, request_id=request_id)
        second = self.create_trip(token, request_id=request_id)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(first.json()["id"], second.json()["id"])
        self.assertEqual(len(self.client.get("/api/trips", headers=self.auth(token)).json()), 1)

    def test_same_request_id_is_independent_across_users(self):
        self.assertEqual(self.register("alice_1").status_code, 201)
        self.assertEqual(self.register("bob_2").status_code, 201)
        request_id = str(uuid4())
        first = self.create_trip(self.token("alice_1"), request_id=request_id)
        second = self.create_trip(self.token("bob_2"), request_id=request_id)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 201, second.text)
        self.assertNotEqual(first.json()["id"], second.json()["id"])

    def test_owner_isolation_for_list_get_update_delete(self):
        self.assertEqual(self.register("alice_1").status_code, 201)
        self.assertEqual(self.register("bob_2").status_code, 201)
        alice, bob = self.token("alice_1"), self.token("bob_2")
        trip_id = self.create_trip(alice).json()["id"]

        self.assertEqual(self.client.get("/api/trips", headers=self.auth(bob)).json(), [])
        self.assertEqual(self.client.get(f"/api/trips/{trip_id}", headers=self.auth(bob)).status_code, 404)
        self.assertEqual(
            self.client.put(
                f"/api/trips/{trip_id}", json={"plan": make_plan(city="篡改")}, headers=self.auth(bob)
            ).status_code,
            404,
        )
        self.assertEqual(self.client.delete(f"/api/trips/{trip_id}", headers=self.auth(bob)).status_code, 404)
        self.assertEqual(
            self.client.get(f"/api/trips/{trip_id}", headers=self.auth(alice)).json()["plan"]["city"],
            "北京",
        )

    def test_trips_endpoints_require_authentication(self):
        self.assertEqual(self.client.get("/api/trips").status_code, 401)
        self.assertEqual(self.client.post("/api/trips", json={}).status_code, 401)
        self.assertEqual(self.client.get("/api/trips/1").status_code, 401)
        self.assertEqual(self.client.put("/api/trips/1", json={}).status_code, 401)
        self.assertEqual(self.client.delete("/api/trips/1").status_code, 401)

    def test_invalid_plans_return_422(self):
        self.assertEqual(self.register().status_code, 201)
        token = self.token()
        blank_city = make_plan(city="   ")
        empty_days = make_plan()
        empty_days["days"] = []
        reversed_dates = make_plan(start="2026-12-05", end="2026-12-01")
        for plan in (blank_city, empty_days, reversed_dates):
            response = self.create_trip(token, plan=plan)
            self.assertEqual(response.status_code, 422, response.text)

    def test_list_orders_by_updated_at_desc_then_id_desc(self):
        self.assertEqual(self.register().status_code, 201)
        token = self.token()
        first = self.create_trip(token).json()["id"]
        second = self.create_trip(token).json()["id"]
        self.assertEqual(
            [item["id"] for item in self.client.get("/api/trips", headers=self.auth(token)).json()],
            [second, first],
        )
        self.client.put(
            f"/api/trips/{first}", json={"plan": make_plan(description="更新")}, headers=self.auth(token)
        )
        self.assertEqual(
            [item["id"] for item in self.client.get("/api/trips", headers=self.auth(token)).json()][0],
            first,
        )

    def test_concurrent_idempotent_create_only_inserts_once(self):
        self.assertEqual(self.register().status_code, 201)
        token = self.token()
        request_id = str(uuid4())

        def save():
            return self.create_trip(token, request_id=request_id)

        with ThreadPoolExecutor(max_workers=4) as pool:
            responses = list(pool.map(lambda _: save(), range(4)))
        self.assertEqual(sorted(response.status_code for response in responses), [200, 200, 200, 201])
        records = self.client.get("/api/trips", headers=self.auth(token)).json()
        self.assertEqual(len(records), 1)
        self.assertEqual(len({response.json()["id"] for response in responses}), 1)


if __name__ == "__main__":
    unittest.main()
