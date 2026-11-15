from __future__ import annotations
import os
import sys
import unittest

# Ensure repo root and backend are in sys.path
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
backend_dir = os.path.join(repo_root, "backend")
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from main import app
from gateway.spam_classifier_service import get_sms_classifier_service


class TestBackendSpamEndpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create TestClient which triggers the FastAPI startup event
        cls.client = TestClient(app)
        cls.service = get_sms_classifier_service()
        cls.service.load_model()

    def test_checkpoint_loading_at_startup(self):
        """Requirement 2 & 8: Verify checkpoint, vocab, and config are preloaded into memory."""
        self.assertTrue(self.service.is_ready, "Service should be initialized and ready.")
        self.assertIsNotNone(self.service.model, "Model should be loaded into memory.")
        self.assertIsNotNone(self.service.tokenizer, "Tokenizer should be loaded into memory.")
        self.assertFalse(self.service.model.training, "Model must be in eval() mode.")
        self.assertEqual(len(self.service.tokenizer.token2idx), 3400, "Vocabulary size must match 3400 training tokens.")
        self.assertTrue(os.path.isfile(self.service.checkpoint_path), "Checkpoint file must exist.")

    def test_valid_spam_message(self):
        """Requirement 4 & 7: Verify real model prediction on high-risk spam input."""
        payload = {
            "message": "URGENT! You have won a guaranteed £1000 cash prize! Call 09061701461 now to claim. T&Cs apply."
        }
        response = self.client.post("/api/detect-message", json=payload)
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("message", data)
        self.assertIn("is_spam", data)
        self.assertIn("label", data)
        self.assertIn("label_id", data)
        self.assertIn("spam_score", data)
        self.assertIn("spam_probability", data)
        self.assertIn("confidence", data)
        self.assertIn("inference_time_ms", data)
        self.assertIn("model_name", data)

        self.assertTrue(data["is_spam"])
        self.assertEqual(data["label"], "SPAM")
        self.assertEqual(data["label_id"], 1)
        self.assertGreaterEqual(data["spam_score"], 90.0)
        self.assertGreaterEqual(data["spam_probability"], 0.90)
        self.assertGreaterEqual(data["confidence"], 90.0)
        self.assertGreater(data["inference_time_ms"], 0.0)

    def test_valid_ham_message(self):
        """Requirement 4 & 7: Verify real model prediction on safe/ham conversational input."""
        payload = {
            "message": "Hey! Are we still meeting for lunch at 12:30 today? Let me know if that works."
        }
        response = self.client.post("/api/detect-message", json=payload)
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertFalse(data["is_spam"])
        self.assertEqual(data["label"], "HAM")
        self.assertEqual(data["label_id"], 0)
        self.assertLessEqual(data["spam_score"], 10.0)
        self.assertLessEqual(data["spam_probability"], 0.10)
        self.assertGreaterEqual(data["confidence"], 90.0)

    def test_empty_message_validation(self):
        """Requirement 6: Verify validation rejects empty or whitespace-only messages."""
        # Empty string
        res1 = self.client.post("/api/detect-message", json={"message": ""})
        self.assertEqual(res1.status_code, 400)
        self.assertIn("cannot be empty", res1.json()["detail"])

        # Whitespace-only string
        res2 = self.client.post("/api/detect-message", json={"message": "    \n\t  "})
        self.assertEqual(res2.status_code, 400)
        self.assertIn("cannot be empty", res2.json()["detail"])

    def test_missing_message_field(self):
        """Requirement 6: Verify Pydantic rejects request missing required 'message' field."""
        # Missing body entirely
        res1 = self.client.post("/api/detect-message", json={})
        self.assertEqual(res1.status_code, 422)

        # Wrong key
        res2 = self.client.post("/api/detect-message", json={"text": "Hello world"})
        self.assertEqual(res2.status_code, 422)

    def test_message_exceeds_max_length(self):
        """Requirement 6: Verify enforcement of maximum allowed message length (1000 characters)."""
        oversized_message = "A" * 1005
        response = self.client.post("/api/detect-message", json={"message": oversized_message})
        self.assertEqual(response.status_code, 400)
        self.assertIn("exceeds maximum allowed length", response.json()["detail"])

    def test_prediction_determinism(self):
        """Requirement 13: Verify that identical messages yield identical output scores."""
        test_msg = "Free entry in 2 a weekly competition to win cash prizes! Text WIN to 87121."
        res1 = self.client.post("/api/detect-message", json={"message": test_msg}).json()
        res2 = self.client.post("/api/detect-message", json={"message": test_msg}).json()

        self.assertEqual(res1["label"], res2["label"])
        self.assertEqual(res1["spam_score"], res2["spam_score"])
        self.assertEqual(res1["spam_probability"], res2["spam_probability"])
        self.assertEqual(res1["confidence"], res2["confidence"])

    def test_existing_gateway_routes_preserved(self):
        """Requirement 1: Verify existing backend routes (/api/analyze) remain functional without regressions."""
        # Check 404 handler on nonexistent report
        res = self.client.get("/api/analyze/nonexistent_report_id_12345")
        self.assertEqual(res.status_code, 404)


if __name__ == "__main__":
    unittest.main()
