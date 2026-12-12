"""Tests for make_submission.py. Run from the repo root:

    python -m unittest test_make_submission -v
"""

import tempfile
import unittest
import zipfile
from pathlib import Path

import make_submission as ms


class ZipNameTest(unittest.TestCase):
    def test_group_is_zero_padded_and_names_joined(self):
        self.assertEqual(ms.zip_name("7", ["Santos", "Reyes", "Cruz"]),
                         "Group07-Santos-Reyes-Cruz.zip")
        self.assertEqual(ms.zip_name("12", ["Santos"]), "Group12-Santos.zip")

    def test_spaces_inside_a_family_name_are_removed(self):
        self.assertEqual(ms.zip_name("07", ["Dela Cruz", "Reyes"]),
                         "Group07-DelaCruz-Reyes.zip")

    def test_bad_input_is_refused(self):
        for group, names in [("XX", ["Santos"]), ("07", []), ("07", ["../evil"])]:
            with self.assertRaises(ValueError):
                ms.zip_name(group, names)


class ExclusionTest(unittest.TestCase):
    def test_caches_and_junk_are_excluded(self):
        for path in ["Source Code/__pycache__/x.pyc", "Source Code/a/b.pyc",
                     "Source Code/.pytest_cache/v", "Source Code/.DS_Store",
                     "Source Code/.venv/bin/python", "Project Documentation/.gitkeep"]:
            self.assertTrue(ms.is_excluded(path), path)

    def test_program_files_are_kept(self):
        for path in ["Source Code/main.py", "Source Code/samples/clear_day.csv",
                     "Source Code/Instructions.txt", "Project Documentation/doc.pdf"]:
            self.assertFalse(ms.is_excluded(path), path)


class BuildTest(unittest.TestCase):
    def _fake_repo(self, root):
        (root / "Source Code" / "pkg" / "__pycache__").mkdir(parents=True)
        (root / "Source Code" / "main.py").write_text("print('hi')\n")
        (root / "Source Code" / "pkg" / "__pycache__" / "m.cpython-310.pyc").write_bytes(b"x")
        (root / "Source Code" / "venv").mkdir()
        (root / "Source Code" / "venv" / "pyvenv.cfg").write_text("")
        (root / "Project Documentation").mkdir()
        (root / "Project Documentation" / ".gitkeep").write_text("")
        (root / "link.txt").write_text("VIDEO LINK: (to be added)\n")
        (root / "GLOSSARY.md").write_text("not submitted\n")
        (root / "docs").mkdir()
        (root / "docs" / "x.md").write_text("not submitted\n")

    def test_zip_holds_only_the_three_items_and_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fake_repo(root)
            zip_path, _entries, warnings = ms.build("7", ["Santos", "Reyes"], root=root)
            self.assertEqual(zip_path.name, "Group07-Santos-Reyes.zip")
            with zipfile.ZipFile(zip_path) as archive:
                names = sorted(archive.namelist())
                for info in archive.infolist():
                    if info.is_dir():  # folders must unzip as readable directories
                        self.assertEqual((info.external_attr >> 16) & 0o777, 0o755)
            self.assertEqual(names, ["Project Documentation/", "Source Code/",
                                     "Source Code/main.py", "link.txt"])
            self.assertEqual(len(warnings), 2)  # no document, placeholder link

    def test_no_warnings_when_finished(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fake_repo(root)
            (root / "Project Documentation" / "Documentation.docx").write_bytes(b"doc")
            (root / "link.txt").write_text("https://youtu.be/example\n")
            self.assertEqual(ms.check_warnings(root), [])


if __name__ == "__main__":
    unittest.main()
