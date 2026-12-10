#!/usr/bin/env python3
"""Install the GNU `[` executable alongside the built bracket target."""
from pathlib import Path
import os
import shutil
import sys
import tempfile

source = Path(sys.argv[1])
suffix = '.exe' if source.suffix.lower() == '.exe' else ''
destination = source.with_name('[' + suffix)
fd, temporary = tempfile.mkstemp(prefix='.bracket-alias-', dir=source.parent)
os.close(fd)
try:
    shutil.copy2(source, temporary)
    os.replace(temporary, destination)
finally:
    if os.path.exists(temporary):
        os.unlink(temporary)
