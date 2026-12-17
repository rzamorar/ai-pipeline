"""Isolated .NET evidence. 0 passed, 1 failed, 2 incomplete."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from crap import scores

HERE = Path(__file__).resolve().parent
SECURITY = re.compile(r'MA0009|CA2100|CA[35]\d{3}|S(?:2068|4790|5332|2077)|NU190[1-4]')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def run(argv, cwd, log=None):
    # Windows installs jscpd as a .cmd file, which needs its resolved path.
    argv = [shutil.which(argv[0]) or argv[0], *argv[1:]]
    proc = subprocess.run(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding='utf-8', errors='replace', timeout=3600,
                          env=dict(os.environ, DOTNET_CLI_UI_LANGUAGE='en-US', NO_COLOR='1'))
    if log:
        log.write_text(proc.stdout, encoding='utf-8')
    return proc.returncode, proc.stdout.strip()


def git(*args):
    status, result = run(['git', *args], Path.cwd())
    require(status == 0, result or 'git command failed')
    return result


def snapshot():
    require(not git('status', '--porcelain'), 'dirty index or working tree')
    return git('rev-parse', 'HEAD'), git('symbolic-ref', '--short', 'HEAD')


def select_target(name):
    if name:
        target = Path(name).resolve()
    else:
        candidates = list(Path.cwd().glob('*.sln*'))
        if not candidates:
            candidates = list(Path.cwd().glob('*.csproj'))
        require(len(candidates) == 1, 'specify one target explicitly')
        target = candidates[0]
    require(target.is_file() and target.is_relative_to(Path.cwd()) and
            target.suffix in {'.sln', '.slnx', '.csproj'}, 'invalid target')
    return str(target.relative_to(Path.cwd()))


def changes(base):
    fields = iter(git('diff', '--name-status', '-M', '--diff-filter=ACMRT', '-z', base, 'HEAD').split('\0'))
    result = {}
    for status in filter(None, fields):
        # A rename lists the old path first. Diff both so moved lines do not count as changed.
        paths = [next(fields) for _ in range(2 if status[0] in 'RC' else 1)]
        path = paths[-1]
        hunks = git('diff', '-M', '--unified=0', base, 'HEAD', '--', *paths)
        result[path] = set()
        for start, count in re.findall(r'^@@ .*?\+(\d+)(?:,(\d+))? @@', hunks, re.M):
            if count == '0':
                result[path].update({max(1, int(start)), int(start)+1})
            else:
                result[path].update(range(int(start), int(start)+int(count or 1)))
    return result


def warnings(output):
    items = set()
    for line in output.splitlines():
        m = re.match(r'^(.+?)\s*:\s*warning ([\w]+)\s*:\s*(.*)', line, re.I)
        if m:
            loc, code, msg = m.groups()
            loc = loc.replace(str(Path.cwd()), '').replace('\\', '/')
            msg = msg.replace(str(Path.cwd()), '')
            items.add((loc, code, msg))
        elif re.search(r'\bwarning\s+[A-Z]+\d+\s*:', line, re.I):
            raise ValueError('unparsed diagnostic '+line)
    return sorted(f'{re.sub(r"[(][0-9, ]+[)]$", "", loc)} {code} {msg}'
                  for loc, code, msg in items)


def clones(data, changed=None, where=None):
    result = []
    require('duplicates' in data and data.get('statistics', {}).get('total', {}).get('sources', 0) > 0,
            'missing duplication evidence')
    for pair in data['duplicates']:
        paths, intersects = [], False
        for side in ['firstFile', 'secondFile']:
            f = pair[side]
            path = Path(f['name']).resolve().relative_to(Path.cwd()).as_posix()
            paths.append(path)
            if changed is not None:
                intersects |= any(f['start'] <= n <= f['end'] for n in changed.get(path, ()))
        if changed is None or intersects:
            key = digest([sorted(paths), ' '.join(pair['fragment'].split())])
            result.append(key)
            if where is not None:
                where[key] = ' = '.join(f'{p}:{pair[s]["start"]}-{pair[s]["end"]}'
                                        for p, s in zip(paths, ['firstFile', 'secondFile']))
    return result


def test_evidence(folder, expected):
    counts = Counter()
    observed = set()
    for file in folder.rglob('*.trx'):
        root = ET.parse(file)
        summary = root.find('.//{*}ResultSummary')
        require(summary is not None and summary.get('outcome') in ('Completed', 'Passed'),
                'invalid test summary')
        c = summary.find('{*}Counters')
        require(c is not None, 'missing test counters')
        for attr in ('total', 'executed', 'passed', 'failed', 'notExecuted'):
            counts[attr] += int(c.attrib[attr])
        require(int(c.attrib['executed']) > 0, 'zero executed tests')
        for unit in root.findall('.//{*}TestMethod'):
            observed.add(Path(unit.attrib['codeBase'].replace('\\', '/')).stem.casefold())
    require(expected and expected <= observed, 'missing test projects '+str(expected-observed))
    require(counts['passed'] == counts['executed'] > 0, 'incomplete tests '+str(counts))
    counts['skipped'] = counts['total'] - counts['executed']
    return dict(counts)


def mutation(data):
    mutants = [m for f in data['files'].values() for m in f['mutants']]
    require(mutants, 'zero mutants')
    # Ignored and invalid mutants were never tested. A timeout counts as detected.
    counts = Counter(m['status'] for m in mutants
                     if m['status'] not in ('Ignored', 'CompileError', 'RuntimeError'))
    require(counts, 'zero tested mutants')
    require(set(counts) <= {'Killed', 'Survived', 'NoCoverage', 'Timeout'},
            'unverified mutation statuses '+str(counts))
    return counts


def manifest(folder):
    data = json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    require(data['complete'] and data['code'] in [0, 1], 'incomplete evidence')
    require(data['files'] and all((folder/file).is_file() and
            sha256((folder/file).read_bytes()).hexdigest() == value
            for file, value in data['files'].items()), 'missing or modified evidence')
    return data


def execute(args, target, out, checks, evidence, baseline):
    def gate(name, ok, detail=''):
        checks[name] = ('PASS' if ok else 'FAIL') + (' '+str(detail) if detail else '')
        return ok

    build, output = run(['dotnet', 'build', target, '--no-incremental', '-nologo',
                         '-p:UbQuality=true', '-p:UbReportDir='+str(out),
                         '-p:CustomAfterMicrosoftCommonTargets='+str(HERE/'UbQuality.targets')],
                        Path.cwd(), out/'build.log')
    if not gate('Build', build == 0):
        return
    assemblies = {tuple(f.read_text(encoding='utf-8-sig').strip().split('|'))
                  for f in out.glob('*.assembly')}
    require(assemblies and all(len(row) == 3 and Path(row[1]).is_file() for row in assemblies),
            'build output manifest missing')
    built = {str(Path(p).resolve()) for p, _, _ in assemblies}
    layers_expected = {p for p in built if Path(p).stem.endswith(('.Domain', '.Application'))}
    evidence['layers'] = sorted(layers_expected)
    if args.clean_architecture:
        require(layers_expected, 'expected Domain or Application layer missing')
        require(set(baseline.get('layers', [])) <= built, 'baseline layer missing from build')
    evidence['warnings'] = warnings(output)
    new = Counter(evidence['warnings']) - Counter(baseline.get('warnings', []))
    (out/'warnings.json').write_text(json.dumps(list(new.elements()), indent=2))
    evidence['new'] = [] if args.baseline_only else sorted(new)
    security = [w for w in new if any(SECURITY.fullmatch(x) for x in w.split())]
    (out/'security.json').write_text(json.dumps(security, indent=2))
    changed = None if args.baseline_only else changes(args.base_sha)
    if not args.baseline_only:
        gate('New warnings', not new, new.total())
        gate('New security warnings', not security, len(security))
    dup, _ = run(['jscpd', '.', '--format', 'csharp', '--min-tokens', '50',
                  '--ignore', '**/bin/**,**/obj/**,**/*Test*/**,**/tests/**,**/Migrations/**',
                  '--reporters', 'json', '--output', str(out), '--silent'],
                 Path.cwd(), out/'dup.log')
    require(dup == 0, 'jscpd execution failed')
    data = json.loads((out/'jscpd-report.json').read_text(encoding='utf-8'))
    evidence['clones'] = clones(data)
    if args.baseline_only:
        checks['Baseline only'] = 'PASS no test or release verdict'
        return
    added = Counter(evidence['clones']) - Counter(baseline['clones'])
    where = {}
    bad = added & Counter(clones(data, changed, where))
    gate('New changed clones', not bad, '; '.join([str(bad.total())]+[where[k] for k in list(bad)[:5]]))

    layers = [(Path(p).stem, dll) for p, dll, _ in assemblies
              if Path(p).stem.endswith(('.Domain', '.Application'))]
    names = out/'projects.txt'
    names.write_text('\n'.join(sorted({Path(p).stem for p, _, _ in assemblies})), encoding='utf-8')
    if not args.clean_architecture:
        checks['Architecture'] = 'SKIPPED use project rules'
        layers = []
    for i, (name, dll) in enumerate(sorted(layers)):
        require(Path(dll).stem == name, 'nonstandard assembly name '+name)
        rc, report = run(['dotnet', 'run', '--file', 'archcheck.cs', '--', dll, str(names)],
                         HERE, out/f'architecture-{i}.log')
        require(rc in (0, 1) and f'violations in {name}' in report, 'architecture unavailable')
        gate(f'Architecture {name} {i}', rc == 0)

    expected = {Path(dll).stem.casefold() for _, dll, test in assemblies if test.lower() == 'true'}
    require(args.projects <= expected, 'unknown test assemblies '+str(args.projects-expected))
    if expected - args.projects:
        checks['Test projects not run'] = 'REVIEW '+', '.join(sorted(expected-args.projects))
    expected = args.projects
    projects = sorted({p for p, dll, test in assemblies if Path(dll).stem.casefold() in expected})
    cov = out/'cov'
    for i, project in enumerate(projects):
        rc, _ = run(['dotnet', 'test', project, '--no-build', '--collect', 'XPlat Code Coverage',
                     '--logger', 'trx', '--results-directory', str(cov/str(i))],
                    Path.cwd(), out/f'tests-{i}.log')
        if not gate('Tests', rc == 0, '' if rc == 0 else Path(project).stem):
            return
    counts = test_evidence(cov, expected)
    checks['Tests'] = f"PASS {counts['passed']} passed"
    if counts['skipped']:
        checks['Skipped tests'] = f"REVIEW {counts['skipped']} skipped. Confirm none were added in this diff."
    xml = list(cov.rglob('coverage.cobertura.xml'))
    require(len(xml) >= len(expected), 'missing coverage reports')
    for file in xml:
        require(ET.parse(file).find('.//class') is not None, 'empty coverage report')
    test_dirs = {Path(p).parent for p, _, t in assemblies if t.lower() == 'true'}
    def test_source(path):
        for directory in Path(path).resolve().parents:
            if directory in test_dirs:
                return True
            if list(directory.glob('*.csproj')) or directory == Path.cwd():
                return False
        return False
    production = {p: lines for p, lines in changed.items() if p.endswith('.cs') and lines
                  and not test_source(p)}
    if production:
        uncovered = []
        rows = scores(xml, changes=production, uncovered=uncovered)
        (out/'methods.json').write_text(json.dumps(rows, indent=2))
        high = [f'{key[1]} {key[3]} {score:.0f}' for score, _, _, key in rows if score >= 10]
        gate('CRAP', not high, '; '.join([f'{len(rows)} touched methods']+high[:10]))
        if uncovered:
            checks['No coverage data'] = 'REVIEW untested, or no executable code: '+', '.join(uncovered[:10])
    else:
        checks['CRAP'] = 'NOT_APPLICABLE no added production C# lines'

    if args.Mutate:
        rc, _ = run(['dotnet-stryker', '--solution', target, '--project', args.MutateProject,
                     '-m', args.Mutate, '-r', 'json', '-O', str(out/'mutation')],
                    Path.cwd(), out/'mutation.log')
        require(rc == 0, 'mutation execution failed')
        reports = list((out/'mutation').rglob('mutation-report.json'))
        require(len(reports) == 1, 'missing mutation report')
        counts = mutation(json.loads(reports[0].read_text(encoding='utf-8')))
        gate('Mutation', set(counts) <= {'Killed', 'Timeout'}, dict(counts))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--path', default='.')
    for option in ['Target', 'Baseline', 'ReportFilter', 'Mutate', 'MutateProject']:
        parser.add_argument('--'+option, default='')
    parser.add_argument('--tests', default='')
    for flag in ['baseline-only', 'check', 'refresh', 'clean-architecture']:
        parser.add_argument('--'+flag, action='store_true')
    args = parser.parse_args()
    os.chdir(args.path)
    require(sys.version_info >= (3, 10), 'Python 3.10+ required')
    versions = {'python': sys.version}
    for tool in ['dotnet', 'jscpd'] + (['dotnet-stryker'] if args.Mutate else []):
        require(shutil.which(tool), 'missing '+tool)
        rc, version = run([tool, '--version'], Path.cwd())
        require(rc == 0 and version, 'cannot verify '+tool)
        versions[tool] = version
    rc, sdks = run(['dotnet', '--list-sdks'], HERE)
    require(rc == 0, 'cannot list SDKs')
    if args.clean_architecture:
        require(any(int(n) >= 10 for n in re.findall(r'^(\d+)\.', sdks, re.M)),
                'missing SDK 10+ for architecture checker')
    versions['sdks'] = sdks
    if args.check:
        print(versions, 'Verify coverlet.collector in test projects during execution.')
        return 0
    require(Path(git('rev-parse', '--show-toplevel')).resolve() == Path.cwd(), 'use repo root')
    head, branch = snapshot()
    target = select_target(args.Target)
    args.projects = {s.strip().casefold() for s in args.tests.split(',') if s.strip()}
    require(bool(args.Mutate) == bool(args.MutateProject), 'specify mutation glob and project')
    require(not args.baseline_only or not (args.Baseline or args.Mutate), 'invalid baseline flags')
    toolkit = {f.name: sha256(f.read_bytes()).hexdigest() for f in HERE.iterdir()
               if f.is_file() and f.name != '.DS_Store'}
    common = dict(root=str(Path.cwd()), branch=branch, target=target,
                  versions={k: versions[k] for k in ('dotnet', 'jscpd')},
                  toolkit=toolkit, architecture=args.clean_architecture)
    baseline = {}
    if not args.baseline_only:
        require(args.Baseline and args.projects, 'baseline and test assembly names required')
        base = manifest(Path(args.Baseline))
        require(base['key']['baseline'] and base['code'] == 0 and base['key']['common'] == common,
                'baseline scope mismatch')
        args.base_sha = base['key']['head']
        git('merge-base', '--is-ancestor', args.base_sha, head)
        baseline = base['evidence']
        require('warnings' in baseline and 'clones' in baseline, 'missing baseline evidence')
    key = dict(common=common, projects=sorted(args.projects), head=head, baseline=args.baseline_only,
               base=getattr(args, 'base_sha', ''), reference=digest(baseline),
               mutation=[args.Mutate, args.MutateProject], display=args.ReportFilter)
    ignored = run(['git', 'check-ignore', '-q', '.ai-pipeline/probe'], Path.cwd())[0] == 0
    store = Path.cwd()/'.ai-pipeline'/'quality' if ignored else Path(tempfile.gettempdir())/'ub-quality'
    parent = store/digest(key)[:12]
    parent.mkdir(parents=True, exist_ok=True)
    failed = 0
    if not args.refresh:
        for folder in sorted(parent.glob('run-*'), key=lambda d: d.stat().st_mtime, reverse=True):
            try:
                saved = manifest(folder)
                if saved['key'] == key and saved['code'] == 0:
                    print('Reused', folder)
                    return 0
                failed += saved['key'] == key
            except (ValueError, OSError, KeyError, TypeError):
                continue
    out = Path(tempfile.mkdtemp(prefix='run-', dir=parent))
    print('Report:', out)
    checks, evidence = {}, {}
    try:
        execute(args, target, out, checks, evidence, baseline)
        require(snapshot() == (head, branch), 'source changed during checks')
        code = int(any(v.startswith('FAIL') for v in checks.values()))
    except Exception as error:
        checks['Incomplete'] = 'BLOCKED '+str(error)
        code = 2
    lines = [f'# Quality {head}', ['PASS', 'FAIL', 'BLOCKED'][code]]
    lines.extend(f'- {k}: {v}' for k, v in checks.items())
    if failed:
        lines.append(f'- Earlier failed runs at this commit: {failed}. Treat as flaky.')
    lines.extend('- '+w for w in [x for x in evidence.get('new', [])
                                  if args.ReportFilter.casefold() in x.casefold()][:10])
    (out/'summary.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print('\n'.join(lines))
    files = {p.relative_to(out).as_posix(): sha256(p.read_bytes()).hexdigest()
             for p in out.rglob('*') if p.is_file()}
    tmp = out/'pending.json'
    tmp.write_text(json.dumps(dict(key=key, complete=code != 2, code=code, checks=checks,
                                   files=files, evidence=evidence), indent=2), encoding='utf-8')
    tmp.replace(out/'manifest.json')
    return code


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print('BLOCKED', error, file=sys.stderr)
        sys.exit(2)
