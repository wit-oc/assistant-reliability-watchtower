from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from arw.run import _resolve_scoped_out_dir


class OutDirScopeTests(unittest.TestCase):
    def test_default_artifacts_path_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                allowed = _resolve_scoped_out_dir("artifacts/arw")
                self.assertEqual(allowed, (Path(tmp) / "artifacts" / "arw").resolve())
            finally:
                os.chdir(cwd)

    def test_subdirectory_under_artifacts_arw_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                allowed = _resolve_scoped_out_dir("artifacts/arw/daily")
                self.assertEqual(allowed, (Path(tmp) / "artifacts" / "arw" / "daily").resolve())
            finally:
                os.chdir(cwd)

    def test_path_outside_artifacts_arw_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                with self.assertRaises(ValueError):
                    _resolve_scoped_out_dir("artifacts")
            finally:
                os.chdir(cwd)

    def test_parent_directory_escape_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                with self.assertRaises(ValueError):
                    _resolve_scoped_out_dir("artifacts/arw/../../outside")
            finally:
                os.chdir(cwd)

    def test_absolute_path_under_scoped_root_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                absolute = str((Path(tmp) / "artifacts" / "arw" / "reports").resolve())
                allowed = _resolve_scoped_out_dir(absolute)
                self.assertEqual(allowed, Path(absolute))
            finally:
                os.chdir(cwd)


if __name__ == "__main__":
    unittest.main()
