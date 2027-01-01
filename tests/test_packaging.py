import unittest
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.9 and 3.10
    tomllib = None

import caesar

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


@unittest.skipIf(tomllib is None, "tomllib requires Python 3.11 or newer")
class PackagingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pyproject = tomllib.loads(
            (REPOSITORY_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )
        cls.project = cls.pyproject["project"]

    def test_project_metadata(self):
        self.assertEqual(self.project["name"], "caesar-cipher-toolkit")
        self.assertEqual(self.project["requires-python"], ">=3.9")
        self.assertEqual(self.project["dependencies"], [])
        self.assertEqual(self.project["readme"], "README.md")
        self.assertTrue((REPOSITORY_ROOT / self.project["readme"]).is_file())

    def test_version_is_dynamic_and_points_at_package_attribute(self):
        self.assertIn("version", self.project["dynamic"])
        self.assertEqual(
            self.pyproject["tool"]["setuptools"]["dynamic"]["version"],
            {"attr": "caesar.__version__"},
        )
        self.assertRegex(caesar.__version__, r"^\d+\.\d+\.\d+$")

    def test_console_script_points_at_cli_main(self):
        self.assertEqual(self.project["scripts"], {"caesar": "caesar.cli:main"})
        from caesar.cli import main

        self.assertTrue(callable(main))

    def test_setuptools_packages_include_the_caesar_package(self):
        self.assertEqual(self.pyproject["tool"]["setuptools"]["packages"], ["caesar"])

    def test_py_typed_marker_is_present(self):
        self.assertTrue((REPOSITORY_ROOT / "caesar" / "py.typed").is_file())
        self.assertIn(
            "py.typed",
            self.pyproject["tool"]["setuptools"]["package-data"]["caesar"],
        )

    def test_package_modules_exist(self):
        for module in ("__init__.py", "__main__.py", "alphabets.py", "cipher.py",
                       "scoring.py", "cli.py"):
            with self.subTest(module=module):
                self.assertTrue((REPOSITORY_ROOT / "caesar" / module).is_file())


if __name__ == "__main__":
    unittest.main()
