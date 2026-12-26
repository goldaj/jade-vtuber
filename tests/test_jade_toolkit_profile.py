"""Exercise Jade's optional adapter using synthetic inputs only, without any other project."""
from pathlib import Path
import tempfile
import unittest
import zipfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / "PREVIEW_NOT_FOR_PUBLICATION.txt").is_file() and not (ROOT / "android").exists():
    raise unittest.SkipTest("The source preview excludes both Android and local toolkit adapters")

from tools import check_toolkit as profile


class ToolkitProfileTests(unittest.TestCase):
    def test_no_clone_never_tries_git_or_launches_a_tool(self):
        with patch.dict(profile.os.environ, {"AGENT_TOOLKIT_DIR": ""}), \
                patch.object(profile.subprocess, "run") as run:
            with self.assertRaisesRegex(SystemExit, "AGENT_TOOLKIT_DIR"):
                profile.main()
            run.assert_not_called()

    def test_changed_source_is_rejected_before_comparison(self):
        # The empty file's Git object ID is independent of the checkout and platform.
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(profile, "SOURCES", {"probe.py": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"}):
            source = Path(tmp) / "probe.py"
            source.touch()
            profile.check_sources(Path(tmp))
            source.write_text("changed", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "probe.py"):
                profile.check_sources(Path(tmp))

    def test_permissive_checker_cannot_pass_apk_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "missing"):
                profile.check_apk(lambda *_: None, Path(tmp))

    def test_presence_alone_cannot_validate_changed_contents(self):
        def check_names(path, profile):
            with zipfile.ZipFile(path) as archive:
                if not set(profile["sha256"]).issubset(archive.namelist()):
                    raise ValueError("missing")

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "changed"):
                profile.check_apk(check_names, Path(tmp))

    def test_rejecting_every_archive_also_fails(self):
        def reject(*_):
            raise ValueError("simulated failure")

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "for valid"):
                profile.check_apk(reject, Path(tmp))
