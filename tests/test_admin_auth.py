import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import chromadb
from fastapi.testclient import TestClient

from src.api.main import app
from src.core import model_trainer
from src.rag import knowledge_base, retriever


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
        self.assertIn("model_training", body)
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

    def test_dataset_upload_requires_admin_auth(self):
        csv_bytes = b"message,label\nShare OTP now,scam\nMeeting at 10am,legitimate\n"
        resp = self.client.post(
            "/api/admin/dataset/train",
            files={"file": ("update.csv", io.BytesIO(csv_bytes), "text/csv")},
            data={"mode": "replace"}
        )
        self.assertEqual(resp.status_code, 401)

    def test_dataset_upload_and_model_training(self):
        login = self.client.post(
            "/api/admin/login",
            json={"username": "admin", "password": "test-admin-secret"}
        )
        token = login.json()["access_token"]

        csv_rows = [
            "message,label",
            "Share your OTP immediately to claim cashback,scam",
            "Pay Rs 999 registration fee to unlock lottery prize,scam",
            "Update KYC now or your bank account will be blocked,scam",
            "Install AnyDesk and share access code for refund,scam",
            "Pay advance deposit to confirm remote job offer,scam",
            "Our project meeting is scheduled for tomorrow at 10 AM,legitimate",
            "Please submit your lab assignment before Friday,legitimate",
            "Your library book is due next Monday,legitimate",
            "Dinner reservation confirmed for Saturday evening,legitimate",
            "Campus shuttle departs at 8 AM from the main gate,legitimate"
        ]
        csv_bytes = ("\n".join(csv_rows) + "\n").encode("utf-8")

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_path = Path(tmp)
            proc_dir = tmp_path / "processed"
            models_dir = tmp_path / "models"
            temp_client = chromadb.EphemeralClient()
            temp_uploaded_col = temp_client.get_or_create_collection(
                name="test_uploaded_scam_dataset",
                metadata={"hnsw:space": "cosine"}
            )
            with (
                patch.object(model_trainer, "PROCESSED_DIR", proc_dir),
                patch.object(model_trainer, "MODELS_DIR", models_dir),
                patch.object(model_trainer, "TRAIN_PATH", proc_dir / "train.csv"),
                patch.object(model_trainer, "TEST_PATH", proc_dir / "test.csv"),
                patch.object(model_trainer, "DATASET_PATH", proc_dir / "scam_dataset.csv"),
                patch.object(model_trainer, "MODEL_PATH", models_dir / "scam_detector.pkl"),
                patch.object(model_trainer, "METADATA_PATH", models_dir / "training_metadata.json"),
                patch("src.core.model_manager.CUSTOM_MODEL_PATH", models_dir / "scam_detector.pkl"),
                patch.object(knowledge_base, "uploaded_collection", temp_uploaded_col),
                patch.object(retriever, "uploaded_collection", temp_uploaded_col)
            ):
                resp = self.client.post(
                    "/api/admin/dataset/train",
                    headers={"Authorization": f"Bearer {token}"},
                    files={"file": ("update.csv", io.BytesIO(csv_bytes), "text/csv")},
                    data={"mode": "replace"}
                )
                self.assertEqual(resp.status_code, 200, resp.text)
                data = resp.json()
                self.assertEqual(data["status"], "TRAINED")
                self.assertEqual(data["training"]["total_dataset_rows"], 10)
                self.assertEqual(data["training"]["vector_store"]["chunks_indexed"], 10)
                self.assertEqual(temp_uploaded_col.count(), 10)
                self.assertTrue((models_dir / "scam_detector.pkl").exists())
                self.assertTrue((proc_dir / "train.csv").exists())
                self.assertIn("accuracy", data["training"]["metrics"])

                retrieved = retriever.retrieve_knowledge(
                    "Install AnyDesk and share access code for refund",
                    top_k=3
                )
                self.assertTrue(
                    any(doc["source"] == "update.csv" for doc in retrieved),
                    f"Expected uploaded vector in retrieved results, got: {retrieved}"
                )
                del temp_uploaded_col
                del temp_client


if __name__ == "__main__":
    unittest.main(verbosity=2)
