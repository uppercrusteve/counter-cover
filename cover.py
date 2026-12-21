#!/usr/bin/env python
"""cover.py - 给图表/架构类 skill 的反例覆盖打分。

只把「反例区」里出现的提法算数：正文里顺口提到不算。两条门：
覆盖率（已知缺陷被当反例写了几条）和反例占比（反例字数 / 正文字数）。

用法:
  python cover.py score --doc SKILL.md [--defects defects.json] [--json]
                        [--min-ratio 0.30] [--min-coverage 0.70]

退出码: 0 通过 / 1 不达标 / 2 用法错误
"""

import argparse
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

DEFAULT_MIN_RATIO = 0.30
DEFAULT_MIN_COVERAGE = 0.70
HEADING = re.compile(r"^(#{2,4})\s+(.*)$")
COUNTER_HEAD = re.compile(
    r"(反例|别这么做|常见错误|反面|counter[- ]?example|anti[- ]?pattern)", re.I
)
COUNTER_BULLET = re.compile(r"^\s*[-*+]\s*(✗|✕|❌|×|反例)")
FM = "---"


def strip_frontmatter(text):
    lines = text.splitlines()
    if lines and lines[0].strip() == FM:
        for i in range(1, len(lines)):
            if lines[i].strip() == FM:
                return "\n".join(lines[i + 1 :])
    return text


def counter_text(body):
    """抽出所有反例区的文本。反例区 = 反例类标题下的整节，或 ✗ 开头的列表行。"""
    lines = body.splitlines()
    keep = [False] * len(lines)
    i = 0
    while i < len(lines):
        m = HEADING.match(lines[i])
        if m and COUNTER_HEAD.search(m.group(2)):
            level = len(m.group(1))
            keep[i] = True
            j = i + 1
            while j < len(lines):
                m2 = HEADING.match(lines[j])
                if m2 and len(m2.group(1)) <= level:
                    break
                keep[j] = True
                j += 1
            i = j
            continue
        if COUNTER_BULLET.match(lines[i]):
            keep[i] = True
        i += 1
    return "\n".join(l for l, k in zip(lines, keep) if k)


def nonspace(s):
    return len(re.sub(r"\s", "", s))


def load_defects(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    defects = data["defects"] if isinstance(data, dict) else data
    for d in defects:
        if not d.get("id") or not d.get("must") or not d.get("any"):
            raise ValueError(f"缺陷条目缺 id/must/any: {d}")
    return defects


def score(doc_text, defects):
    body = strip_frontmatter(doc_text)
    counter = counter_text(body)
    low = counter.lower()

    covered, missed = [], []
    for d in defects:
        hit = all(t.lower() in low for t in d["must"]) and any(
            t.lower() in low for t in d["any"]
        )
        (covered if hit else missed).append(d["id"])

    total_chars = nonspace(body)
    ratio = (nonspace(counter) / total_chars) if total_chars else 0.0
    coverage = len(covered) / len(defects) if defects else 0.0
    value = round(70 * coverage + 30 * min(ratio / DEFAULT_MIN_RATIO, 1.0), 1)
    return {
        "chars": total_chars,
        "counter_chars": nonspace(counter),
        "ratio": round(ratio, 3),
        "coverage": round(coverage, 3),
        "covered": covered,
        "missed": missed,
        "score": min(100.0, value),
    }


def judge(result, min_ratio, min_coverage):
    reasons = []
    if result["ratio"] < min_ratio:
        reasons.append("ratio")
    if result["coverage"] < min_coverage:
        reasons.append("coverage")
    verdict = "PASS" if not reasons else "FAIL"
    return verdict, reasons


def cmd_score(args):
    if not os.path.exists(args.doc):
        print(f"读不到文档: {args.doc}", file=sys.stderr)
        return 2
    try:
        defects = load_defects(args.defects)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"缺陷表有问题: {exc}", file=sys.stderr)
        return 2

    with open(args.doc, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    result = score(text, defects)
    verdict, reasons = judge(result, args.min_ratio, args.min_coverage)
    payload = {
        "doc": args.doc,
        "verdict": verdict,
        "reasons": reasons,
        "min_ratio": args.min_ratio,
        "min_coverage": args.min_coverage,
        **result,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"{verdict}  score={payload['score']}  coverage={payload['coverage']}"
            f"  ratio={payload['ratio']}"
        )
        print(
            f"反例 {payload['counter_chars']}/{payload['chars']} 字符；"
            f"命中 {len(payload['covered'])}/{len(defects)} 类"
        )
        if payload["missed"]:
            print("没当反例写到的: " + ", ".join(payload["missed"]))
        if reasons:
            print("未达标项: " + ", ".join(reasons))
    return 0 if verdict == "PASS" else 1


def build_parser():
    p = argparse.ArgumentParser(prog="cover.py", description="反例覆盖率打分")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("--doc", required=True)
    s.add_argument(
        "--defects",
        default=os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "defects.json"
        ),
    )
    s.add_argument("--json", action="store_true")
    s.add_argument("--min-ratio", type=float, default=DEFAULT_MIN_RATIO)
    s.add_argument("--min-coverage", type=float, default=DEFAULT_MIN_COVERAGE)
    s.set_defaults(func=cmd_score)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
