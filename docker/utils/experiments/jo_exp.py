#!/usr/bin/env python3
"""jo_exp: experiments (new algorithms on trial) for the jo-zotac stack.

An experiment is a folder experiments/<name>/ holding a MANIFEST (experiment.yaml) and a Jo adapter launch
file. The manifest is the only way in: it says where the code comes from (repo + pinned ref), which ROS
packages it builds, which nodes it runs and which topics it publishes. Without a valid manifest an
experiment is not cloned, not built and not launched. Handbook: docs/stack/experiments.md.

  jo_exp new <name>                 scaffold experiments/<name>/ from experiments/_template/
  jo_exp check [<name>... | --all]  validate manifests (and the cloned source, if present)
  jo_exp sync [<name>...]           clone / check out each source at its pinned ref
  jo_exp build                      (container entrypoint) build the experiments in $JO_EXPERIMENTS
  jo_exp list                       experiments, their state and whether they're active
  jo_exp record-params <profile> <out.yaml>   recording params = profile + active experiments' topics
  jo_exp audit [--watch DELAY]      live topics that no recording profile or manifest covers

Needs only python3 + PyYAML (check/new also run on the laptop and in CI).
"""
import argparse
import fnmatch
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
EXP_DIR = os.environ.get('JO_EXPERIMENTS_DIR') or os.path.join(REPO_ROOT, 'experiments')
REC_DIR = os.path.abspath(os.path.join(HERE, '..', 'recording'))
WS = os.path.join(EXP_DIR, '.ws')                  # build/, install/, log/, gen/, status.yaml (gitignored)
STATUS = os.path.join(WS, 'status.yaml')
GEN_PKG = 'jo_experiments'                         # generated package: DendROS groups + the include launch
TEMPLATE = '_template'
# Written at image build by image_apt.py: which experiments' apt packages were installed, or why not
IMAGE_APT_REPORT = os.environ.get('JO_EXPERIMENTS_APT_REPORT', '/opt/jo_experiments_apt.yaml')

NAME_RE = re.compile(r'^[a-z][a-z0-9_]*$')
TOPIC_RE = re.compile(r'^/[A-Za-z0-9_/~{}]+$')
HEX_RE = re.compile(r'^#[0-9A-Fa-f]{6}$')
DEB_RE = re.compile(r'^[a-z0-9][a-z0-9+.-]+$')
# Group colours of jo_bringup/config/dendROS.yaml: an experiment must not look like the core stack
RESERVED_COLORS = {'#4FA3FF', '#FF6FB5', '#B48CFF', '#36D6C3', '#5BD65B', '#FFFFFF', '#8C8C8C'}
RESERVED_LABELS = {'SENS', 'BASE', 'GLIM', 'LOC', 'NAV', 'MIS', 'SYS'}
REQUIRED = ('name', 'description', 'owner', 'source', 'packages', 'launch', 'nodes', 'topics', 'dendros')

RED, YEL, GRN, BLD, RST = '\033[1;31m', '\033[1;33m', '\033[1;32m', '\033[1m', '\033[0m'
TAG = '[jo_exp]'


def err(msg):
    print(f'{RED}{TAG} ERROR:{RST} {msg}', file=sys.stderr, flush=True)


def warn(msg):
    print(f'{YEL}{TAG} WARNING:{RST} {msg}', file=sys.stderr, flush=True)


def info(msg):
    print(f'{TAG} {msg}', flush=True)


# ----------------------------------------------------------------------------------------------- manifests

def all_names():
    if not os.path.isdir(EXP_DIR):
        return []
    return sorted(d for d in os.listdir(EXP_DIR)
                  if os.path.isdir(os.path.join(EXP_DIR, d)) and not d.startswith(('.', '_')))


def active_names():
    """$JO_EXPERIMENTS: comma/space separated names (.env or compose.override.yaml)."""
    return [n for n in re.split(r'[,\s]+', os.environ.get('JO_EXPERIMENTS', '')) if n]


def exp_path(name, *parts):
    return os.path.join(EXP_DIR, name, *parts)


def load_manifest(name):
    path = exp_path(name, 'experiment.yaml')
    if not os.path.isfile(path):
        raise ValueError(f'{name}: no manifest ({path}). Every experiment needs one: '
                         f'`jo_exp new {name}` creates it from the template')
    with open(path) as f:
        m = yaml.safe_load(f)
    if not isinstance(m, dict):
        raise ValueError(f'{name}: {path} is not a YAML mapping')
    return m


def src_packages(name):
    """{package name: path} of every package.xml under experiments/<name>/src (COLCON_IGNORE respected)."""
    root = exp_path(name, 'src')
    found = {}
    for dirpath, dirnames, filenames in os.walk(root):
        if 'COLCON_IGNORE' in filenames:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if not d.startswith('.')]
        if 'package.xml' in filenames:
            try:
                pkg = ET.parse(os.path.join(dirpath, 'package.xml')).getroot().findtext('name').strip()
            except Exception:
                pkg = os.path.basename(dirpath)
            found[pkg] = dirpath
            dirnames[:] = []
    return found


def validate(name, check_src=True):
    """List of problems (empty = valid). Strict on purpose: a half-filled manifest is a lost topic later."""
    try:
        m = load_manifest(name)
    except Exception as e:
        return [str(e)]
    p = []
    for k in REQUIRED:
        if k not in m or m[k] in (None, '', [], {}):
            p.append(f'missing or empty field `{k}`')
    if p:
        return p
    if m['name'] != name:
        p.append(f'`name: {m["name"]}` differs from the folder name `{name}`')
    if not NAME_RE.match(name):
        p.append(f'name `{name}`: use lowercase letters, digits and _ (it becomes a DendROS group)')
    if 'TODO' in yaml.safe_dump(m):
        p.append('the manifest still contains TODO placeholders from the template')
    src = m['source']
    if not isinstance(src, dict) or not src.get('repo') or not src.get('ref'):
        p.append('`source` needs `repo` and `ref` (a commit or tag: experiments are pinned)')
    elif str(src['ref']) in ('main', 'master', 'dev', 'HEAD'):
        p.append(f'`source.ref: {src["ref"]}` is a branch: pin a commit or a tag')
    for k in ('packages', 'nodes', 'topics'):
        if not isinstance(m[k], list) or not all(isinstance(x, str) and x for x in m[k]):
            p.append(f'`{k}` must be a list of strings')
    if not p:
        bad = [t for t in m['topics'] if not TOPIC_RE.match(t)]
        if bad:
            p.append(f'topics must be absolute names (/ns/topic): {bad}')
        dup = {t for t in m['topics'] if m['topics'].count(t) > 1}
        if dup:
            p.append(f'duplicate topics: {sorted(dup)}')
    # optional fields
    for k in ('apt', 'best_effort', 'rosdep_skip', 'depends', 'after'):
        if k in m and m[k] is not None and (not isinstance(m[k], list)
                                            or not all(isinstance(x, str) and x for x in m[k])):
            p.append(f'`{k}` must be a list of strings (or absent)')
    if not p:
        bad = [x for x in (m.get('apt') or []) if not DEB_RE.match(x)]
        if bad:
            p.append(f'apt: not Debian package names: {bad}')
        bad = [t for t in (m.get('best_effort') or []) if t not in m['topics']]
        if bad:
            p.append(f'best_effort topics must also be in `topics`: {bad}')
        for k in ('depends', 'after'):
            for d in m.get(k) or []:
                if d == name:
                    p.append(f'`{k}`: an experiment cannot depend on itself')
                elif not os.path.isfile(exp_path(d, 'experiment.yaml')):
                    p.append(f'`{k}`: no experiment `{d}` (experiments/{d}/experiment.yaml)')
    if not os.path.isfile(exp_path(name, str(m['launch']))):
        p.append(f'launch file `{m["launch"]}` not found in experiments/{name}/')
    d = m['dendros']
    if not isinstance(d, dict) or not d.get('label') or not d.get('color'):
        p.append('`dendros` needs `label` and `color` (its log group)')
    else:
        if not HEX_RE.match(str(d['color'])):
            p.append(f'dendros.color `{d["color"]}`: use #RRGGBB')
        elif str(d['color']).upper() in RESERVED_COLORS:
            p.append(f'dendros.color {d["color"]} is a core-stack group colour (jo_bringup/config/dendROS.yaml)')
        if str(d['label']).upper() in RESERVED_LABELS:
            p.append(f'dendros.label {d["label"]} is a core-stack group label')
    if check_src and not p and os.path.isdir(exp_path(name, 'src')):
        found = src_packages(name)
        undeclared = sorted(set(found) - set(m['packages']))
        missing = sorted(set(m['packages']) - set(found))
        if undeclared:
            p.append(f'packages in the source but not in the manifest: {undeclared} '
                     f'(declare them, or put a COLCON_IGNORE file in their folder)')
        if missing:
            p.append(f'packages in the manifest but not in the source: {missing}')
    return p


def cmd_check(args):
    names = all_names() if args.all or not args.names else args.names
    if not names:
        info('no experiments')
        return 0
    others = {}
    bad = 0
    for n in names:
        probs = validate(n, check_src=not args.no_src)
        if not probs:  # cross-experiment clashes
            m = load_manifest(n)
            for key in (('color', str(m['dendros']['color']).upper()), ('label', str(m['dendros']['label']))):
                if key in others:
                    probs.append(f'dendros.{key[0]} {key[1]} already used by {others[key]}')
                others[key] = n
        if probs:
            bad += 1
            err(f'{n}: invalid manifest')
            for x in probs:
                print(f'    - {x}', file=sys.stderr)
        else:
            print(f'{GRN}{TAG} {n}: OK{RST}')
    return 1 if bad else 0


def cmd_new(args):
    name = args.name
    if not NAME_RE.match(name):
        err(f'`{name}`: use lowercase letters, digits and _')
        return 1
    dst = exp_path(name)
    if os.path.exists(dst):
        err(f'{dst} already exists')
        return 1
    shutil.copytree(exp_path(TEMPLATE), dst)
    mpath = os.path.join(dst, 'experiment.yaml')
    with open(mpath) as f:
        text = f.read().replace('name: TODO_name', f'name: {name}')
    with open(mpath, 'w') as f:
        f.write(text)
    info(f'created experiments/{name}/. Now fill experiment.yaml (every TODO) and launch/jo.launch.py,')
    info(f'then `jo_exp sync {name}` and `jo_exp check {name}`. Handbook: docs/stack/experiments.md')
    return 0


# ----------------------------------------------------------------------------------------------- source

def git(*a, cwd=None, check=True):
    return subprocess.run(['git', *a], cwd=cwd, check=check, capture_output=True, text=True)


def source_state(name, m):
    """(head, dirty) of experiments/<name>/src, or (None, None) if it isn't a clone."""
    src = exp_path(name, 'src')
    if not os.path.isdir(os.path.join(src, '.git')):
        return None, None
    head = git('rev-parse', 'HEAD', cwd=src, check=False).stdout.strip()
    dirty = bool(git('status', '--porcelain', cwd=src, check=False).stdout.strip())
    return head, dirty


def sync_one(name):
    m = load_manifest(name)
    src = exp_path(name, 'src')
    repo, ref = m['source']['repo'], str(m['source']['ref'])
    if not os.path.isdir(src):
        info(f'{name}: cloning {repo}')
        r = git('clone', '-q', repo, src, check=False)
        if r.returncode:
            raise RuntimeError(f'{name}: clone failed: {r.stderr.strip()}')
    head, dirty = source_state(name, m)
    if head is None:
        raise RuntimeError(f'{name}: {src} exists but is not a git clone')
    if head.startswith(ref) or git('rev-parse', ref + '^{commit}', cwd=src, check=False).stdout.strip() == head:
        info(f'{name}: at {ref}')
        return
    if dirty:
        warn(f'{name}: src has local changes and is at {head[:8]}, not {ref}: left as it is')
        return
    if git('cat-file', '-e', ref + '^{commit}', cwd=src, check=False).returncode:
        git('fetch', '-q', '--all', '--tags', cwd=src, check=False)
    r = git('checkout', '-q', ref, cwd=src, check=False)
    if r.returncode:
        raise RuntimeError(f'{name}: checkout {ref} failed: {r.stderr.strip()}')
    info(f'{name}: checked out {ref}')


def cmd_sync(args):
    rc = 0
    for n in args.names or active_names() or all_names():
        try:
            sync_one(n)
        except Exception as e:
            err(str(e))
            rc = 1
    return rc


# ----------------------------------------------------------------------------------------------- build

def write_generated_package(status):
    """experiments/.ws/gen/jo_experiments: DendROS groups of the built experiments + the include launch.
    jo_bringup.launch.py names this package literally, which is how DendROS finds and merges its config."""
    gen = os.path.join(WS, 'gen', GEN_PKG)
    if os.path.isdir(gen):
        shutil.rmtree(gen)
    os.makedirs(os.path.join(gen, 'config'))
    os.makedirs(os.path.join(gen, 'launch'))
    with open(os.path.join(gen, 'package.xml'), 'w') as f:
        f.write(f'''<?xml version="1.0"?>
<package format="3">
  <name>{GEN_PKG}</name>
  <version>0.0.0</version>
  <description>GENERATED by docker/utils/experiments/jo_exp.py at container start: do not edit.</description>
  <maintainer email="jo_exp@example.com">jo_exp</maintainer>
  <license>none</license>
  <buildtool_depend>ament_cmake</buildtool_depend>
  <export><build_type>ament_cmake</build_type></export>
</package>
''')
    with open(os.path.join(gen, 'CMakeLists.txt'), 'w') as f:
        f.write(f'''cmake_minimum_required(VERSION 3.8)
project({GEN_PKG} NONE)
find_package(ament_cmake REQUIRED)
install(DIRECTORY config launch DESTINATION share/${{PROJECT_NAME}})
ament_package()
''')
    groups = {}
    for name, st in status.items():
        if st['state'] != 'built':
            continue
        d = load_manifest(name)['dendros']
        g = {'color': d['color'], 'label': d['label'], 'nodes': list(load_manifest(name)['nodes'])}
        if d.get('highlight'):
            g['highlight'] = d['highlight']
        groups[f'exp_{name}'] = g
    with open(os.path.join(gen, 'config', 'dendROS.yaml'), 'w') as f:
        f.write('# GENERATED by jo_exp.py from the experiments\' manifests (dendros: section). Do not edit.\n')
        yaml.safe_dump({'groups': groups} if groups else {'groups': {}}, f, sort_keys=False)
    with open(os.path.join(gen, 'config', 'status.yaml'), 'w') as f:
        yaml.safe_dump(status, f, sort_keys=True)
    with open(os.path.join(gen, 'config', 'meta.yaml'), 'w') as f:
        yaml.safe_dump({'tool': os.path.abspath(__file__), 'experiments_dir': EXP_DIR}, f)
    shutil.copy(os.path.join(HERE, 'experiments.launch.py'), os.path.join(gen, 'launch'))
    return gen


def colcon(base_paths, packages):
    cmd = ('[ -f install/setup.bash ] && source install/setup.bash; '
           'colcon build --symlink-install --base-paths ' + ' '.join(base_paths) +
           ' --packages-select ' + ' '.join(packages) +
           ' --cmake-args -DCMAKE_BUILD_TYPE=Release')
    return subprocess.run(['bash', '-c', cmd], cwd=WS).returncode


def missing_apt(m):
    """apt packages of the manifest that are not installed in this image ([] where dpkg is unavailable)."""
    pkgs = m.get('apt') or []
    if not pkgs or not shutil.which('dpkg-query'):
        return []
    out = []
    for pkg in pkgs:
        r = subprocess.run(['dpkg-query', '-W', '-f=${Status}', pkg], capture_output=True, text=True)
        if r.returncode or 'install ok installed' not in r.stdout:
            out.append(pkg)
    return out


def image_apt_report():
    try:
        with open(IMAGE_APT_REPORT) as f:
            return yaml.safe_load(f) or {}
    except OSError:
        return {}


def apt_problem(name, m):
    """Why the manifest's apt: packages are not in the image ('' if they are)."""
    miss = missing_apt(m)
    if not miss:
        return ''
    rep = image_apt_report().get(name) or {}
    if rep.get('state') == 'skipped':
        return (f'apt packages not in the image: {", ".join(miss)}. The image build skipped them: {rep["reason"]}. '
                f'Fix `apt:` in experiments/{name}/experiment.yaml and rebuild the image (docker compose build)')
    return (f'apt packages not in the image: {", ".join(miss)}. The image was built before the manifest listed '
            f'them: rebuild it (docker compose build)')


def rosdep_problem(name, m):
    """System packages the source's package.xml files need and the image lacks ('' if none, or no rosdep).
    Keys rosdep can't resolve (source-built packages, other experiments) only warn: colcon has the last word."""
    if not shutil.which('rosdep'):
        return ''
    cmd = ['rosdep', 'check', '--from-paths', exp_path(name, 'src'), '--ignore-src',
           '--rosdistro', os.environ.get('ROS_DISTRO', 'jazzy')]
    for t in ('build', 'buildtool', 'build_export', 'exec'):
        cmd += ['-t', t]
    if m.get('rosdep_skip'):
        cmd += ['--skip-keys', ' '.join(m['rosdep_skip'])]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except Exception as e:
        warn(f'{name}: rosdep check did not run ({e})')
        return ''
    out = r.stdout + r.stderr
    unresolved = sorted(set(re.findall(r'Cannot locate rosdep definition for \[([^\]]+)\]', out)))
    if unresolved:
        warn(f'{name}: rosdep cannot resolve {", ".join(unresolved)} (built from source? another experiment?): '
             f'not checked')
    missing = []
    if 'have not been satisfied' in out or 'have not been satisified' in out:
        for line in out.split('satisf', 1)[1].splitlines()[1:]:
            parts = line.split()
            if len(parts) == 2 and re.match(r'^[a-z]+$', parts[0]):
                missing.append(parts[1] if parts[0] == 'apt' else f'{parts[1]} ({parts[0]})')
    if not missing:
        return ''
    return (f'the package.xml files need system packages the image lacks: {", ".join(missing)}. Add them to '
            f'`apt:` in experiments/{name}/experiment.yaml and rebuild the image (docker compose build). '
            f'A false alarm: list its rosdep key in `rosdep_skip:`')


def build_order(names):
    """(ordered names, {name: problem}). An experiment comes after everything in its `depends:` (required: built
    first, or it isn't built) and `after:` (only if that one is in $JO_EXPERIMENTS too). Otherwise the
    $JO_EXPERIMENTS order is kept. Experiments in a dependency cycle get a problem."""
    deps = {}
    for n in names:
        try:
            m = load_manifest(n)
            ds = [d for d in (m.get('depends') or []) + (m.get('after') or []) if isinstance(d, str)]
        except Exception:
            ds = []
        deps[n] = [d for d in ds if d in names and d != n]
    order, done, problems = [], set(), {}
    while len(done) < len(names):
        ready = [n for n in names if n not in done and all(d in done for d in deps[n])]
        if not ready:
            for n in names:
                if n not in done:
                    problems[n] = 'dependency cycle between ' + ', '.join(x for x in names if x not in done)
                    order.append(n)
            break
        order.append(ready[0])
        done.add(ready[0])
    return order, problems


def cmd_build(args):
    """Never fails the container: a broken experiment is reported and skipped, the robot still comes up."""
    os.makedirs(WS, exist_ok=True)
    names, order_problems = build_order(active_names())
    status = {}
    for n in names:
        st = status[n] = {'state': 'invalid', 'error': '', 'ref': '', 'head': '', 'dirty': False,
                          'dir': exp_path(n)}
        if not os.path.isdir(exp_path(n)):
            st['error'] = f'experiments/{n}/ does not exist'
            err(f'{n}: {st["error"]}')
            continue
        if n in order_problems:
            st['error'] = order_problems[n]
            err(f'{n}: NOT built: {st["error"]}')
            continue
        try:
            unmet = [d for d in (load_manifest(n).get('depends') or [])
                     if isinstance(d, str) and (status.get(d) or {}).get('state') != 'built']
        except Exception:
            unmet = []
        if unmet:
            st['state'] = 'failed'
            st['error'] = (f'depends on {", ".join(unmet)}, which is not built (add it to JO_EXPERIMENTS, '
                           f'or see its own error)')
            err(f'{n}: NOT built: {st["error"]}')
            continue
        probs = validate(n, check_src=False)   # nothing is cloned for an invalid manifest
        if not probs:
            try:
                if not os.path.isdir(exp_path(n, 'src')):
                    sync_one(n)
            except Exception as e:
                st['error'] = str(e)
                err(f'{n}: {e}')
                continue
            probs = validate(n)
        if probs:
            st['error'] = '; '.join(probs)
            err(f'{n}: invalid manifest, NOT built:')
            for x in probs:
                print(f'    - {x}', file=sys.stderr)
            continue
        m = load_manifest(n)
        problem = apt_problem(n, m) or rosdep_problem(n, m)
        if problem:  # never installed at container start: the image build installs the manifests' apt: lists
            st['state'] = 'failed'
            st['error'] = problem
            err(f'{n}: NOT built: {problem}')
            continue
        head, dirty = source_state(n, m)
        st.update(ref=str(m['source']['ref']), head=head or '', dirty=bool(dirty))
        if head and not head.startswith(st['ref']):
            warn(f'{n}: src is at {head[:8]}, the manifest pins {st["ref"]} (`jo_exp sync {n}` to align)')
        if dirty:
            warn(f'{n}: src has uncommitted changes: bags recorded now are not reproducible from the manifest')
        info(f'{n}: building {", ".join(m["packages"])}')
        if colcon([exp_path(n, 'src')], m['packages']):
            st['state'] = 'failed'
            st['error'] = 'colcon build failed (see the output above)'
            err(f'{n}: build FAILED: it will not launch')
        else:
            st['state'] = 'built'
            st['error'] = ''
    gen = write_generated_package(status)
    if colcon([os.path.dirname(gen)], [GEN_PKG]):
        err(f'{GEN_PKG} (generated) failed to build: no experiment can be launched')
    with open(STATUS, 'w') as f:
        yaml.safe_dump(status, f, sort_keys=True)
    built = [n for n, s in status.items() if s['state'] == 'built']
    if names:
        info(f'experiments built: {", ".join(built) or "none"}; '
             f'failed/invalid: {", ".join(n for n in names if n not in built) or "none"}')
    return 0


def read_status():
    if not os.path.isfile(STATUS):
        return {}
    with open(STATUS) as f:
        return yaml.safe_load(f) or {}


def cmd_list(args):
    status = read_status()
    act = active_names()
    names = sorted(set(all_names()) | set(status))
    if not names:
        info('no experiments (experiments/<name>/experiment.yaml; `jo_exp new <name>`)')
    for n in names:
        st = status.get(n, {})
        state = st.get('state', 'not built')
        colour = GRN if state == 'built' else (RED if state in ('failed', 'invalid') else '')
        extra = f'  {st["error"]}' if st.get('error') else ''
        mark = '*' if n in act else ' '
        print(f' {mark} {BLD}{n:24}{RST} {colour}{state}{RST}{extra}')
    print('   (* = in $JO_EXPERIMENTS)')
    return 0


# ----------------------------------------------------------------------------------------------- recording

def profile_topics(profile):
    with open(os.path.join(REC_DIR, f'{profile}.yaml')) as f:
        p = yaml.safe_load(f)
    return p, p['/**']['ros__parameters']['record']['topics']


def built_experiment_topics(key='topics'):
    """{topic: experiment} of the experiments built in this container (manifest field `key`)."""
    out = {}
    for n, st in read_status().items():
        if st.get('state') == 'built':
            for t in load_manifest(n).get(key) or []:
                out.setdefault(t, n)
    return out


# rosbag2 needs every field of a QoS override (same profile as recording/qos_overrides.yaml)
BEST_EFFORT = {'history': 'keep_last', 'depth': 30, 'reliability': 'best_effort', 'durability': 'volatile',
               'deadline': {'sec': 0, 'nsec': 0}, 'lifespan': {'sec': 0, 'nsec': 0},
               'liveliness': 'system_default', 'liveliness_lease_duration': {'sec': 0, 'nsec': 0},
               'avoid_ros_namespace_conventions': False}


def cmd_record_params(args):
    p, topics = profile_topics(args.profile)
    extra = [t for t in built_experiment_topics() if t not in topics]
    p['/**']['ros__parameters']['record']['topics'] = topics + extra
    # the experiments' heavy topics (best_effort:) join the profile's QoS overrides
    be = built_experiment_topics('best_effort')
    prm = p['/**']['ros__parameters']['record']
    qpath = prm.get('qos_profile_overrides_path')
    if be:
        qos = {}
        if qpath and not os.path.isfile(qpath):  # outside the container: the repo's copy
            qpath = os.path.join(REC_DIR, os.path.basename(qpath))
        if qpath and os.path.isfile(qpath):
            with open(qpath) as f:
                qos = yaml.safe_load(f) or {}
        for t in be:
            qos.setdefault(t, dict(BEST_EFFORT))
        qout = os.path.splitext(args.out)[0] + '_qos.yaml'
        with open(qout, 'w') as f:
            f.write('# GENERATED by jo_exp.py: qos_overrides.yaml + the experiments\' best_effort topics.\n')
            yaml.safe_dump(qos, f, sort_keys=False)
        prm['qos_profile_overrides_path'] = qout
    with open(args.out, 'w') as f:
        f.write(f'# GENERATED by jo_exp.py: {args.profile}.yaml + the topics of the built experiments.\n'
                f'# Topics: {len(topics) + len(extra)} ({len(topics)} + {len(extra)} from experiments)\n')
        yaml.safe_dump(p, f, sort_keys=False)
    if extra:
        built = sorted(n for n, s in read_status().items() if s.get('state') == 'built')
        info(f'recording {len(extra)} more topics from the experiments ({", ".join(built)})')
    return 0


def snapshot(args):
    """Experiments state next to a bag (<bag>.experiments.yaml): which code produced its experiment topics."""
    status = {n: s for n, s in read_status().items()}
    with open(args.out, 'w') as f:
        yaml.safe_dump({'experiments': status, 'JO_EXPERIMENTS': os.environ.get('JO_EXPERIMENTS', '')}, f)
    return 0


def not_recorded_patterns():  # docker/utils/recording/not_recorded.yaml
    path = os.path.join(REC_DIR, 'not_recorded.yaml')
    if not os.path.isfile(path):
        return []
    with open(path) as f:
        return [e['topic'] if isinstance(e, dict) else e for e in (yaml.safe_load(f) or {}).get('topics', [])]


def live_topics():
    r = subprocess.run(['ros2', 'topic', 'list'], capture_output=True, text=True, timeout=30)
    return set(r.stdout.split())


def publishers(topic):
    r = subprocess.run(['ros2', 'topic', 'info', '-v', topic], capture_output=True, text=True, timeout=15)
    nodes, ns = [], ''
    for line in r.stdout.splitlines():
        line = line.strip()
        if line.startswith('Node name:'):
            name = line.split(':', 1)[1].strip()
        elif line.startswith('Node namespace:'):
            ns = line.split(':', 1)[1].strip()
        elif line.startswith('Endpoint type:') and 'PUBLISHER' in line:
            nodes.append((ns.rstrip('/') + '/' + name) if ns not in ('', '/') else '/' + name)
    return nodes


def audit_once(reported):
    covered = set(built_experiment_topics())
    for prof in ('record_all', 'record_compressed', 'record_sensors'):
        covered |= set(profile_topics(prof)[1])
    ignore = not_recorded_patterns()
    missing = sorted(t for t in live_topics() - covered - reported
                     if not any(fnmatch.fnmatchcase(t, pat) for pat in ignore))
    by_pub = {}   # one grouped warning per check: {publishers: [topics]}
    for t in missing:
        pubs = publishers(t)
        if not pubs:
            continue  # subscribers only: nothing to record
        reported.add(t)
        by_pub.setdefault(', '.join(sorted(pubs)), []).append(t)
    if by_pub:
        n = sum(len(v) for v in by_pub.values())
        lines = [f'{n} published topic{"s" if n > 1 else ""} NOT RECORDED. Add each to its experiment\'s manifest '
                 f'(topics:), to the recording profiles, or to recording/not_recorded.yaml with a reason:']
        for pubs, topics in sorted(by_pub.items()):
            lines.append(f'    published by {pubs}:')
            lines += [f'        {t}' for t in topics]
        warn('\n'.join(lines))
    return missing


def cmd_audit(args):
    reported = set()
    if args.watch is None:
        audit_once(reported)
        return 0
    time.sleep(args.watch)
    while True:
        try:
            audit_once(reported)
        except Exception as e:
            warn(f'audit: {e}')
        time.sleep(args.period)


# ----------------------------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(prog='jo_exp', description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('new'); s.add_argument('name'); s.set_defaults(f=cmd_new)
    s = sub.add_parser('check'); s.add_argument('names', nargs='*'); s.add_argument('--all', action='store_true')
    s.add_argument('--no-src', action='store_true', help='manifests only (CI: no clones)'); s.set_defaults(f=cmd_check)
    s = sub.add_parser('sync'); s.add_argument('names', nargs='*'); s.set_defaults(f=cmd_sync)
    s = sub.add_parser('build'); s.set_defaults(f=cmd_build)
    s = sub.add_parser('list'); s.set_defaults(f=cmd_list)
    s = sub.add_parser('record-params'); s.add_argument('profile'); s.add_argument('out')
    s.set_defaults(f=cmd_record_params)
    s = sub.add_parser('snapshot'); s.add_argument('out'); s.set_defaults(f=snapshot)
    s = sub.add_parser('audit'); s.add_argument('--watch', type=float, metavar='DELAY', default=None,
                                                help='first check after DELAY s, then every --period s')
    s.add_argument('--period', type=float, default=60.0); s.set_defaults(f=cmd_audit)
    a = ap.parse_args()
    sys.exit(a.f(a))


if __name__ == '__main__':
    main()
