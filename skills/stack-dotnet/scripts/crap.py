"""Merge Cobertura line hits across projects before evaluating changed methods."""
import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def normalize(path):
    return path.replace('\\', '/')


def scores(files, pattern='.', changes=None, uncovered=None):
    match = re.compile(pattern).search
    methods = {}
    present = set()
    for file in files:
        for package in ET.parse(file).iter('package'):
            for cls in package.iter('class'):
                path = normalize(cls.attrib['filename'])
                name = cls.attrib['name']
                if not match(path + ' ' + name):
                    continue
                if changes is not None:
                    candidates = [p for p in changes if path == p or path.endswith('/'+p)
                                  or p.endswith('/'+path)]
                    if not candidates:
                        continue
                    if len(candidates) != 1:
                        raise ValueError('ambiguous coverage path '+path)
                    path = candidates[0]
                    present.add(path)
                for method in cls.iter('method'):
                    key = (package.attrib['name'], path, name, method.attrib['name'],
                           method.get('signature', ''))
                    cc = float(method.attrib['complexity'])
                    if not 0 < cc < float('inf'):
                        raise ValueError('invalid complexity')
                    old, lines = methods.setdefault(key, (cc, {}))
                    if old != cc:
                        raise ValueError('inconsistent complexity')
                    for line in method.findall('./lines/line'):
                        n = int(line.attrib['number'])
                        lines[n] = max(lines.get(n, 0), int(line.attrib['hits']))
    rows = []
    seen = set()
    for key, (cc, hits) in methods.items():
        if not hits:
            continue
        path = key[1]
        if changes is not None and not any(min(hits) <= n <= max(hits) for n in changes[path]):
            continue
        seen.add(path)
        coverage = sum(x > 0 for x in hits.values()) / len(hits)
        rows.append((cc**2 * (1-coverage)**3 + cc, cc, coverage, key))
    if uncovered is not None:
        uncovered.extend(sorted(set(changes) - present))
        return sorted(rows, reverse=True)
    if changes is not None and set(changes) - seen:
        raise ValueError('unmatched changed files: '+str(sorted(set(changes)-seen)))
    if not rows:
        raise ValueError('zero matching methods')
    return sorted(rows, reverse=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('path', type=Path)
    parser.add_argument('--filter', default='.')
    parser.add_argument('--threshold', type=float, default=10)
    parser.add_argument('--top', type=int, default=20)
    args = parser.parse_args()
    try:
        files = [args.path] if args.path.is_file() else args.path.rglob('coverage.cobertura.xml')
        rows = scores(files, args.filter)
        for score, cc, cov, key in rows[:args.top]:
            print(f'{score:.2f} cc={cc} cov={cov:.1%}', *key)
        sys.exit(int(any(row[0] >= args.threshold for row in rows)))
    except (OSError, ValueError, KeyError, ET.ParseError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
