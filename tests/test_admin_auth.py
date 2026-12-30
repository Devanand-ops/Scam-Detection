import os
import unittest
from fastapi.testclient import TestClient

from src.api.main import app


class TestAdminAuth(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        os.environ["ADMIN_USERNAME"] = "admin"
        os.environ["ADMIN_PASSWORD"] = "test-admin-secret"
        os.environ["ADMIN_SESSION_SECRET"] = "test-signing-secret"

    def test_public_health_requires_no_auth(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "healthy")

    def test_dashboard_requires_authentication(self):
        resp = self.client.get("/api/admin/dashboard")
        self.assertEqual(resp.status_code, 401)

    def test_invalid_login_rejected(self):
        resp = self.client.post(
            "/api/admin/login",
            json={"username": "admin", "password": "wrong-password"}
        )
        self.assertEqual(resp.status_code, 401)

    def test_login_dashboard_and_logout_flow(self):
        login = self.client.post(
            "/api/admin/login",
            json={"username": "admin", "password": "test-admin-secret"}
        )
        self.assertEqual(login.status_code, 200)
        token = login.json()["access_token"]
        self.assertTrue(token)

        dash = self.client.get(
            "/api/admin/dashboard",
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(dash.status_code, 200)
        body = dash.json()
        self.assertEqual(body["admin_user"], "admin")
        self.assertIn("system", body)
        self.assertIn("recent_scans", body)

        logout = self.client.post(
            "/api/admin/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(logout.status_code, 200)

        after = self.client.get(
            "/api/admin/dashboard",
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(after.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
