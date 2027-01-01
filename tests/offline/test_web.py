"""Local integration tests. No credentials, network, camera or model required."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.auth import refresh_session
from src.services.assessment_pipeline import normalize
from src.simple_evaluator import SimpleEvaluator
from src.web_api import create_app


class Web(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.dict(os.environ, {
            "DEFAULT_ADMIN_PASSWORD": "", "YOGA_TEST_MODE": "1",
            "YOGA_DB_PATH": str(self.root / "test.db"), "YOGA_FEEDBACK": "rules",
            "YOGA_UPLOAD_DIR": str(self.root / "uploads"), "YOGA_CORS_ORIGINS": "",
        }))
        app = create_app()
        app.testing = True
        self.ctx = app.config["YOGA_CONTEXT"]
        self.client = app.test_client()

    def register(self, name="alice"):
        res = self.client.post("/api/auth/register", json={
            "username": name, "email": name + "@example.org", "password": "fixture-only"})
        self.assertEqual(res.status_code, 200)
        return {"Authorization": "Bearer " + res.json["access_token"]}, res.json["refresh_token"]

    def upload(self, headers, name="测试.mp4", pose="Downward Dog"):
        return self.client.post("/api/assessment/upload", headers=headers,
                                data={"video": (BytesIO(b"fixture"), name), "pose_name": pose})

    def test_demo(self):
        with self.client.get("/") as page:
            self.assertIn(b"/ui/js/app.js", page.data)
        before = self.client.get("/api/stats").json
        a, b = [self.client.get(f"/api/demo?bend={x}").json for x in (0, 12)]
        self.assertTrue(a["synthetic"])
        self.assertGreater(a["angle_data"]["mean"]["left_knee"], b["angle_data"]["mean"]["left_knee"])
        self.assertGreater(a["total_score"], b["total_score"])
        self.assertEqual(before, self.client.get("/api/stats").json)
        for x in ("-1", "nan", "13"):
            self.assertEqual(self.client.get("/api/demo?bend=" + x).status_code, 400)

    def test_auth(self):
        self.assertIsNone(self.ctx.db.get_user_by_username("admin"))
        for data in ([1], {"username": 42}, {}):
            self.assertEqual(self.client.post("/api/auth/register", json=data).status_code, 400)
        headers, token = self.register()
        self.assertEqual(self.client.get("/api/users", headers=headers).status_code, 403)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 200)
        self.client.post("/api/auth/logout", headers=headers, json={"refresh_token": token})
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)
        self.assertIsNone(refresh_session(token))

    def test_single_use_refresh(self):
        _, token = self.register()
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(map(bool, pool.map(refresh_session, [token, token]))), 1)

    def test_upload(self):
        self.assertEqual(self.upload({}).status_code, 401)
        headers, _ = self.register()
        with self.ctx.worker_slot:
            self.assertEqual(self.upload(headers).status_code, 429)
        for name, pose in (("a.exe", "Tree Pose"), ("a.mp4", "Cat Cow Pose")):
            self.assertEqual(self.upload(headers, name, pose).status_code, 400)
        response = self.upload(headers)
        self.assertEqual(response.status_code, 202)
        self.assertTrue(self.ctx.worker_slot.acquire(timeout=5))
        self.ctx.worker_slot.release()
        url = "/api/assessment/" + str(response.json["id"]) + "/result"
        self.assertEqual(self.client.get(url, headers=headers).json["total_score"], 88)
        history = self.client.get("/api/user/assessments", headers=headers).json
        self.assertEqual(history[0]["model_used"], "test_mode")
        self.assertNotIn("video_path", history[0])
        self.assertFalse(list(self.root.rglob("*.mp4")))
        other, _ = self.register("bob")
        self.assertEqual(self.client.get(url, headers=other).status_code, 403)
        self.assertEqual(self.client.get("/api/user/assessments", headers=other).json, [])

    def test_partial_file_cleanup(self):
        self.ctx.upload_storage.max_size_bytes = 2
        self.assertEqual(self.upload(self.register()[0]).status_code, 400)
        self.assertFalse(list(self.root.rglob("*.mp4")))


class Scoring(unittest.TestCase):
    def test_valid_zero_and_invalid_scores(self):
        data = dict(score=dict(accuracy=0, stability=0, coordination=0), problems=[], suggestions=[])
        self.assertEqual(normalize(data, {}, "test")["total_score"], 0)
        for bad in (float("nan"), 41, -1, True, "0"):
            data["score"]["accuracy"] = bad
            with self.assertRaises(ValueError):
                normalize(data, {}, "test")

    def test_mirrored_knees(self):
        ev = SimpleEvaluator()
        targets = {"angles": {"前腿膝关节": (90, 100), "后腿膝关节": (170, 180)}}
        for left, right in [(95, 175), (175, 95)]:
            stats = {"mean": {"left_knee": left, "right_knee": right}}
            self.assertEqual(ev._calculate_accuracy(stats, targets), 40)
            self.assertEqual(ev._identify_problems(stats, targets), [])
