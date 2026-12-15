"""引用与下载的输出边界，直接用例与 CLI 各自持有输出策略。"""

import io
import json
import unittest
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from guiju import report
from guiju.application import AppContext, cite, pull
from guiju.cli import main
from guiju.currency import NullCurrency
from guiju.store.sqlite import Store
from tests.test_cite_contract import _make_db, _SupersededCurrency
from tests.test_pull import _api_rec, _FakeApiSource


class ApplicationOutputTest(unittest.TestCase):
    def setUp(self):
        tmp, self.db = _make_db()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(report.configure, as_json=False, quiet=False)
        self.addCleanup(report.set_catalog, None)
        self.enter_env = patch.dict("os.environ", {
            "GUIJU_HOME": tmp.name, "GUIJU_NO_AUTO_SYNC": "1", "GUIJU_CURRENCY": "off",
        })
        self.enter_env.start()
        self.addCleanup(self.enter_env.stop)

    def _cli(self, *argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.stdin", io.StringIO(stdin)), redirect_stdout(out), redirect_stderr(err):
            rc = main([*argv, "--db", str(self.db)])
        return rc, out.getvalue(), err.getvalue()

    def test_cite_human_output_keeps_warning_out_of_stdout(self):
        with patch("guiju.currency.CachedCurrency", _SupersededCurrency):
            rc, text, log = self._cli("cite", "GB1-2020", "5.2.1")
        self.assertEqual((rc, text), (0, "《某标准》GB 1-2020 第5.2.1条\n"))
        self.assertIn("! 该版本状态为 superseded", log)

    def test_pull_cli_progress_warnings_and_quiet_json(self):
        source = _FakeApiSource(_api_rec(status="withdrawn"))
        code = "DG/TJ08-2007-2026"
        with patch("guiju.sources.registry", return_value={"shzjw": source}):
            args = ("pull", "--source", "shzjw")
            rc, text, log = self._cli(*args, code)
            self.assertEqual((rc, text), (0, ""))
            self.assertIn(f"✓ {code} →", log)
            self.assertIn("已废止", log)
            rc, text, log = self._cli(*args, "--list", "-", stdin=code)
            self.assertEqual((rc, text), (0, ""))
            self.assertIn(f"[1/1] {code}", log)
            self.assertIn("✓ 完成 0 / 已存在 1 / 未达成 0", log)
            rc, text, log = self._cli(*args, "--list", "-", "--quiet", "--json", stdin=code)
            self.assertEqual(rc, 0)
            payload = json.loads(text)
            self.assertEqual(payload["counts"], {"10": 1})
            self.assertIn("catalog", payload)
            self.assertNotIn("exit", payload)
            self.assertNotIn("[1/1]", log)
            self.assertIn("已废止", log)

    def test_use_cases_are_silent_and_do_not_inherit_cli_catalog(self):
        report.configure(as_json=True, quiet=False)
        report.set_catalog({"source": "outer"})
        out, err = io.StringIO(), io.StringIO()
        with Store(self.db) as store, redirect_stdout(out), redirect_stderr(err):
            source = _FakeApiSource(_api_rec(status="withdrawn"))
            ctx = AppContext(store=store, currency=NullCurrency(), sources={"shzjw": source},
                             out_dir=self.db.parent, offline=True)
            citation = cite.run(store, Namespace(ref="GB1-2020", app_context=ctx))
            args = Namespace(app_context=ctx, source="shzjw", ref="DG/TJ08-2007-2026",
                             force=True, readable=False)
            single = pull.run(store, args)
            notes, warnings = [], []
            batch = pull.run(store, args, refs=[args.ref],
                             events=pull.PullEvents(note=notes.append, warn=warnings.append))
        self.assertEqual((out.getvalue(), err.getvalue()), ("", ""))
        self.assertTrue(citation["cite"])
        self.assertEqual((single.exit_code, batch.exit_code), (0, 0))
        for payload in (citation, single.payload, batch.payload):
            self.assertNotIn("catalog", payload)
        self.assertNotIn("exit", batch.payload)
        self.assertIn("[1/1]", notes[0])
        self.assertIn("已废止", warnings[0])

    def test_cli_restores_outer_settings_after_success_and_failure(self):
        for argv, expected in [(["cite", "GB1-2020", "--offline"], 0),
                               (["pull", "--source", "unknown", "GB1-2020"], 2)]:
            with self.subTest(argv=argv):
                report.configure(as_json=True, quiet=True)
                report.set_catalog({"source": "outer"})
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(main([*argv, "--db", str(self.db)]), expected)
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    report.note("外层静默")
                    report.emit({"ok": True})
                self.assertEqual(err.getvalue(), "")
                self.assertEqual(json.loads(out.getvalue()), {"ok": True, "catalog": {"source": "outer"}})
