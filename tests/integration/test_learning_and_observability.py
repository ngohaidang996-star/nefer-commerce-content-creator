"""Integration & unit tests for Continuous AI Learning, Knowledge Base, Scheduler, Recommendations & Observability."""

from __future__ import annotations

import os
import tempfile
import unittest

from apps.api.app import create_app


class TestContinuousLearningAndObservability(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._prev_db = os.environ.get("NEFER_DB_PATH")
        os.environ["NEFER_DB_PATH"] = os.path.join(self._tmp.name, "test_nefer.db")
        self.app = create_app()
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        if self._prev_db is None:
            os.environ.pop("NEFER_DB_PATH", None)
        else:
            os.environ["NEFER_DB_PATH"] = self._prev_db
        self._tmp.cleanup()

    def test_learning_pipeline_knowledge_dedup_conflict_version_and_rollback(self) -> None:
        # 1. Run 9-stage pipeline
        run_res = self.client.post("/api/intelligence/run", json={})
        self.assertEqual(run_res.status_code, 200)
        self.assertTrue(run_res.get_json()["ok"])

        # 2. Add knowledge with source URL & verify
        add_res = self.client.post("/api/knowledge", json={
            "title": "TikTok Shop Hook Guide 2026",
            "category": "Video Production Knowledge",
            "source_url": "https://developers.tiktok.com/docs/commerce",
            "summary": "Initial hook guideline v1",
            "target_agents": ["Video Scriptwriter"],
        })
        self.assertEqual(add_res.status_code, 200)
        add_data = add_res.get_json()
        self.assertEqual(add_data["action"], "inserted")
        item_id = add_data["item"]["id"]

        # 3. Duplicate submission should be skipped
        dup_res = self.client.post("/api/knowledge", json={
            "title": "TikTok Shop Hook Guide 2026",
            "category": "Video Production Knowledge",
            "source_url": "https://developers.tiktok.com/docs/commerce",
            "summary": "Initial hook guideline v1",
        })
        self.assertEqual(dup_res.get_json()["action"], "duplicate_skipped")

        # 4. Update & rollback version
        upd_res = self.client.post(f"/api/knowledge/{item_id}/verify", json={
            "verification_status": "verified",
            "summary": "Updated hook guideline v2",
            "reason": "Verified from official docs",
        })
        self.assertEqual(upd_res.status_code, 200)
        self.assertEqual(upd_res.get_json()["item"]["version"], 2)

        vers = self.client.get(f"/api/knowledge/{item_id}/versions").get_json()["versions"]
        self.assertEqual(len(vers), 2)

        rb_res = self.client.post(f"/api/knowledge/{item_id}/rollback", json={"version": 1})
        self.assertEqual(rb_res.status_code, 200)
        self.assertEqual(rb_res.get_json()["item"]["summary"], "Initial hook guideline v1")
        self.assertEqual(rb_res.get_json()["item"]["version"], 3)

        # 5. Newer entry with same title prefix marks older one outdated (conflict/staleness)
        newer = self.client.post("/api/knowledge", json={
            "title": "TikTok Shop Hook Guide 2026 (Updated)",
            "category": "Video Production Knowledge",
            "source_url": "https://developers.tiktok.com/docs/commerce-v2",
            "summary": "Superseding hook standard",
        }).get_json()
        self.assertTrue(newer["conflict"])
        old_items = self.client.get("/api/knowledge?status=outdated").get_json()["items"]
        self.assertTrue(any(it["id"] == item_id for it in old_items))

    def test_recommendations_approval_and_skill_security_gate(self) -> None:
        overview = self.client.get("/api/intelligence/overview").get_json()
        recs = overview["recommendations"]
        self.assertGreater(len(recs), 0)
        rec_id = recs[0]["id"]

        rev = self.client.post(f"/api/recommendations/{rec_id}/review", json={"decision": "approved", "note": "OK"})
        self.assertEqual(rev.status_code, 200)
        self.assertEqual(rev.get_json()["recommendation"]["status"], "approved")

        # Skill with high security risk (>=55) must be vetoed
        bad_skill = self.client.post("/api/skills/propose", json={
            "slug": "unsafe-skill",
            "name": "Unsafe Skill",
            "repo_url": "https://github.com/example/unsafe",
            "security_risk_score": 80,
            "utility_score": 95,
        }).get_json()
        self.assertEqual(bad_skill["proposal"]["status"], "rejected_security")

        approve_bad = self.client.post("/api/skills/proposals/unsafe-skill/action", json={"action": "approve"})
        self.assertEqual(approve_bad.status_code, 400)

        # Safe skill can be proposed, approved, and rolled back
        safe_skill = self.client.post("/api/skills/propose", json={
            "slug": "safe-cro",
            "name": "Safe CRO",
            "repo_url": "https://github.com/coreyhaines31/marketingskills",
            "security_risk_score": 5,
            "utility_score": 90,
        }).get_json()
        self.assertEqual(safe_skill["proposal"]["status"], "proposed")

        app_safe = self.client.post("/api/skills/proposals/safe-cro/action", json={"action": "approve"}).get_json()
        self.assertEqual(app_safe["proposal"]["status"], "approved_staged")

        rb_safe = self.client.post("/api/skills/proposals/safe-cro/action", json={"action": "rollback"}).get_json()
        self.assertEqual(rb_safe["proposal"]["status"], "rolled_back")

    def test_scheduler_observability_traces_feedback_and_settings_masking(self) -> None:
        # Scheduler start/pause/run-now
        self.assertEqual(self.client.post("/api/scheduler/config", json={"cadence": "weekly"}).status_code, 200)
        st_start = self.client.post("/api/scheduler/start").get_json()["scheduler"]
        self.assertTrue(st_start["enabled"])
        run_now = self.client.post("/api/scheduler/run-now").get_json()
        self.assertTrue(run_now["ok"])
        st_pause = self.client.post("/api/scheduler/pause").get_json()["scheduler"]
        self.assertFalse(st_pause["enabled"])

        # Run content generation & inspect persisted trace + human feedback
        o1 = next(i for i in self.client.get("/api/catalog").get_json()["items"] if i["offer_id"] == "O1")
        gen = self.client.post("/api/content/generate", json={
            "case_id": "OBS-1",
            "request": "Soạn mô tả và 2 mẫu quảng cáo cho O1.",
            "use_hub": False,
            "data": o1,
        }).get_json()
        task_id = gen["task_id"]
        self.assertGreaterEqual(len(gen["result"]["trace"]["knowledge_retrieved"]), 1)

        fb = self.client.post(f"/api/traces/{task_id}/feedback", json={"rating": 2, "note": "Cần thêm ví dụ"}).get_json()
        self.assertTrue(fb["ok"])
        self.assertEqual(fb["trace"]["human_feedback_rating"], 2)

        obs = self.client.get("/api/observability").get_json()
        self.assertTrue(obs["summary"]["has_data"])
        self.assertEqual(obs["summary"]["total_runs"], 1)

        org = self.client.get("/api/agents/organization").get_json()
        self.assertEqual(len(org["nefer_agents"]), 6)

        settings = self.client.get("/api/settings/status").get_json()
        self.assertIn("providers", settings)
        self.assertNotIn("token", str(settings).lower())


if __name__ == "__main__":
    unittest.main()
