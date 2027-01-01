"""Build from the source tree in a clean checkout. Use Python 3.12 and the CI tool versions."""
from pathlib import Path
import gzip
import os
import subprocess
import sys
import tarfile
import tempfile

epoch = 1798761600
root = Path(__file__).resolve().parents[1]
out = root / 'dist'
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, '-m', 'build', '--no-isolation', '--outdir', tmp],
                   cwd=root, check=True, env=dict(os.environ, SOURCE_DATE_EPOCH=str(epoch), TZ='UTC'))
    sdist, = Path(tmp).glob('*.tar.gz')
    wheel, = Path(tmp).glob('*.whl')
    # Setuptools uses SOURCE_DATE_EPOCH for the wheel. Also fix tar and gzip metadata.
    with tarfile.open(sdist) as src, (out / sdist.name).open('wb') as target:
        with gzip.GzipFile(filename='', mode='wb', fileobj=target, mtime=epoch) as gz:
            with tarfile.open(fileobj=gz, mode='w', format=tarfile.USTAR_FORMAT) as dest:
                for item in sorted(src, key=lambda i: i.name):
                    if not item.isfile() and not item.isdir():
                        raise ValueError('Unexpected archive member')
                    item.mtime = epoch
                    item.uid = item.gid = 0
                    item.uname = item.gname = ''
                    item.mode = 0o755 if item.isdir() else 0o644
                    dest.addfile(item, src.extractfile(item) if item.isfile() else None)
    (out / wheel.name).write_bytes(wheel.read_bytes())
