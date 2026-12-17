"""Notes folder and plan approval. Commands: path, approve, check, review. Only review never stops over the plan."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys


def git(*args):
    done = subprocess.run(['git', *args], capture_output=True, text=True, encoding='utf-8')
    return done.returncode, done.stdout.strip()


def need(ok, reason):
    if not ok:
        sys.exit('STOP ' + reason)


def folder():
    code, root = git('rev-parse', '--show-toplevel')
    need(code == 0, 'not a Git repository')
    code, branch = git('symbolic-ref', '--short', 'HEAD')
    need(code == 0, 'detached HEAD')
    name = branch.replace('/', '-')
    # Earlier versions added a hash to the folder name. Keep using such a folder if it exists.
    hashed = name + '-' + hashlib.sha256(branch.encode()).hexdigest()[:12]
    if (Path(root) / '.ai-pipeline' / hashed / 'plan.md').is_file():
        name = hashed
    notes = Path(root).resolve() / '.ai-pipeline' / name
    need(notes.resolve() == notes, 'notes folder is behind a link')
    need(git('-C', root, 'check-ignore', '-q', '.ai-pipeline/probe')[0] == 0, '.ai-pipeline is not ignored')
    need(not git('-C', root, 'ls-files', '--', '.ai-pipeline')[1], '.ai-pipeline has tracked files')
    return notes, branch


def main(command):
    notes, branch = folder()
    if command == 'path':
        notes.mkdir(parents=True, exist_ok=True)
        print(notes)
        return
    plan = notes / 'plan.md'
    problems = []
    if not plan.is_file():
        need(command == 'review', 'no plan.md in ' + str(notes))
        print('WARNING no plan.md')
        print('OK', 'HEAD', git('rev-parse', 'HEAD')[1], notes)
        return
    lines = plan.read_text(encoding='utf-8-sig').splitlines()
    header, body = {}, lines
    while body and (found := re.match(r'(Status|PlanDigest): *(.*)', body[0])):
        header[found[1]] = found[2].strip()
        body = body[1:]
    need(command == 'review' or body, 'empty plan')
    digest = hashlib.sha256('\n'.join(body).encode()).hexdigest()
    fields = dict(re.findall(r'^(Revision|Branch|Initial HEAD): *(\S+)', '\n'.join(body), re.M))
    base = fields.get('Initial HEAD', '')
    if fields.get('Branch', branch) != branch:
        problems.append('plan is for another branch')
    if base and git('merge-base', '--is-ancestor', base, 'HEAD')[0]:
        problems.append('initial HEAD is not in this branch')
        base = ''
    if command == 'approve':
        need(not problems, '; '.join(problems))
        plan.write_text('\n'.join(['Status: Approved', 'PlanDigest: ' + digest, *body]) + '\n', encoding='utf-8')
    else:
        if header.get('Status') != 'Approved':
            problems.append('plan is not approved')
        elif 'PlanDigest' not in header:
            print('WARNING older plan without a digest, so later edits cannot be detected')
        elif header['PlanDigest'] != digest:
            problems.append('plan changed after approval')
        names = ['-c', 'core.quotepath=off']
        dirty = set(git(*names, 'diff', '--name-only', 'HEAD')[1].splitlines())
        dirty |= set(git(*names, 'ls-files', '--others', '--exclude-standard', '--full-name', ':/')[1].splitlines())
        changed = set(git(*names, 'diff', '--name-only', base, 'HEAD')[1].splitlines()) if base else set()
        if dirty & changed:
            problems.append('uncommitted changes in files this branch changed: ' + ', '.join(sorted(dirty & changed)))
        if dirty - changed:
            print('UNCOMMITTED, not part of this work:', ', '.join(sorted(dirty - changed)))
        need(command == 'review' or not problems, '; '.join(problems))
        for problem in problems:
            print('WARNING', problem)
    print('OK', 'revision', fields.get('Revision', 'unknown'), 'HEAD', git('rev-parse', 'HEAD')[1], notes)


if __name__ == '__main__':
    need(len(sys.argv) == 2 and sys.argv[1] in ('path', 'approve', 'check', 'review'), 'use path, approve, check or review')
    main(sys.argv[1])
