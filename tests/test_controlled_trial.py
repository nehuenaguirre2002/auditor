import pathlib
import unittest


class ControlledTrialWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = pathlib.Path(__file__).resolve().parents[1]
        cls.workflow = (
            cls.root / ".github" / "workflows" / "auditor_cloud.yml"
        ).read_text(encoding="utf-8")

    def test_schedule_and_manual_dispatch_keep_their_write_policy(self):
        self.assertIn('cron: "*/15 * * * *"', self.workflow)
        self.assertIn("default: false", self.workflow)
        self.assertIn("github.event_name == 'schedule'", self.workflow)
        self.assertIn("inputs.confirmar_escrituras", self.workflow)
        self.assertIn("AUDITOR_DRY_RUN:", self.workflow)
        self.assertIn("AUDITOR_ALLOW_WRITES:", self.workflow)

    def test_post_sync_dispatch_is_limited_to_the_scraper_repository(self):
        self.assertIn("repository_dispatch:", self.workflow)
        self.assertIn("types: [scraper_sync_completed]", self.workflow)
        self.assertIn(
            "github.event.client_payload.source_repo == "
            "'nehuenaguirre1997-blip/scraper-normalizador-cloud-test'",
            self.workflow,
        )
        self.assertIn(
            "github.event.client_payload.confirmar_escrituras == true",
            self.workflow,
        )
        self.assertIn(
            "github.event.action == 'scraper_sync_completed'",
            self.workflow,
        )

    def test_validation_job_is_required_before_auditing(self):
        self.assertIn("needs: validar-codigo", self.workflow)

    def test_worker_honors_the_configured_round_limit(self):
        source = (self.root / "main_auditor.py").read_text(encoding="utf-8")
        self.assertIn(
            "AUDITOR_MAX_RONDAS > 0 and ronda >= AUDITOR_MAX_RONDAS",
            source,
        )
        self.assertIn("Se alcanzó el máximo de", source)


if __name__ == "__main__":
    unittest.main()
