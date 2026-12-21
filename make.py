#!/usr/bin/env python3
"""Maintainer/CI build tool for PlotDevice (not part of the pip-installable package)

Subcommands:
    dev          set up virtualenv in deps/local with required dependencies
    app          build PlotDevice.app (requires full Xcode install
    py2app       build PlotDevice.app via py2app (requires Xcode command line tools)
    dist         build app (codesigned, notarized, & zipped) and update release.json
    bump         set a new version number in plotdevice/__init__.py and CHANGES.md
    release      draft a GitHub release for the current version and start its CI build
    icon         regenerate app/Resources/Assets.car from app/art/PlotDevice-app.icon
    clean        remove build artifacts
    distclean    also remove the embedded Python frameworks and deps/local
"""
import argparse, os, re, sys, json, plistlib, tempfile
from glob import glob
from shutil import rmtree, copy
from subprocess import call, run, Popen, PIPE
from os.path import join, exists, dirname, basename, abspath, getsize, realpath

ROOT = dirname(abspath(__file__))
sys.path.insert(0, ROOT)
is_framework = realpath(sys.executable).startswith(join(ROOT, 'deps/frameworks', ''))

APP_NAME = 'PlotDevice'
SPARKLE_VERSION = '2.9.6' # the last release supporting macOS 11
SPARKLE_PUBLIC_KEY = '5zC8ra0z+Qwf1DaDi/dqPbwv82xuVQcNkoWb/tOh5Vo=' # EdDSA, with the private key in the login keychain
SPARKLE_URL = 'https://github.com/sparkle-project/Sparkle/releases/download/%(v)s/Sparkle-%(v)s.tar.xz' % {'v': SPARKLE_VERSION}

## Helpers ##

# helpers for dealing with plists & git (spiritual cousins if ever there were)
def info_plist(pth='app/info.plist'):
    info = plistlib.load(open(pth, 'rb'))
    # overwrite the xcode placeholder vars
    info['CFBundleExecutable'] = info['CFBundleName'] = APP_NAME
    return info

def update_plist(pth, **modifications):
    info = plistlib.load(open(pth, 'rb'))
    for key, val in modifications.items():
        if val is None:
            info.pop(key)
        else:
            info[key] = val
    with open(pth, 'wb') as f:
        plistlib.dump(info, f)

def gosub(cmd, on_err=True):
    """Run a shell command and return the output"""
    shell = isinstance(cmd, str)
    proc = Popen(cmd, stdout=PIPE, stderr=PIPE, shell=shell)
    out, err = proc.communicate()
    ret = proc.returncode
    if on_err:
        msg = '%s:\n' % on_err if isinstance(on_err, str) else ''
        if ret != 0:
            print(msg + out.decode('utf8') + err.decode('utf8'))
    return out, err, ret

def last_commit():
    commit_count, _, _ = gosub('git log --oneline | wc -l')
    return 'r%s' % commit_count.decode('utf-8').strip()

def timestamp():
    from datetime import datetime
    return datetime.now().strftime("%a, %d %b %Y %H:%M:%S")

def spawn(cmd, **kwargs):
    run(cmd, check=True, **kwargs)

# release versions are X.Y.Z or X.Y.ZrcN
VERSION_FORMAT = re.compile(r'^(\d+)\.(\d+)\.(\d+)(?:rc(\d+))?$')

def version_key(version):
    major, minor, patch, rc = VERSION_FORMAT.match(version).groups()
    return (int(major), int(minor), int(patch), int(rc) if rc else float('inf'))

def read_version():
    with open('plotdevice/__init__.py', encoding='utf-8') as f:
        return re.search(r"^__version__ = '(.+)'$", f.read(), re.M).group(1)

# CHANGES.md headings are `PlotDevice <version> (<date>)` over a line of dashes (with the date optional)
CHANGELOG_HEADING = re.compile(r'^PlotDevice (\S+)(?: \(.*\))?\n-+\n', re.M)

def changelog_entry():
    """The version and notes of the topmost entry in CHANGES.md"""
    with open('CHANGES.md', encoding='utf-8') as f:
        _, version, notes, *_ = CHANGELOG_HEADING.split(f.read())
    return version, notes.strip()


## Subcommands ##

def cmd_dev(args):
    if args.frameworks:
        # build the frameworks and a venv for each
        spawn(['make', '-C', 'deps/frameworks', 'Python.framework', 'PythonT.framework'])
        spawn(['deps/frameworks/Python.framework/Versions/Current/bin/python3', '-B', 'make.py', 'dev'])
        spawn(['deps/frameworks/PythonT.framework/Versions/Current/bin/python3t', '-B', 'make.py', 'dev'])
        return

    # install pyobjc, requests, and the other pypi dependencies in a deps/local venv
    from sysconfig import get_config_var
    venv_name = get_config_var('py_version_short') + sys.abiflags
    if is_framework:
        venv_name += '-fmwk'
        os.environ['PYTHONDONTWRITEBYTECODE'] = '1' # prevent .pyc files from invalidating code-signing
    venv_dir = join('deps/local', venv_name)
    if not glob(join(venv_dir, 'lib/python3*/site-packages/plotdevice-*.dist-info')):
        # resolve symlinked interpreters (like uv/pyenv stubs)
        spawn([realpath(sys.executable), '-m', 'venv', venv_dir])
        PIP = join(venv_dir, 'bin/pip3')
        spawn([PIP, 'install', '--upgrade', 'pip', 'setuptools', 'wheel', 'py2app', 'twine'])
        spawn([PIP, 'install', '-e', ROOT])
        if is_framework:
            # add a .pth to keep bytecode in the venv
            site_packages = glob(join(venv_dir, 'lib/python3*/site-packages'))[0]
            with open(join(site_packages, '00-pycache-prefix.pth'), 'w') as f:
                f.write('import sys; sys.pycache_prefix = %r\n' % join(ROOT, venv_dir, 'pycache'))
        print("\nA local development environment has been set up in %s" % venv_dir)
    else:
        # if the venv already exists, just rebuild the extension
        spawn([join(venv_dir, 'bin/python3'), 'setup.py', 'build_ext', '--inplace'])

    shell = basename(os.environ.get('SHELL', ''))
    activate = {'fish':'activate.fish', 'csh':'activate.csh', 'tcsh':'activate.csh'}.get(shell, 'activate')
    print("Activate the venv with: \033[1msource %s\033[0m" % join(venv_dir, 'bin', activate))


def cmd_icon(args):
    _, _, ret = gosub(['xcrun', '--find', 'actool'], on_err=False)
    if ret != 0:
        print("make.py: Couldn't find `actool`. Try installing the full Xcode (not just the command line tools)")
        sys.exit(1)

    ICON_SRC = 'app/art/PlotDevice-app.icon'
    ICON_OUT = 'app/Resources/Assets.car'
    info = info_plist()

    with tempfile.TemporaryDirectory() as tmp:
        spawn(['xcrun', 'actool',
               '--output-format', 'human-readable-text', '--notices', '--warnings', '--errors',
               '--platform', 'macosx', '--minimum-deployment-target', info['LSMinimumSystemVersion'],
               '--app-icon', info['CFBundleIconName'],
               '--output-partial-info-plist', join(tmp, 'partial-info.plist'),
               '--compile', tmp,
               ICON_SRC])
        copy(join(tmp, 'Assets.car'), ICON_OUT)

    print("done building %s" % ICON_OUT)


def cmd_clean(args):
    paths = [
        'build',
        'dist',
        '*.egg',
        '*.egg-info',
        '.eggs',
        'PKG',
        'tests/_out',
        'tests/_diff',
        'details.html',
        'plotdevice/lib/_native.*.so',
        'plotdevice/rsrc',
        'MANIFEST.in',
        '**/*.pyc',
        '**/__pycache__',
        '**/.DS_Store',
    ]

    # Add framework paths if --dist flag is used
    if args.dist:
        paths.extend([
            'deps/local',
            'deps/frameworks/Python.framework',
            'deps/frameworks/PythonT.framework',
        ])

    for path_pattern in paths:
        for path in glob(path_pattern, recursive=True):
            if exists(path):
                print('removing %s' % path)
                if os.path.isdir(path):
                    rmtree(path)
                else:
                    os.unlink(path)

    # Run make clean in svg extensions dir
    if exists('deps/extensions/svg'):
        os.system('cd deps/extensions/svg && make %s' % ('distclean' if args.dist else 'clean'))


def cmd_distclean(args):
    cmd_clean(argparse.Namespace(dist=True))


def cmd_app(args):
    # clear out existing build products
    for product in ('dist/PlotDevice.app', 'dist/PlotDevice.app.dSYM'):
        if exists(product):
            rmtree(product)

    # xcode's Build Python Framework phase sets up the embedded frameworks
    env = os.environ.copy()
    if args.no_cache:
        env['PIP_NO_CACHE_DIR'] = '1'
    spawn(['xcodebuild', '-configuration', 'Release'], env=env)
    dsym = 'dist/PlotDevice.app.dSYM'
    if exists(dsym):
        rmtree(dsym)
    print("done building PlotDevice.app in ./dist")


def cmd_py2app(args):
    try:
        import py2app
    except ImportError:
        print("""make.py: py2app build failed
  Couldn't find the py2app module. To set up a virtualenv that contains all the necessary
  dependencies in the deps/local directory, call the `dev` command first:
  > python3 make.py dev
  > ./deps/local/<python-version>/bin/python3 make.py py2app""")
        sys.exit(1)

    # update the plotdevice module in the embedded frameworks
    if is_framework:
        spawn(['make', '-C', 'deps/frameworks'])

    from py2app.build_app import py2app as build_py2app

    # make sure plotdevice/lib/_native.so + plotdevice/rsrc/ are built first
    spawn([sys.executable, 'setup.py', 'build_ext', '--inplace'])

    class BuildPy2AppCommand(build_py2app):
        def finalize_options(self):
            # pyproject.toml's [project.dependencies] gets merged into
            # self.distribution.install_requires automatically since setup()
            # below runs from the same directory as pyproject.toml; py2app
            # bundles dependencies directly and rejects install_requires, so
            # clear it before py2app's own finalize_options checks for it.
            self.distribution.install_requires = None
            build_py2app.finalize_options(self)

        def run(self):
            build_py2app.run(self)
            if self.dry_run:
                return

            # undo py2app's weird treatment of the config.version value
            update_plist('dist/PlotDevice.app/Contents/Info.plist', CFBundleShortVersionString=None)

            # py2app copied the whole package, so filter out stale builds of the .so
            from sysconfig import get_config_var
            for ext in glob(join(self.resdir, 'lib/python*/plotdevice/lib/_native.*.so')):
                if not ext.endswith(get_config_var('EXT_SUFFIX')):
                    os.remove(ext)

            # place the command line tool in SharedSupport
            BIN = join(dirname(self.resdir), 'SharedSupport')
            self.mkpath(BIN)
            self.copy_file("app/plotdevice", BIN)

            print("done building PlotDevice.app in ./dist")

    from setuptools import setup
    old_argv = sys.argv
    try:
        sys.argv = ['make.py', 'py2app']
        setup(
            name='plotdevice',
            app=[{
                'script': "app/plotdevice-app.py",
                'plist': info_plist(),
            }],
            data_files=[ # type: ignore[list-item]
                "app/Resources/ui",
                "app/Resources/colors.json",
                "app/Resources/en.lproj",
                "app/Resources/PlotDevice.icns",
                "app/Resources/PlotDeviceFile.icns",
                "app/Resources/Assets.car",
                "examples",
            ],
            options={ # type: ignore[dict-item]
                "py2app": {
                    "iconfile": "app/Resources/PlotDevice.icns",
                    "semi_standalone": True,
                    "site_packages": True,
                    "strip": False,
                }
            },
            cmdclass={'py2app': BuildPy2AppCommand},
        )
    finally:
        sys.argv = old_argv

## Packaging Commands (really only useful to the maintainer) ##

def cmd_dist(args):
    VERSION = read_version()

    APP = 'dist/PlotDevice.app'
    ZIP = 'dist/PlotDevice_app-%s.zip' % VERSION

    # run the Xcode build
    cmd_app(args)

    # set the bundle version to the current commit number and prime the updater
    info_pth = 'dist/PlotDevice.app/Contents/Info.plist'
    update_plist(info_pth,
        CFBundleVersion=last_commit(),
        CFBundleShortVersionString=VERSION,
        SUFeedURL='https://plotdevice.io/app.xml',
        SUEnableSystemProfiling='YES',
        SUPublicEDKey=SPARKLE_PUBLIC_KEY
    )

    # download Sparkle (if necessary) and copy it into the bundle
    ORIG = 'deps/frameworks/Sparkle.framework'
    SPARKLE = join(APP, 'Contents/Frameworks/Sparkle.framework')
    if not exists(ORIG):
        print("Downloading Sparkle.framework")
        with tempfile.TemporaryDirectory() as tmp:
            tarball = join(tmp, basename(SPARKLE_URL))
            spawn(['curl', '-L', '-#', '--fail', '-o', tarball, SPARKLE_URL])
            # keep sparkle's command line tools in deps/frameworks/sparkle-bin
            spawn(['tar', 'xf', tarball, '-C', dirname(ORIG), '-s', r',^\./bin,./sparkle-bin,', './' + basename(ORIG), './bin'])
    os.makedirs(dirname(SPARKLE), exist_ok=True)
    spawn(['ditto', ORIG, SPARKLE])

    # drop the sandbox-only xpc services
    rmtree(join(SPARKLE, 'Versions/B/XPCServices'))
    os.unlink(join(SPARKLE, 'XPCServices'))

    def codesign(*paths, entitlements=False):
        cmd = ['codesign', '--strict', '--timestamp', '-o', 'runtime', '-f', '-v', '-s', 'Developer ID Application']
        if entitlements:
            cmd += ['--entitlements', 'app/PlotDevice.entitlements']
        spawn([*cmd, *paths])

    MACH_O = {b'\xca\xfe\xba\xbe', b'\xcf\xfa\xed\xfe', b'\xce\xfa\xed\xfe'} # universal, 64-bit & 32-bit headers
    for framework in ('Python', 'PythonT'):
        PYTHON = join(APP, 'Contents/Frameworks/%s.framework' % framework)
        CURRENT = join(PYTHON, 'Versions/Current')

        # drop the un-signable static library & object file meant for embedding python
        for static in glob(join(CURRENT, 'lib/python3.*/config-*/*.[ao]')):
            os.remove(static)

        # sign binaries in lib & bin, but only give entitlements to the interpreters
        libraries, interpreters = [], []
        for subdir in ('lib', 'bin'):
            for dirpath, _, filenames in os.walk(join(CURRENT, subdir)):
                for fn in filenames:
                    pth = join(dirpath, fn)
                    if os.path.islink(pth):
                        continue
                    with open(pth, 'rb') as f:
                        if f.read(4) not in MACH_O:
                            continue
                    (interpreters if subdir == 'bin' else libraries).append(pth)
        codesign(*libraries)
        codesign(*interpreters, entitlements=True)
        codesign(join(CURRENT, 'Resources/Python.app'), entitlements=True)
        codesign(PYTHON)

    codesign(join(SPARKLE, 'Versions/B/Autoupdate'), join(SPARKLE, 'Versions/B/Updater.app'))
    codesign(SPARKLE)

    codesign(APP, entitlements=True)
    spawn(['codesign', '--verify', '--deep', '--strict', '-vv', APP])

    # create versioned zipfile of the app & notarize it
    spawn(['ditto', '-ck', '--keepParent', APP, ZIP])
    spawn(['xcrun', 'notarytool', 'submit', ZIP, '--keychain-profile', 'AC_NOTARY', '--wait'])

    # check the submit result and display any errors
    history = run(['xcrun', 'notarytool', 'history', '--keychain-profile', 'AC_NOTARY', '--output-format', 'json'], check=True, capture_output=True, text=True)
    latest = json.loads(history.stdout)['history'][0]
    if latest['status'] != 'Accepted':
        spawn(['xcrun', 'notarytool', 'log', latest['id'], '--keychain-profile', 'AC_NOTARY'])
        rejected = "Notarization of %s was %s" % (latest['name'], latest['status'].lower())
        sys.exit(rejected)

    # staple notarization ticket and regenerate zip
    spawn(['xcrun', 'stapler', 'staple', APP])
    spawn(['ditto', '-ck', '--keepParent', APP, ZIP])

    # sign the final zip so sparkle will accept it as an update (in CI, with the key from SPARKLE_ED_KEY)
    sign_update = ['deps/frameworks/sparkle-bin/sign_update', '-p', ZIP]
    ed_key = os.environ.get('SPARKLE_ED_KEY')
    if ed_key:
        sign_update += ['--ed-key-file', '-']
    signed = run(sign_update, input=ed_key, check=True, capture_output=True, text=True)

    # write out the release metadata for plotdevice-site to consume/merge
    with open('dist/release.json', 'w') as f:
        release = dict(zipfile=basename(ZIP), bytes=getsize(ZIP),
                        version=VERSION, revision=last_commit(),
                        timestamp=timestamp(), edSignature=signed.stdout.strip())
        json.dump(release, f)

    print("\nBuilt PlotDevice.app, %s, and release.json in ./dist" % basename(ZIP))


def cmd_bump(args):
    from datetime import datetime
    current, version = read_version(), args.version
    if not VERSION_FORMAT.match(version):
        invalid = "Not a release version: %r (use X.Y.Z or X.Y.ZrcN)" % version
        sys.exit(invalid)
    if version_key(version) <= version_key(current):
        stale = "%s isn't newer than the current version (%s)" % (version, current)
        sys.exit(stale)
    if input("Update %s -> %s? [y/N] " % (current, version)).lower() != 'y':
        sys.exit(1)

    # make the bump in a fresh change
    fresh = run(['jj', 'log', '--no-graph', '-r', '@', '-T', 'if(empty && description == "", "fresh")'], check=True, capture_output=True, text=True)
    if fresh.stdout != 'fresh':
        spawn(['jj', 'new', '--quiet'])

    with open('plotdevice/__init__.py', encoding='utf-8') as f:
        source = f.read()
    with open('plotdevice/__init__.py', 'w', encoding='utf-8') as f:
        f.write(re.sub(r"^__version__ = '.+'$", "__version__ = '%s'" % version, source, count=1, flags=re.M))

    # rcs and their final share a CHANGES.md entry, so retitle it or start a new one
    heading = 'PlotDevice %s (%s)' % (version, datetime.now().strftime('%-d %b %Y'))
    heading += '\n' + '-' * len(heading) + '\n'
    with open('CHANGES.md', encoding='utf-8') as f:
        changes = f.read()
    top_version, _ = changelog_entry()
    same_release = VERSION_FORMAT.match(top_version) and version_key(top_version)[:3] == version_key(version)[:3]
    if same_release:
        changes = CHANGELOG_HEADING.sub(heading, changes, count=1)
    else:
        changes = heading + '\n\n\n' + changes
    with open('CHANGES.md', 'w', encoding='utf-8') as f:
        f.write(changes)

    spawn(['jj', 'describe', '--quiet', '-m', 'version %s' % version])
    if not same_release:
        print("The %s entry in CHANGES.md is empty" % version)


def cmd_release(args):
    if run(['gh', 'auth', 'status'], capture_output=True).returncode:
        logged_out = "The gh command isn't logged in to GitHub (run `gh auth login` first)"
        sys.exit(logged_out)

    version = read_version()
    tag = 'v' + version
    if not VERSION_FORMAT.match(version):
        invalid = "Not a release version: %r (use X.Y.Z or X.Y.ZrcN)" % version
        sys.exit(invalid)

    # the bump has to be on main, and main has to be pushed
    unmerged = run(['jj', 'diff', '--from', 'main', '--to', '@', 'plotdevice/__init__.py'], check=True, capture_output=True, text=True)
    if unmerged.stdout:
        print("Commit the version change onto main first:\n")
        sys.exit(unmerged.stdout)
    unpushed = run(['jj', 'log', '--ignore-working-copy', '--no-graph', '-r', 'main@origin..main', '-T', 'commit_id.shortest(9) ++ " " ++ description.first_line() ++ "\n"'], check=True, capture_output=True, text=True)
    if unpushed.stdout:
        print("Unpushed commits on main:")
        sys.exit(unpushed.stdout)

    # the changelog's top entry becomes the release notes
    top_version, notes = changelog_entry()
    if top_version != version:
        mismatched = "CHANGES.md's top entry is for %s, not %s" % (top_version, version)
        sys.exit(mismatched)
    if not notes:
        empty = "The %s entry in CHANGES.md is empty" % version
        sys.exit(empty)

    view = run(['gh', 'release', 'view', tag, '--json', 'isDraft,targetCommitish,assets'], capture_output=True, text=True)
    draft = json.loads(view.stdout) if view.returncode == 0 else None
    if draft and not draft['isDraft']:
        published = "%s has already been published" % tag
        sys.exit(published)

    # a draft for an older commit gets replaced, so its assets all come from main's current commit
    target = run(['jj', 'log', '--ignore-working-copy', '--no-graph', '-r', 'main', '-T', 'commit_id'], check=True, capture_output=True, text=True).stdout.strip()
    outdated = draft and draft['targetCommitish'] != target

    latest = run(['gh', 'release', 'list', '--limit', '1', '--json', 'tagName,isDraft', '--jq', '.[0] | .tagName + (if .isDraft then " (draft)" else "" end)'], capture_output=True, text=True)
    from urllib.request import urlopen
    on_pypi = json.load(urlopen('https://pypi.org/pypi/plotdevice/json'))['info']['version']
    print("\nCurrently on PyPI:   %s" % on_pypi)
    print("Latest release:     %s" % latest.stdout.strip())
    print("Package version:    %s" % tag)
    if outdated:
        print("\nAn existing draft release exists, but main is now at %s. The stale draft will be discarded and a new one created." % (tag, draft['targetCommitish'][:9], target[:9]))
        assets = len(draft['assets'])
        if assets:
            print("The %d asset%s from the earlier build will also be discarded." % (assets, '' if assets == 1 else 's'))
    prerelease = VERSION_FORMAT.match(version).group(4) is not None
    if input("\nRelease \033[1m%s\033[0m%s? [y/N] " % (tag, ' as a prerelease' if prerelease else '')).lower() != 'y':
        sys.exit(1)

    # draft the release at main's current commit (github adds the tag once it's published)
    if outdated:
        spawn(['gh', 'release', 'delete', tag, '--yes'])
    if outdated or not draft:
        with tempfile.NamedTemporaryFile('w', suffix='.md', encoding='utf-8') as f:
            f.write(notes + '\n')
            f.flush()
            spawn(['gh', 'release', 'create', tag, '--draft', *(['--prerelease'] if prerelease else []),
                   '--title', 'PlotDevice %s' % tag, '--notes-file', f.name, '--target', target, '--fail-on-no-commits'])

    print("\nBuilding the app and packages for %s" % tag)
    spawn(['gh', 'workflow', 'run', 'build.yml', '--ref', 'main'])
    print("\nNext: wait for the build, then publish the release on GitHub to submit it to PyPI")


def main():
    # make sure we're at the project root regardless of the cwd
    # (this means the various commands don't have to play path games)
    os.chdir(ROOT)

    # clear away any finder droppings that may have accumulated
    call(['find', '.', '-name', '.DS_Store', '-delete'])

    parser = argparse.ArgumentParser(prog='make.py')
    sub = parser.add_subparsers(dest='command', required=True)

    p_dev = sub.add_parser('dev', help='set up virtualenv in deps/local with required dependencies')
    p_dev.add_argument('--frameworks', action='store_true', help='set up venvs over the Python frameworks in deps/frameworks (building them if needed) rather than the interpreter running make.py')
    p_dev.set_defaults(func=cmd_dev)

    p_icon = sub.add_parser('icon', help='regenerate app/Resources/Assets.car from app/art/PlotDevice-app.icon')
    p_icon.set_defaults(func=cmd_icon)

    p_clean = sub.add_parser('clean', help='remove build artifacts')
    p_clean.add_argument('--dist', action='store_true', help='also remove the Python frameworks and deps/local')
    p_clean.set_defaults(func=cmd_clean)

    p_distclean = sub.add_parser('distclean', help='also remove the embedded Python frameworks and deps/local')
    p_distclean.set_defaults(func=cmd_distclean)

    p_app = sub.add_parser('app', help='build PlotDevice.app (requires full Xcode install')
    p_app.add_argument('--no-cache', action='store_true', help='do not use pip cache when installing dependencies')
    p_app.set_defaults(func=cmd_app)

    p_py2app = sub.add_parser('py2app', help='build PlotDevice.app via py2app (requires Xcode command line tools)')
    p_py2app.set_defaults(func=cmd_py2app)

    p_dist = sub.add_parser('dist', help='build, code-sign, notarize, and zip the app for release')
    p_dist.add_argument('--no-cache', action='store_true', help='do not use pip cache when installing dependencies')
    p_dist.set_defaults(func=cmd_dist)

    p_bump = sub.add_parser('bump', help='set a new version number in plotdevice/__init__.py and CHANGES.md')
    p_bump.add_argument('version', help='the new version (X.Y.Z or X.Y.ZrcN)')
    p_bump.set_defaults(func=cmd_bump)

    p_release = sub.add_parser('release', help='draft a GitHub release for the current version and start its CI build')
    p_release.set_defaults(func=cmd_release)

    args = parser.parse_args()
    args.func(args)

if __name__ == '__main__':
    main()
