import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from arcgeo.main import build_parser, run


class PortalTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.enterContext(contextlib.chdir(self.directory.name))
        self.enterContext(patch.dict(os.environ))
        os.environ.pop("ARCGEO_PORTAL", None)

    def test_dotenv_default(self):
        Path(".env").write_text('ARCGEO_PORTAL="https://example.org/portal" # local\n')
        self.assertEqual(build_parser().parse_args([]).portal_url, "https://example.org/portal")

    def test_environment_overrides_dotenv(self):
        Path(".env").write_text("ARCGEO_PORTAL=https://file.example/portal\n")
        os.environ["ARCGEO_PORTAL"] = "https://env.example/portal"
        self.assertEqual(build_parser().parse_args([]).portal_url, os.environ["ARCGEO_PORTAL"])

    def test_cli_overrides_default_and_keeps_alias(self):
        Path(".env").write_text("ARCGEO_PORTAL=https://file.example/portal\n")
        os.environ["ARCGEO_PORTAL"] = "https://env.example/portal"
        for flag in ("--portal", "--portal-url"):
            with self.subTest(flag=flag):
                args = build_parser().parse_args([flag, "https://cli.example/portal"])
                self.assertEqual(args.portal_url, "https://cli.example/portal")

    def test_missing_or_empty_portal_shows_help_without_connecting(self):
        for value in (None, "", "   "):
            with self.subTest(value=value):
                if value is not None:
                    Path(".env").write_text(f'ARCGEO_PORTAL="{value}"\n')
                with patch("arcgeo.main.connect") as connect:
                    with contextlib.redirect_stdout(io.StringIO()) as output:
                        with contextlib.redirect_stderr(io.StringIO()):
                            self.assertEqual(run(["--username", "someone"]), 2)
                    self.assertIn("usage: arcgeo", output.getvalue())
                    self.assertIn("--portal", output.getvalue())
                    connect.assert_not_called()

    def test_selected_portal_is_used(self):
        with patch("arcgeo.main.connect") as connect:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run(["--portal", "https://cli.example/portal"]), 0)
            self.assertEqual(connect.call_args.kwargs["portal_url"], "https://cli.example/portal")

    def test_help_ignores_invalid_dotenv(self):
        Path(".env").write_bytes(b"# caf\xe9\n")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as result:
                run(["--help"])
        self.assertEqual(result.exception.code, 0)
        self.assertIn("--portal", output.getvalue())

    def test_overrides_do_not_read_dotenv(self):
        Path(".env").write_bytes(b"# caf\xe9\n")
        for flag in ("--portal", "--portal-url", None):
            with self.subTest(flag=flag):
                argv = [flag, "https://override.example/portal"] if flag else []
                if flag is None:
                    os.environ["ARCGEO_PORTAL"] = "https://override.example/portal"
                with patch("arcgeo.main.dotenv_values") as read_dotenv:
                    with patch("arcgeo.main.connect") as connect:
                        with contextlib.redirect_stdout(io.StringIO()):
                            self.assertEqual(run(argv), 0)
                        self.assertEqual(connect.call_args.kwargs["portal_url"], "https://override.example/portal")
                    read_dotenv.assert_not_called()

    def test_invalid_dotenv_reports_cli_error(self):
        Path(".env").write_bytes(b"# caf\xe9\n")
        with patch("arcgeo.main.connect") as connect:
            with contextlib.redirect_stderr(io.StringIO()) as output:
                with self.assertRaises(SystemExit) as result:
                    run([])
            self.assertEqual(result.exception.code, 2)
            self.assertIn("Cannot read .env", output.getvalue())
            connect.assert_not_called()

    def test_unreadable_dotenv_reports_cli_error(self):
        with patch("builtins.open", side_effect=PermissionError):
            with contextlib.redirect_stderr(io.StringIO()) as output:
                with self.assertRaises(SystemExit) as result:
                    run([])
            self.assertEqual(result.exception.code, 2)
            self.assertIn("Cannot read .env", output.getvalue())


if __name__ == "__main__":
    unittest.main()
