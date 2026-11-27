import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

import cover

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "..", "fixtures")
DEFECTS = os.path.join(HERE, "..", "defects.json")


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = cover.main(argv)
    return rc, out.getvalue(), err.getvalue()


class TestCounterText(unittest.TestCase):
    def test_section_is_extracted(self):
        body = "## 做法\n正面\n## 反例\n- 纵轴断轴\n## 别的\n尾巴\n"
        got = cover.counter_text(body)
        self.assertIn("纵轴断轴", got)
        self.assertNotIn("正面", got)
        self.assertNotIn("尾巴", got)

    def test_section_stops_at_same_level(self):
        body = "## 反例\n- 甲\n## 做法\n乙\n"
        self.assertNotIn("乙", cover.counter_text(body))

    def test_subsection_stays_inside(self):
        body = "## 反例\n### 轴\n- 甲\n## 后记\n乙\n"
        got = cover.counter_text(body)
        self.assertIn("甲", got)
        self.assertNotIn("乙", got)

    def test_bullet_marker_alone_counts(self):
        body = "正文\n- ✗ 标签重叠\n正文\n"
        self.assertIn("标签重叠", cover.counter_text(body))
        self.assertNotIn("正文", cover.counter_text(body))


class TestScore(unittest.TestCase):
    def setUp(self):
        self.defects = cover.load_defects(DEFECTS)

    def test_prose_mention_does_not_count(self):
        doc = "## 做法\n纵轴不从零要画断轴。\n"
        r = cover.score(doc, self.defects)
        self.assertIn("D01", r["missed"])
        self.assertEqual(r["ratio"], 0)

    def test_counter_mention_counts(self):
        doc = "## 做法\n废话\n## 反例\n- 纵轴不从零又不画断轴\n"
        r = cover.score(doc, self.defects)
        self.assertIn("D01", r["covered"])

    def test_ratio_is_counter_over_body(self):
        doc = "## 做法\n" + "甲" * 100 + "\n## 反例\n" + "乙" * 50 + "\n"
        r = cover.score(doc, self.defects)
        expect = (cover.nonspace(cover.counter_text(doc))
                  / cover.nonspace(cover.strip_frontmatter(doc)))
        self.assertAlmostEqual(r["ratio"], round(expect, 3), places=3)
        self.assertLess(r["ratio"], 0.4)

    def test_empty_doc_scores_zero(self):
        r = cover.score("", self.defects)
        self.assertEqual(r["score"], 0.0)
        self.assertEqual(r["coverage"], 0.0)

    def test_score_bounded(self):
        with open(os.path.join(FIX, "good.md"), encoding="utf-8") as fh:
            doc = fh.read()
        r = cover.score(doc, self.defects)
        self.assertLessEqual(r["score"], 100.0)
        self.assertGreaterEqual(r["score"], 0.0)

    def test_defects_have_unique_ids(self):
        ids = [d["id"] for d in self.defects]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 10)


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def doc(self, text, name="d.md"):
        p = os.path.join(self.tmp, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        return p

    def score_file(self, path, *extra):
        return run(["score", "--doc", path, *extra])

    def test_good_passes(self):
        rc, out, _ = self.score_file(os.path.join(FIX, "good.md"), "--json")
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["verdict"], "PASS")
        self.assertGreaterEqual(payload["coverage"], 0.7)

    def test_thin_fails_on_ratio_only(self):
        rc, out, _ = self.score_file(os.path.join(FIX, "thin.md"), "--json")
        self.assertEqual(rc, 1)
        payload = json.loads(out)
        self.assertEqual(payload["reasons"], ["ratio"])
        self.assertGreaterEqual(payload["coverage"], 0.7)

    def test_bare_fails_both(self):
        rc, out, _ = self.score_file(os.path.join(FIX, "bare.md"), "--json")
        self.assertEqual(rc, 1)
        payload = json.loads(out)
        self.assertEqual(payload["reasons"], ["ratio", "coverage"])

    def test_thresholds_can_relax(self):
        rc, _, _ = self.score_file(os.path.join(FIX, "thin.md"),
                                   "--min-ratio", "0.0")
        self.assertEqual(rc, 0)

    def test_thresholds_can_tighten(self):
        rc, _, _ = self.score_file(os.path.join(FIX, "good.md"),
                                   "--min-coverage", "1.01")
        self.assertEqual(rc, 1)

    def test_missing_doc_exits_2(self):
        rc, _, err = self.run_missing()
        self.assertEqual(rc, 2)
        self.assertIn("读不到", err)

    def run_missing(self):
        return run(["score", "--doc", os.path.join(self.tmp, "nope.md")])

    def test_bad_defects_file_exits_2(self):
        bad = self.doc('{"defects": [{"id": "X"}]}', "bad.json")
        rc, _, err = self.score_file(os.path.join(FIX, "good.md"), "--defects", bad)
        self.assertEqual(rc, 2)
        self.assertIn("缺陷表", err)

    def test_human_output_names_misses(self):
        rc, out, _ = self.score_file(os.path.join(FIX, "bare.md"))
        self.assertEqual(rc, 1)
        self.assertIn("D01", out)


if __name__ == "__main__":
    unittest.main()
