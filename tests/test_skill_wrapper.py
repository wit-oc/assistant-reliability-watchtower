from __future__ import annotations

import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path


WRAPPER_PATH = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "assistant-reliability-watchtower"
    / "scripts"
    / "arw_skill.py"
)
SPEC = importlib.util.spec_from_file_location("arw_skill_wrapper", WRAPPER_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SkillWrapperTests(unittest.TestCase):
    def test_resolve_repo_root_accepts_explicit_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(tmp) / "repo"
            (repo_root / "arw").mkdir(parents=True)
            (repo_root / "arw" / "run.py").write_text("# stub\n", encoding="utf-8")
            (repo_root / "Makefile").write_text("all:\n\t@true\n", encoding="utf-8")

            resolved = MODULE._resolve_repo_root(str(repo_root))

            self.assertEqual(resolved, repo_root.resolve())

    def test_resolve_repo_root_uses_environment_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(tmp) / "repo"
            (repo_root / "arw").mkdir(parents=True)
            (repo_root / "arw" / "run.py").write_text("# stub\n", encoding="utf-8")
            (repo_root / "Makefile").write_text("all:\n\t@true\n", encoding="utf-8")

            previous = os.environ.get(MODULE.REPO_ROOT_ENV)
            os.environ[MODULE.REPO_ROOT_ENV] = str(repo_root)
            try:
                resolved = MODULE._resolve_repo_root("")
            finally:
                if previous is None:
                    os.environ.pop(MODULE.REPO_ROOT_ENV, None)
                else:
                    os.environ[MODULE.REPO_ROOT_ENV] = previous

            self.assertEqual(resolved, repo_root.resolve())

    def test_load_config_resolves_relative_to_repo_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(tmp) / "repo"
            config_dir = repo_root / "configs"
            config_dir.mkdir(parents=True)
            config_path = config_dir / "arw.json"
            config_path.write_text(json.dumps({"expected_recipient": "dry-run:test"}), encoding="utf-8")

            loaded = MODULE._load_config("configs/arw.json", repo_root)

            self.assertEqual(loaded["expected_recipient"], "dry-run:test")

    def test_parse_last_line_paths_returns_expected_parts(self) -> None:
        output = "first line\nartifacts/arw/a.json artifacts/arw/a.md\n"

        parsed = MODULE._parse_last_line_paths(output, expected_parts=2)

        self.assertEqual(parsed, ["artifacts/arw/a.json", "artifacts/arw/a.md"])


if __name__ == "__main__":
    unittest.main()
