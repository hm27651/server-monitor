import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from master.agent_upload import daily_summary, format_gpu_list, format_gpu_usage, review_failed


class CoverageTest(unittest.TestCase):
    def test_previous_day_duplicates_and_rerun(self):
        with tempfile.TemporaryDirectory() as root, patch("builtins.print") as output:
            data = Path(root)
            uploaded = data / "uploaded"
            uploaded.mkdir()
            for name, node, day in [("a", "local", "02"), ("b", "local", "02"), ("c", "remote", "01")]:
                (uploaded / f"data_{name}.json").write_text(json.dumps({
                    "node_name": node, "timestamp": f"2026-12-{day}T09:30:00"
                }))
            args = data, ["local", "remote"], "2026-12-02"
            self.assertFalse(daily_summary(*args, False))
            output.assert_called_with("2026-12-02 当日采集 1/2，上传成功 1/2")
            pending = data / "data_new.json"
            pending.write_text('{"node_name":"remote","timestamp":"2026-12-02T09:32:00"}')
            self.assertTrue(daily_summary(*args, True))
            self.assertFalse(daily_summary(*args, False))
            pending.rename(uploaded / pending.name)
            self.assertTrue(daily_summary(*args, False))

    def test_gpu_errors_are_visible(self):
        value = [{"error": "GPU驱动版本不匹配"}]
        self.assertEqual(format_gpu_list(value), "GPU驱动版本不匹配")
        self.assertEqual(format_gpu_usage(value), "GPU驱动版本不匹配")


class FailedReviewTest(unittest.TestCase):
    def test_retry_requires_confirmed_absence(self):
        with tempfile.TemporaryDirectory() as root:
            data = Path(root)
            failed = data / "failed"
            failed.mkdir()
            path = failed / "data_a.json"
            path.write_text('{"node_name":"a","timestamp":"2026-12-02T09:32:00"}')
            with patch("master.agent_upload.ensure_feishu_access_token", return_value=True), \
                 patch("master.agent_upload.feishu_api_call") as search, \
                 patch("master.agent_upload.upload_single_server", return_value=(True, "a", "id")) as upload:
                self.assertTrue(review_failed(data, False, None))
                search.assert_not_called()
                search.return_value = (503, {})
                self.assertFalse(review_failed(data, False, path.name))
                search.return_value = (200, {"code": 0, "data": {"items": [{"record_id": "id"}]}})
                self.assertTrue(review_failed(data, False, path.name))
                upload.assert_not_called()
                search.return_value = (200, {"code": 0, "data": {"items": []}})
                self.assertTrue(review_failed(data, True, None))
                upload.assert_not_called()
                self.assertTrue(review_failed(data, False, path.name))
                upload.assert_called_once()
                self.assertTrue((data / "uploaded" / path.name).exists())
