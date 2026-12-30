"""The comparison with an implementation of another author: frozen inputs and differences. No database."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import independent as n
import pandas as pd
from test_structure import walk


class Comparison(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, value in (("FOLDER", Path(tmp.name)), ("SERIES", [("AAAUSDT", "1d")]), ("HASHES", {})):
            self.addCleanup(setattr, n, name, getattr(n, name))
            setattr(n, name, value)
        for folder in ("input", "output"):
            (n.FOLDER / folder).mkdir()
        self.input, self.output = (n.FOLDER / f / "AAAUSDT_1d.csv" for f in ("input", "output"))
        walk(400).assign(open_time_utc=pd.date_range("2024-01-01", periods=400).strftime("%Y-%m-%d %H:%M"))[list(n.INPUT)].to_csv(self.input, index=False)
        n.HASHES = {self.input.name: n.hashlib.sha256(self.input.read_bytes()).hexdigest()}
        n.ours("AAAUSDT", "1d").to_csv(self.output, index=False)

    def result(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = n.compare()
        return code, out.getvalue().strip().splitlines()[-1]

    def test_equal(self):
        self.assertEqual(self.result(), (0, "RESULT: EQUAL"))

    def test_changed_or_missing_input_is_not_compared(self):
        text = self.input.read_text()
        self.input.write_text(text.replace("2024-01-05", "2024-01-06", 1))
        self.assertEqual(self.result(), (1, "RESULT: NOT COMPARED"))
        self.input.write_text(text)
        self.assertEqual(self.result()[0], 0)
        self.input.rename(self.input.with_suffix(".old"))
        self.assertEqual(self.result(), (1, "RESULT: NOT COMPARED"))

    def test_differences_are_seen(self):
        good = pd.read_csv(self.output)
        for name, change in (("condition", lambda d: d.condition.where(d.index != 300, "none")), ("support_low", lambda d: d.support_low * (1 + 1e-6)),
                             ("open_time_utc", lambda d: d.open_time_utc.shift(1))):
            good.assign(**{name: change(good)}).to_csv(self.output, index=False)
            self.assertEqual(self.result(), (1, "RESULT: DIFFERENT OR INCOMPLETE"), name)
        good.drop(columns="condition").to_csv(self.output, index=False)
        self.assertEqual(self.result()[0], 1)
        self.output.unlink()
        self.assertEqual(self.result()[0], 1)


if __name__ == "__main__":
    unittest.main()
