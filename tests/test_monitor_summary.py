import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from master.agent_upload import daily_summary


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
