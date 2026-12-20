"""Download the exact editions on demand. Never overwrite a mismatched local file."""
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
import subprocess
from ingest import RAW

SOURCES = {
    'Sahih-al-Bukhari-English.pdf': (
        'https://d1.islamhouse.com/data/en/ih_books/single/en_Sahih_Al-Bukhari.pdf',
        'a2510ed4904780ebfcd46e038740bd6b7e37dfb9b227893c6048a3b936db8bc3'),
    'Sahih-Muslim-English.pdf': (
        'https://d2.islamhouse.com/data/en/ih_books/single/en_Sahih_Muslim.pdf',
        '2433810989784452b0cfd446f702759f6dd63b090c9319e532c62c81f2e8949a'),
}


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f'Unexpected PDF edition at {path}. Verify the source before proceeding.')


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in SOURCES.items():
        path = RAW / name
        if not path.exists():
            with NamedTemporaryFile(dir=RAW, delete=False) as f:
                tmp = Path(f.name)
            try:
                subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location',
                                '--proto', '=https', '--max-time', '90', '--retry', '2',
                                '--max-filesize', '15000000', '--output', str(tmp), url], check=True)
                verify(tmp, digest)
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
        verify(path, digest)
        print('Verified', name)


if __name__ == '__main__':
    fetch()
