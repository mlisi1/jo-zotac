#!/usr/bin/env python3
"""Image build step (docker/Dockerfile, experiments' apt layer): install the `apt:` packages of every experiment
manifest. Handbook: docs/stack/experiments.md.

  image_apt.py extract <manifests dir> <lists.yaml>   (build stage exp_apt) the apt: list of every manifest
  image_apt.py install <lists.yaml> <report.yaml>     (apt layer) install them

<manifests dir> holds experiments/<name>/experiment.yaml (.dockerignore sends only the manifests to the build).
Extracting in a separate stage keys the apt layer's cache on the lists alone: editing a manifest's topics does not
re-download anything.
Every experiment is handled on its own, in name order: its packages are installed only if a dry run shows that
they install cleanly and touch nothing already in the image (no upgrade, no removal: GLIM, Nav2 & co. keep the
versions they were built with). Otherwise its packages are skipped, with the reason in the report, and the image
build goes on: at container start `jo_exp build` marks that experiment failed and prints the reason.
Always exits 0. Run as root. Kept apart from jo_exp.py on purpose: a change here rebuilds the apt layer.
"""
import os
import re
import subprocess
import sys

import yaml

DEB_RE = re.compile(r'^[a-z0-9][a-z0-9+.-]+$')
APT_ENV = dict(os.environ, DEBIAN_FRONTEND='noninteractive')


def manifests(root):
    for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        path = os.path.join(root, name, 'experiment.yaml')
        if name.startswith(('_', '.')) or not os.path.isfile(path):
            continue
        try:
            with open(path) as f:
                m = yaml.safe_load(f) or {}
            pkgs = (m.get('apt') or []) if isinstance(m, dict) else None
        except Exception as e:
            yield name, None, f'manifest not readable: {e}'
            continue
        if not isinstance(pkgs, list) or not all(isinstance(p, str) and DEB_RE.match(p) for p in pkgs):
            yield name, None, '`apt:` is not a list of Debian package names'
            continue
        yield name, pkgs, ''


def apt(*args):
    return subprocess.run(['apt-get', *args], capture_output=True, text=True, env=APT_ENV)


def dry_run_problem(pkgs):
    """'' if `pkgs` install cleanly without upgrading or removing anything installed, else the reason."""
    r = apt('install', '-s', '-y', '--no-install-recommends', *pkgs)
    if r.returncode:
        lines = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith(('E:', ' '))]
        return 'apt cannot install them: ' + ' | '.join(l.strip() for l in lines[:4])
    upgrades = re.findall(r'^Inst (\S+) \[', r.stdout, re.M)   # "Inst pkg [old] (new ...)" = upgrade
    removals = re.findall(r'^Remv (\S+)', r.stdout, re.M)
    if upgrades or removals:
        return ('they would change packages already in the image: '
                + ', '.join([f'upgrade {p}' for p in upgrades[:6]] + [f'remove {p}' for p in removals[:6]]))
    return ''


def extract(root, out):
    lists = {name: {'packages': pkgs or [], 'problem': problem} for name, pkgs, problem in manifests(root)}
    with open(out, 'w') as f:
        yaml.safe_dump({n: v for n, v in lists.items() if v['packages'] or v['problem']}, f, sort_keys=True)
    return 0


def install(lists_path, report_path):
    with open(lists_path) as f:
        lists = yaml.safe_load(f) or {}
    report = {}
    todo = []
    for name in sorted(lists):
        if lists[name]['problem']:
            report[name] = {'state': 'skipped', 'packages': [], 'reason': lists[name]['problem']}
        elif lists[name]['packages']:
            todo.append((name, lists[name]['packages']))
    if todo:
        r = apt('update')
        if r.returncode:
            print('[image_apt] apt-get update failed:', r.stderr.strip()[-500:])
    for name, pkgs in todo:
        problem = dry_run_problem(pkgs)
        if not problem:
            r = apt('install', '-y', '--no-install-recommends', *pkgs)
            if r.returncode:
                problem = 'apt-get install failed: ' + r.stderr.strip()[-300:]
        report[name] = {'state': 'skipped' if problem else 'installed', 'packages': pkgs, 'reason': problem}
        print(f'[image_apt] {name}: ' + (f'SKIPPED ({problem})' if problem else 'installed ' + ' '.join(pkgs)))
    if not todo:
        print('[image_apt] no experiment lists apt packages')
    with open(report_path, 'w') as f:
        f.write('# GENERATED at image build by docker/utils/experiments/image_apt.py: the experiments\' apt packages\n')
        yaml.safe_dump(report, f, sort_keys=True)
    subprocess.run(['bash', '-c', 'rm -rf /var/lib/apt/lists/*'])
    return 0


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] not in ('extract', 'install'):
        sys.exit(__doc__)
    sys.exit((extract if sys.argv[1] == 'extract' else install)(sys.argv[2], sys.argv[3]))
