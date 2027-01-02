"""Pinned local evidence reads and sidecar-only audit recording."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parent.parent
P = 'conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102'
E = P + '/experiments'
F = E + '/evidence/e5-reading-v2'
CBASE = 'evaluation/pedigree/comparators/preparation-20270102'
ROOTS = {
    'R': Path('/workspace/scratch/2ad9753960bb/rcagent-research'),
    'M': Path('/workspace/scratch/2ad9753960bb/rcagent'),
    'C': Path('/workspace/scratch/3ba1b93427a8/rcagent-c'),
}
PINS = {
    'R': 'a572f2e51c6583ac6f23a4980ad5d43857d1dbfc',
    'M': '08ba6a0648cd60f0b0b126b30b7183be92c7b266',
    'C': '24f67bab3bdcdf67d0d967092fb920d86ff1c02e',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def blob_id(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


class Evidence:
    def __init__(self):
        self.trees = {}
        self.reads = {}
        self.commands = []

    def git(self, repo, *args):
        cmd = ['git', '--no-optional-locks', *args]
        r = subprocess.run(cmd, cwd=ROOTS[repo], capture_output=True,
                           env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})
        self.commands.append({'repo': repo, 'argv': cmd, 'exit_code': r.returncode,
                              'stdout_bytes': len(r.stdout), 'stdout_sha256': digest(r.stdout),
                              'stderr': r.stderr.decode(errors='replace')})
        if r.returncode:
            raise RuntimeError(self.commands[-1])
        return r.stdout

    def tree(self, repo, rev=None):
        rev = rev or PINS[repo]
        if (repo, rev) not in self.trees:
            rows = self.git(repo, 'ls-tree', '-rz', rev).split(b'\0')
            self.trees[(repo, rev)] = {
                row.split(b'\t', 1)[1].decode(): row.split(b'\t', 1)[0].split()[2].decode()
                for row in rows if row
            }
        return self.trees[(repo, rev)]

    def read(self, repo, rel, rev=None):
        rev = rev or PINS[repo]
        if Path(rel).is_absolute() or '..' in Path(rel).parts:
            raise ValueError('Evidence path must be repository-relative: ' + rel)
        expected = self.tree(repo, rev).get(rel)
        if expected is None:
            raise FileNotFoundError(f'{repo}@{rev}:{rel}')
        p = ROOTS[repo] / rel
        data = p.read_bytes() if p.is_file() else b''
        worktree_match = blob_id(data) == expected
        if not worktree_match:
            data = self.git(repo, 'show', rev + ':' + rel)
        if blob_id(data) != expected:
            raise RuntimeError('Pinned Git blob mismatch: ' + rel)
        self.reads[(repo, rev, rel)] = {
            'repo': repo, 'revision': rev, 'path': rel, 'git_blob': expected,
            'bytes': len(data), 'sha256': digest(data), 'worktree_matches_pin': worktree_match,
        }
        return data

    def load(self, repo, rel, rev=None):
        return json.loads(self.read(repo, rel, rev))

    def snapshot(self, repo):
        return {'root': str(ROOTS[repo]), 'pinned_revision': PINS[repo],
                'head': self.git(repo, 'rev-parse', 'HEAD').decode().strip(),
                'tree': self.git(repo, 'rev-parse', PINS[repo] + '^{tree}').decode().strip(),
                'status_porcelain': self.git(repo, 'status', '--porcelain=v1', '--untracked-files=all').decode()}


def save(name, data):
    p = OUT / 'new-verification' / name
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    total = sum(x.stat().st_size for x in OUT.rglob('*') if x.is_file())
    if total > 50_000_000:
        raise RuntimeError('Sidecar output budget exceeded')
    return p


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
