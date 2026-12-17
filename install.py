"""Install framework-owned files. No client credentials or project settings are copied."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
ROLES = {'planner', 'implementer', 'review'}
LENSES = {'architecture', 'spec', 'practices', 'readability', 'tests', 'security'}


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def parse(path):
    parts = path.read_text(encoding='utf-8').split('---\n', 2)
    if len(parts) != 3 or parts[0]:
        raise ValueError('invalid frontmatter '+path.name)
    _, header, body = parts
    fields = {}
    for key in ('name', 'description'):
        matches = re.findall('^'+key+r': ([A-Za-z0-9 ._-]+)$', header, re.M)
        if len(matches) != 1 or not matches[0].strip():
            raise ValueError('use one plain single-line '+key+' in '+path.name)
        fields[key] = matches[0]
    name = fields['name']
    if path.name != name+'.agent.md' or not body.strip():
        raise ValueError('invalid agent '+path.name)
    return name, fields['description'], body.strip()


def payload(codex, claude, mcp_server=None):
    aliases = ['codebase-memory', 'codebase-memory-mcp']
    if mcp_server is not None:
        if not re.fullmatch(r'[a-zA-Z0-9_-]+', mcp_server):
            raise ValueError('invalid MCP server ID')
        aliases = [mcp_server]
    files = {}
    clients = ['.copilot'] + (['.agents'] if codex else []) + (['.claude'] if claude else [])
    for source in (ROOT/'skills').rglob('*'):
        if not source.is_file() or source.name == '.DS_Store' or '__pycache__' in source.parts:
            continue
        if source.is_symlink() or source.suffix not in {'.md','.cs','.py','.ps1','.config','.targets','.globalconfig'}:
            raise ValueError('unexpected skill file '+str(source))
        for client in clients:
            files[client+'/'+source.relative_to(ROOT).as_posix()] = source.read_bytes()
    expected = {'pipe-'+r for r in ROLES} | {'pipe-review-'+r for r in LENSES}
    for source in (ROOT/'agents').glob('pipe-*.agent.md'):
        name, desc, body = parse(source)
        expected.remove(name)
        # Only expand explicit tool IDs from the agent's frontmatter.
        text = source.read_text(encoding='utf-8')
        header = text.split('---\n', 2)[1]
        tools = re.findall(r"'codebase-memory/([a-z_]+)'", header)
        for tool in tools:
            ids = ', '.join(f"'{alias}/{tool}'" for alias in aliases)
            text = text.replace(f"'codebase-memory/{tool}'", ids, 1)
        files['.copilot/agents/'+source.name] = text.encode()
        front = '---\nname: '+name+'\ndescription: '+json.dumps(desc)+'\n'
        reviewer = name.startswith('pipe-review-')
        if codex and reviewer:
            toml = (f'name = "{name}"\ndescription = {json.dumps(desc)}\n'
                    'sandbox_mode = "read-only"\ndeveloper_instructions = '+json.dumps(body)+'\n')
            files['.codex/agents/'+name+'.toml'] = toml.encode()
        if claude and reviewer:
            allowed = ['Read', 'Grep', 'Glob']
            allowed.extend(f'mcp__{alias}__{tool}' for alias in aliases for tool in tools)
            files['.claude/agents/'+name+'.md'] = (
                front+'tools: '+', '.join(allowed)+'\n---\n'+body+'\n').encode()
        if not reviewer:
            for client in clients[1:]:
                files[client+'/skills/'+name+'/SKILL.md'] = (front+'---\n'+body+'\n').encode()
    if expected:
        raise ValueError('missing roles '+str(expected))
    return files


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    os.replace(tmp.name, path)


def sync(home, files, verify):
    state = home/'.ai-pipeline-install.json'
    old = json.loads(state.read_text(encoding='utf-8')) if state.exists() else {}
    wanted = {name: fingerprint(data) for name, data in files.items()}
    active = {name.split('/')[0] for name in files}
    changes = []
    for name in sorted(set(old) | set(files)):
        if name.split('/')[0] not in active:
            wanted[name] = old[name]
            continue
        path = home/name
        if (path.resolve() != path or '..' in Path(name).parts or
                not re.fullmatch(r'\.(copilot|agents|codex|claude)/(agents/pipe-[\w.-]+|skills/(pipe-[\w-]+|ub-mode|stack-[\w-]+)/.+)', name)):
            raise ValueError('unsafe destination '+name)
        current = fingerprint(path.read_bytes()) if path.exists() else None
        if current == wanted.get(name):
            continue
        if name in old and current and current != old[name]:
            raise ValueError('locally edited installed file '+name)
        changes.append(name)
    skipped = sorted({name.split('/')[0] for name in old} - active)
    if skipped:
        print('NOT CHECKED', ', '.join(skipped), '(installed earlier, client not selected now)')
    for name in changes:
        print('drift' if verify else 'updating', name)
        if not verify:
            if name in files:
                atomic(home/name, files[name])
                if fingerprint((home/name).read_bytes()) != wanted[name]:
                    raise IOError(name)
            else:
                (home/name).unlink()
    if not verify and wanted != old:
        atomic(state, json.dumps(wanted, indent=2, sort_keys=True).encode())
    return not changes or not verify


def ignore(home, verify):
    result = subprocess.run(['git','config','--global','--path','--get','core.excludesFile'],
                            capture_output=True, text=True)
    if result.returncode not in (0, 1):
        raise ValueError(result.stderr)
    path = (Path(result.stdout.strip()) if result.returncode == 0 else
            Path(os.environ.get('XDG_CONFIG_HOME', home/'.config'))/'git/ignore')
    if not path.is_absolute():
        raise ValueError('use absolute git excludes path')
    data = path.read_bytes() if path.exists() else b''
    if b'.ai-pipeline/' in data.splitlines():
        return True
    if verify:
        print('missing ignore rule', path)
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('ab') as file:
        file.write((b'\n' if data and not data.endswith(b'\n') else b'')+b'.ai-pipeline/\n')
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--claude', action='store_true')
    parser.add_argument('--mcp-server', default=os.getenv('AI_PIPELINE_MCP_SERVER'))
    args = parser.parse_args()
    home = Path.home().resolve()
    codex = (home/'.codex').exists() or bool(shutil.which('codex'))
    ok = sync(home, payload(codex, args.claude, args.mcp_server), args.verify)
    ok = ignore(home, args.verify) and ok
    print('Verified' if ok else 'Installation differs')
    return int(not ok)


if __name__ == '__main__':
    sys.exit(main())
