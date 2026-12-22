"""Where GNU coreutils is, for the tests that compare against it.

`COREUTILS_GNUBIN` names a directory of unprefixed GNU tools. Without it: Homebrew's
on macOS; on a Linux that keeps GNU under `gnu*` names (Ubuntu, whose own tools are
uutils), a directory of links made for the run; otherwise /usr/bin. `g<name>` also
resolves on PATH, which is how Homebrew spells them.
"""
import atexit
import os
from pathlib import Path
import shutil
import tempfile

HOMEBREW = '/opt/homebrew/opt/coreutils/libexec/gnubin'


def _linked(tools):
    directory = tempfile.mkdtemp(prefix='coreutils-gnu-')
    atexit.register(shutil.rmtree, directory, ignore_errors=True)
    for name, path in tools.items():
        for spelling in (name, 'g' + name):
            os.symlink(path, os.path.join(directory, spelling))
    os.environ['PATH'] = os.environ.get('PATH', '') + os.pathsep + directory
    return directory


def _find():
    named = os.environ.get('COREUTILS_GNUBIN')
    if named:
        return _linked({p.name: str(p) for p in Path(named).iterdir()})
    if os.path.isdir(HOMEBREW):
        return HOMEBREW
    prefixed = {p.name[3:]: str(p)
                for d in ('/usr/bin', '/usr/sbin') for p in Path(d).glob('gnu*')}
    if 'ls' in prefixed:
        return _linked(prefixed)
    names = ('cat', 'echo', 'pwd', 'wc', 'yes', 'true', 'false', 'ls', 'sort')
    _linked({name: f'/usr/bin/{name}' for name in names if os.path.exists(f'/usr/bin/{name}')})
    return '/usr/bin'


GNU_BIN = _find()
