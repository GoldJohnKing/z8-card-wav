# SPDX-License-Identifier: GPL-3.0-only
"""Standalone source build: official Z8 C3.11 -> card WAV only."""
import argparse
import binascii
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import tempfile

from . import builder
from .envelope import Package, require, require_official_input
from .stack import pack, unpack

VERSION_AT = 0x14EAA90
CODE_VERSION_AT = 0xEB29FC
TOOL_VERSION = '0.1.0'
TOOLS = ('clang', 'ld.lld', 'llvm-nm', 'llvm-objcopy', 'llvm-objdump')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(version, tag):
    require(re.fullmatch(r'[0-9]{2}\.[0-9]{2}', version), 'Version must be NN.NN')
    require(tuple(map(int, version.split('.'))) >= (4, 23), 'Use version 04.23 or later for staged import')
    require(re.fullmatch(r'[a-z][0-9]', tag), 'Tag must be a lowercase letter and digit')
    return f'{version}.{tag}'.encode('ascii')


def public_words(version):
    raw = version.encode('ascii')
    return struct.pack('<3I', 0x52800008 | (int.from_bytes(raw[:2], 'little') << 5),
                       0x72A00008 | (int.from_bytes(raw[2:4], 'little') << 5),
                       0x52800009 | (raw[4] << 5))


def version_base(stock, version, tag):
    ident = identity(version, tag)
    require(stock[VERSION_AT:VERSION_AT + 8] == b'03.11.b0', 'Unexpected stock identity')
    require(stock[-15:-2] == b'Ver.03.11.b0\0', 'Unexpected stock trailer')
    require(stock[CODE_VERSION_AT:CODE_VERSION_AT + 12] == public_words('03.11'), 'Unexpected public version')
    out = bytearray(stock)
    out[CODE_VERSION_AT:CODE_VERSION_AT + 12] = public_words(version)
    out[VERSION_AT:VERSION_AT + 8] = ident
    out[-11:-3] = ident
    out[-2:] = binascii.crc_hqx(out[:-2], 0).to_bytes(2, 'big')
    return bytes(out)


def llvm_folder(value=None):
    folder = value or os.environ.get('Z8_LLVM_BIN')
    if not folder:
        clang = shutil.which('clang')
        require(clang is not None, 'Set --llvm-bin or Z8_LLVM_BIN to the LLVM bin directory')
        folder = str(Path(clang).parent)
    folder = Path(folder).resolve()
    for name in TOOLS:
        require((folder / name).is_file() or (folder / (name + '.exe')).is_file(), 'Missing LLVM tool: ' + name)
    return str(folder)


def load_stock(filename):
    raw = Path(filename).read_bytes()
    require_official_input(raw)
    return raw, Package(raw)


def audit_eg(stock, eg, report, version, tag):
    """Read back every declared window and compare all other original bytes."""
    ident = identity(version, tag)
    require(binascii.crc_hqx(eg, 0) == 0, 'Output EG CRC mismatch')
    require(eg[VERSION_AT:VERSION_AT + 8] == ident, 'Runtime identity mismatch')
    require(eg[CODE_VERSION_AT:CODE_VERSION_AT + 12] == public_words(version), 'Public identity mismatch')
    require(eg[-15:-2] == b'Ver.' + ident + b'\0', 'Trailer identity mismatch')
    require(digest(eg) == report['module_sha256'], 'Output module hash mismatch')
    windows = [(CODE_VERSION_AT, 12), (VERSION_AT, 8), (len(stock) - 11, 8)]
    for entry in report['patches']:
        offset, size = int(entry['offset'], 16), entry['bytes']
        require(digest(stock[offset:offset + size]) == entry['original_SHA256'], 'Original patch-window mismatch')
        require(digest(eg[offset:offset + size]) == entry['replacement_SHA256'], 'Replacement patch-window mismatch')
        windows.append((offset, size))
    end = 0
    for offset, size in sorted(windows):
        require(end <= offset and offset + size <= len(stock) - 2, 'Overlapping or out-of-range patch')
        require(eg[end:offset] == stock[end:offset], 'Unlisted original-byte change')
        end = offset + size
    require(eg[end:len(stock) - 2] == stock[end:-2], 'Unlisted original-tail change')
    require(all(report[key] for key in ('confirmed_import', 'confirmation_retry', 'staged_confirmation')), 'Staged import disabled')


def reconstruct(package, native_dir, llvm, version, tag):
    base = version_base(package.eg, version, tag)
    with tempfile.TemporaryDirectory(prefix='z8-card-wav-input-') as tmp:
        tmp = Path(tmp)
        (tmp / 'stock.eg').write_bytes(package.eg)
        (tmp / 'base.eg').write_bytes(base)
        report = builder.build(tmp / 'stock.eg', native_dir, tmp / 'base.eg', llvm,
                               tail=b'Ver.' + identity(version, tag) + b'\0')
    eg = (native_dir / 'patched-eg.bi').read_bytes()
    audit_eg(package.eg, eg, report, version, tag)
    name = 'eg2070_' + version.replace('.', '') + tag + '.bi'
    packet = pack(package, eg, name)
    require(unpack(package, packet, name) == eg, 'Package readback differs')
    return packet, report


def build(stock, output, llvm=None, version='04.23', tag='w0'):
    require(__debug__, 'Do not use Python -O; the native builder requires assertions')
    identity(version, tag)
    llvm = llvm_folder(llvm)
    raw, package = load_stock(stock)
    output = Path(output)
    require(not output.is_symlink() and not output.exists(), 'Output directory must be new')
    output = output.resolve()
    require(not output.is_relative_to(Path(__file__).resolve().parent), 'Keep outputs outside z8cardwav/')
    output.mkdir(parents=True)
    packet, report = reconstruct(package, output / 'native', llvm, version, tag)
    name = 'Z_8_' + version.replace('.', '') + '.bin'
    (output / name).write_bytes(packet)
    manifest = dict(tool='z8-card-wav', tool_version=TOOL_VERSION, features=['card-wav'],
                    firmware_version=version, tag=tag, input_sha256=digest(raw),
                    output=name, output_sha256=digest(packet), output_bytes=len(packet),
                    module_sha256=report['module_sha256'], native=report,
                    checks=['official input SHA256', 'all original bytes outside declared windows',
                            'module CRC', 'package SHA1/CRC and readback', 'four unselected modules unchanged'],
                    hardware_tested=False, full_qemu_tested=False)
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (output / 'SHA256SUMS.txt').write_text(digest(packet) + '  ' + name + '\n', encoding='ascii')
    return manifest


def verify(stock, candidate, llvm=None, version='04.23', tag='w0'):
    require(__debug__, 'Do not use Python -O')
    identity(version, tag)
    llvm = llvm_folder(llvm)
    _, package = load_stock(stock)
    candidate = Path(candidate).read_bytes()
    name = 'eg2070_' + version.replace('.', '') + tag + '.bi'
    unpack(package, candidate, name)
    with tempfile.TemporaryDirectory(prefix='z8-card-wav-verify-') as tmp:
        expected, _ = reconstruct(package, Path(tmp) / 'native', llvm, version, tag)
    require(candidate == expected, 'Candidate differs from independent source reconstruction')
    return dict(status='PASS', features=['card-wav'], output_sha256=digest(candidate),
                source_reconstruction=True, hardware_tested=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('check', help='Read-only official input validation; no compiler required')
    check.add_argument('stock')
    for command in ('build', 'verify'):
        p = sub.add_parser(command)
        p.add_argument('stock')
        p.add_argument('output' if command == 'build' else 'candidate')
        p.add_argument('--version', default='04.23')
        p.add_argument('--tag', default='w0')
        p.add_argument('--llvm-bin', help='Directory containing clang, ld.lld and LLVM tools')
    args = parser.parse_args()
    try:
        if args.command == 'check':
            raw, package = load_stock(args.stock)
            result = dict(status='PASS', input_sha256=digest(raw), module_sha256=digest(package.eg))
        elif args.command == 'build':
            result = build(args.stock, args.output, args.llvm_bin, args.version, args.tag)
        else:
            result = verify(args.stock, args.candidate, args.llvm_bin, args.version, args.tag)
    except (ValueError, OSError, AssertionError) as exc:
        parser.exit(1, f'error: {exc}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
