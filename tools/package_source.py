# SPDX-License-Identifier: GPL-3.0-only
"""Package only hash-listed text source; never include local build artifacts."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'source-manifest.json'
ALLOWED_SUFFIXES = {'.py', '.c', '.h', '.md', '.txt', '.json', '.yml'}
SPECIAL = {'LICENSE', 'NOTICE', '.gitignore', '.gitattributes'}
PRIVATE_PARTS = {'build', 'local_data', '.venv', 'venv', '__pycache__', '.git'}


def validate(root=ROOT):
    root = Path(root).resolve()
    manifest = json.loads((root / MANIFEST).read_text(encoding='utf-8'))
    files = manifest['files']
    if not files:
        raise ValueError('Empty source manifest')
    result = []
    for name, expected in sorted(files.items()):
        rel = PurePosixPath(name)
        if (rel.is_absolute() or '\\' in name or ':' in name or '..' in rel.parts
                or not rel.parts or any(part in PRIVATE_PARTS for part in rel.parts)
                or rel.as_posix() != name or name == MANIFEST):
            raise ValueError('Unsafe source path: ' + name)
        if rel.name not in SPECIAL and rel.suffix not in ALLOWED_SUFFIXES:
            raise ValueError('Non-source file in release: ' + name)
        p = root.joinpath(*rel.parts)
        if not p.resolve().is_relative_to(root) or p.is_symlink() or not p.is_file():
            raise ValueError('Missing or linked source: ' + name)
        data = p.read_bytes()
        if len(data) > 512 * 1024 or b'\0' in data:
            raise ValueError('Binary or oversized file: ' + name)
        data.decode('utf-8')
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError('Source SHA256 mismatch: ' + name)
        result.append((name, data))
    return result


def package(output, root=ROOT):
    files = validate(root)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, data in files + [(MANIFEST, (Path(root) / MANIFEST).read_bytes())]:
            entry = zipfile.ZipInfo('z8-card-wav/' + name, date_time=(2026, 11, 5, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return len(files) + 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true')
    group.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.check:
        print(f'PASS: {len(validate())} hash-listed text source files')
    else:
        print(f'PACKAGED: {package(args.output)} files -> {args.output}')


if __name__ == '__main__':
    main()
