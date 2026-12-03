"""CRAP scores for .NET from a coverlet Cobertura report.

CRAP = complexity^2 * (1 - coverage)^3 + complexity

Usage:
    python crap.py <coverage.cobertura.xml or folder> [--filter REGEX] [--threshold 10] [--top 20]
"""
import argparse
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET


def find_report(path):
    if os.path.isfile(path):
        return path
    matches = glob.glob(os.path.join(path, "**", "coverage.cobertura.xml"), recursive=True)
    if not matches:
        sys.exit(f"No coverage.cobertura.xml under {path}")
    return max(matches, key=os.path.getmtime)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("--filter", default=".", help="regex on class name or file name")
    parser.add_argument("--threshold", type=float, default=10)
    parser.add_argument("--top", type=int, default=20)
    args = parser.parse_args()

    pattern = re.compile(args.filter)
    rows = []
    for cls in ET.parse(find_report(args.path)).getroot().iter("class"):
        if not pattern.search(cls.get("name", "") + cls.get("filename", "")):
            continue
        for method in cls.iter("method"):
            complexity = float(method.get("complexity", 1))
            coverage = float(method.get("line-rate", 0))
            crap = complexity ** 2 * (1 - coverage) ** 3 + complexity
            rows.append((crap, complexity, coverage, cls.get("name").split(".")[-1], method.get("name")))

    rows.sort(reverse=True)
    for crap, complexity, coverage, cls, method in rows[: args.top]:
        print(f"{crap:6.1f}  cc={complexity:<3.0f} cov={coverage:4.0%}  {cls}.{method}")
    over = [r for r in rows if r[0] >= args.threshold]
    uncovered = [r for r in over if r[2] < 1]
    print(f"\n{len(over)} of {len(rows)} methods at or above CRAP {args.threshold:g}; {len(uncovered)} of them not fully covered.")
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
