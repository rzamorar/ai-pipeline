import contextlib
import io
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'skills/stack-dotnet/scripts'))
import install
import quality as q
from crap import scores


def coverage(path, name='Invoice', cc=12, hits=(1, 1)):
    lines = ''.join(f'<line number="{n}" hits="{h}"/>' for n, h in enumerate(hits, 1))
    path.write_text(f'<coverage><package name="App"><class name="{name}" filename="{name}.cs">'
                    f'<method name="Send" complexity="{cc}"><lines>{lines}</lines></method>'
                    '</class></package></coverage>')


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name).resolve()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.d)

    def test_newer_file_does_not_hide_violation(self):
        a, b = self.d/'a', self.d/'b'
        coverage(a)
        coverage(b, 'Other', 1)
        self.assertEqual(scores([a, b], 'Invoice')[0][0], 12)
        with self.assertRaises(ValueError):
            scores([b], 'Invoice')

    def test_merge_by_line(self):
        a, b = self.d/'a', self.d/'b'
        coverage(a, hits=(1, 0))
        coverage(b, hits=(0, 1))
        self.assertEqual(scores([a,b], changes={'src/Invoice.cs':{2}})[0][2], 1)
        with self.assertRaises(ValueError):
            scores([a], changes={'Invoice.cs':{4}})

    def test_installer(self):
        files = install.payload(True, True)
        if sys.version_info >= (3, 11):
            import tomllib
            reviewers = [tomllib.loads(data.decode()) for name, data in files.items() if name.endswith('.toml')]
            self.assertEqual(len(reviewers), 6)
            self.assertTrue(all(x['sandbox_mode']=='read-only' for x in reviewers))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(install.sync(self.d, files, True))
            self.assertEqual(list(self.d.iterdir()), [])
            install.sync(self.d, files, False)
            self.assertTrue(install.sync(self.d, files, True))
            keep = self.d/'.copilot/agents/other.md'
            keep.write_text('local')
            stale = next(iter(files))
            del files[stale]
            install.sync(self.d, files, False)
            self.assertFalse((self.d/stale).exists())
            self.assertTrue(keep.exists())
            (self.d/next(iter(files))).write_text('edited')
            with self.assertRaises(ValueError):
                install.sync(self.d, files, False)

    def test_test_count(self):
        file = self.d/'tests.trx'
        file.write_text('<TestRun><ResultSummary outcome="Completed"><Counters total="1" executed="0" passed="0" failed="0" notExecuted="1"/></ResultSummary></TestRun>')
        with self.assertRaises(ValueError):
            q.test_evidence(self.d, {'tests'})

    def test_warning_lines_and_clone_intersections(self):
        self.assertEqual(q.warnings('x.cs(3,2): warning CA1000: a'),
                         q.warnings('x.cs(5,1): warning CA1000: a'))
        pair = {'fragment':'a b','firstFile':dict(name='a.cs', start=3,end=9),
                'secondFile':dict(name='b.cs', start=4,end=8)}
        data = dict(duplicates=[pair],statistics=dict(total=dict(sources=2)))
        self.assertEqual(q.clones(data, {'a.cs':{1}}), [])
        self.assertEqual(q.clones(data, {'b.cs':{7}}), q.clones(data))

    def test_failed_or_missing_mutants(self):
        with self.assertRaises(ValueError):
            q.mutation({'files':{}})
        self.assertEqual(q.mutation({'files':{'a':{'mutants':[{'status':'Survived'}]}}})['Survived'],1)

    def test_ambiguous_solution(self):
        for name in ['a.sln','b.slnx']:
            Path(name).touch()
        with self.assertRaises(ValueError):
            q.select_target('')

    def test_index_access(self):
        roles = {
            'planner': {'index_status','list_projects','get_architecture','search_graph'},
            'implementer': {'index_status','search_code','get_code_snippet','trace_path'},
            'review': {'index_status','detect_changes'},
            'review-architecture': {'query_graph','trace_path'},
        }
        for override in (None, 'work_graph'):
            files = install.payload(True, True, override)
            aliases = [override] if override else ['codebase-memory', 'codebase-memory-mcp']
            for role in install.ROLES | {'review-'+lens for lens in install.LENSES}:
                path = f'.copilot/agents/pipe-{role}.agent.md'
                text = files[path].decode()
                tools = next(line for line in text.splitlines() if line.startswith('tools:'))
                actual = set(re.findall(r"'([^']+/[^']+)'", tools))
                expected = {a+'/'+t for a in aliases for t in roles.get(role, ())}
                self.assertEqual(actual, expected)
                if role.startswith('review-'):
                    claude = files[f'.claude/agents/pipe-{role}.md'].decode()
                    allowed = {'mcp__'+entry.replace('/', '__') for entry in expected}
                    self.assertEqual(set(re.findall(r'mcp__[-\w]+',claude)), allowed)
                    self.assertNotIn('execute', tools)
                if role in roles:
                    self.assertIn('native', text)
                    target = (f'.codex/agents/pipe-{role}.toml' if role.startswith('review-')
                              else f'.agents/skills/pipe-{role}/SKILL.md')
                    for tool in roles[role]:
                        self.assertIn(tool,files[target].decode())
        for name in ('x/*', 'server, other', ''):
            with self.assertRaises(ValueError):
                install.payload(True, True, name)

    def test_portable_catalog(self):
        files = install.payload(True, True)
        source = (ROOT/'skills/ub-mode/checks.md').read_bytes()
        for host in ('.copilot', '.agents', '.claude'):
            self.assertEqual(files[host+'/skills/ub-mode/checks.md'], source)
        ids = set()
        for line in source.decode().splitlines():
            if not line.startswith('| ') or line.startswith('| ID '):
                continue
            key, trigger, owner, proof, ref = [x.strip() for x in line.split('|')[1:-1]]
            self.assertNotIn(key, ids)
            ids.add(key)
            self.assertIn(owner, install.LENSES)
            self.assertTrue(trigger and proof)
            if ref != 'LOCAL':
                self.assertIn('- '+ref+' https://', source.decode())
        self.assertTrue({'ONCE','RESUME','RETRY','API','REFACTOR'} <= ids)

    def test_runner(self):
        # Real Git repository, stub only external .NET and duplication commands.
        repo = self.d/'repo'
        repo.mkdir()
        os.chdir(repo)
        q.git('init','-q')
        Path('App.sln').touch()
        Path('Invoice.cs').write_text('before\n')
        def commit():
            q.git('add','.')
            q.git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture')
        commit()
        original = q.run
        calls = []
        def fake(argv, cwd, log=None):
            if argv[0]=='git':
                return original(argv,cwd,log)
            calls.append(argv[1])
            if '--version' in argv:
                return 0,'10.0'
            if '--list-sdks' in argv:
                return 0,'10.0.404 [sdk]'
            folder = log.parent
            if argv[1]=='build':
                dll = folder/'Tests.dll'
                dll.touch()
                (folder/'a.assembly').write_text(f'{repo}/tests/Tests.csproj|{dll}|true')
            elif argv[0]=='jscpd':
                (folder/'jscpd-report.json').write_text('{"statistics":{"total":{"sources":2}},"duplicates":[]}')
            elif argv[1]=='test':
                if failure:
                    return 1,''
                cov = folder/'cov'
                cov.mkdir()
                (cov/'test.trx').write_text('<TestRun><TestMethod codeBase="Tests.dll"/><ResultSummary outcome="Completed"><Counters total="1" executed="1" passed="1" failed="0" notExecuted="0"/></ResultSummary></TestRun>')
                coverage(cov/'coverage.cobertura.xml', cc=1)
            return 0,''
        def invoke(*options):
            with patch.object(sys,'argv',['quality.py','--tests','Tests',*options]):
                return q.main()
        with patch.object(q,'run',fake), patch.object(q.shutil,'which',return_value='tool'), \
             patch.object(tempfile,'tempdir',str(self.d)), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(invoke('--baseline-only'),0)
            base = next(self.d.rglob('manifest.json')).parent
            Path('Invoice.cs').write_text('after\n')
            commit()
            failure = True
            self.assertEqual(invoke('--Baseline',str(base)),1)
            failure = False
            self.assertEqual(invoke('--Baseline',str(base)),0)
            self.assertEqual(invoke('--Baseline',str(base)),0)
            self.assertEqual(calls.count('test'),2)
            with self.assertRaisesRegex(ValueError, 'baseline scope mismatch'):
                invoke('--Baseline', str(base), '--clean-architecture')
            self.assertEqual(invoke('--baseline-only', '--clean-architecture'), 2)
            self.assertNotIn('run', calls)
            Path('Invoice.cs').write_text('dirty')
            with self.assertRaises(ValueError):
                invoke('--Baseline',str(base))
