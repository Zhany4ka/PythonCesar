import io
import tempfile
import unittest
from pathlib import Path

from caesar.cli import main


class InterruptingStdin(io.StringIO):
    def read(self, *args, **kwargs):
        raise KeyboardInterrupt


class InterruptingStream(io.StringIO):
    def write(self, *args, **kwargs):
        raise KeyboardInterrupt

    def flush(self, *args, **kwargs):
        raise KeyboardInterrupt


class BrokenPipeStream(io.StringIO):
    """A text stream whose reader has already gone away."""

    def write(self, *args, **kwargs):
        raise BrokenPipeError(32, "Broken pipe")

    def flush(self, *args, **kwargs):
        raise BrokenPipeError(32, "Broken pipe")


def run_cli(args, stdin_text="", stdout=None):
    stdin = io.StringIO(stdin_text)
    stdout = io.StringIO() if stdout is None else stdout
    stderr = io.StringIO()
    code = main(args, stdin=stdin, stdout=stdout, stderr=stderr)
    return code, stderr.getvalue()


class BrokenPipeTests(unittest.TestCase):
    def test_closed_reader_is_not_reported_as_an_error(self):
        code, err = run_cli(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en"],
            stdout=BrokenPipeStream(),
        )
        self.assertEqual((code, err), (0, ""))

    def test_broken_pipe_while_writing_many_lines_is_harmless(self):
        code, err = run_cli(
            ["brute", "KHOOR", "--lang", "en"],
            stdout=BrokenPipeStream(),
        )
        self.assertEqual((code, err), (0, ""))

    def test_broken_pipe_while_writing_json_is_harmless(self):
        code, err = run_cli(
            ["analyze", "AABBCC", "--lang", "en", "--json"],
            stdout=BrokenPipeStream(),
        )
        self.assertEqual((code, err), (0, ""))

    def test_output_file_is_still_written_when_stdout_is_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "out.txt"
            code, err = run_cli(
                ["encrypt", "HELLO", "--shift", "3", "--lang", "en",
                 "--output", str(target)],
                stdout=BrokenPipeStream(),
            )
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(target.read_text(encoding="utf-8"), "KHOOR")

    def test_broken_pipe_while_writing_detect_output_is_harmless(self):
        code, err = run_cli(
            ["detect", "KHOOR ZRUOG", "--lang", "en"],
            stdout=BrokenPipeStream(),
        )
        self.assertEqual((code, err), (0, ""))


class KeyboardInterruptTests(unittest.TestCase):
    def test_interrupt_while_reading_stdin_returns_130(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        code = main(
            ["encrypt", "--shift", "3", "--lang", "en"],
            stdin=InterruptingStdin(),
            stdout=stdout,
            stderr=stderr,
        )
        self.assertEqual(code, 130)
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "error: interrupted\n")

    def test_interrupt_while_writing_stdout_returns_130(self):
        stderr = io.StringIO()
        code = main(
            ["encrypt", "HELLO", "--shift", "3", "--lang", "en"],
            stdin=io.StringIO(""),
            stdout=InterruptingStream(),
            stderr=stderr,
        )
        self.assertEqual(code, 130)
        self.assertEqual(stderr.getvalue(), "error: interrupted\n")

    def test_interrupt_while_reading_leaves_no_output_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "out.txt"
            stderr = io.StringIO()
            code = main(
                ["encrypt", "--shift", "3", "--lang", "en", "--output", str(target)],
                stdin=InterruptingStdin(),
                stdout=io.StringIO(),
                stderr=stderr,
            )
            self.assertEqual(code, 130)
            self.assertFalse(target.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
