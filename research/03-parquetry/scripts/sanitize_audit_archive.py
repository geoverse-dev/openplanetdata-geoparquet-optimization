#!/usr/bin/env python3
"""Create a text-only, sanitized historical audit ZIP; never execute its contents."""

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


def sanitize(text, identities):
    text = re.sub(r"/(?:home|Users)/[^/\s<>\"']+", "<USER_HOME>", text)
    text = re.sub(r"/root(?=/|\s|[\"'<]|$)", "<USER_HOME>", text)
    text = re.sub(r"/tmp/parquetry-[^/\s<>\"']+", "<AUDIT_WORKDIR>", text)
    for identity in identities:
        text = re.sub(re.escape(identity), "<USER>", text, flags=re.I)
    # User locale and machine identity are not benchmark result data.
    text = re.sub(
        r'(<property\s+name="user\.(?:name|home|dir|timezone|language|country)"\s+value=")[^"]*("\s*/>)',
        r'\1&lt;REDACTED&gt;\2', text)
    # Home-path replacements in XML attributes must remain valid XML.
    text = re.sub(r'(value=")([^"]*)(")',
                  lambda m: m[1] + m[2].replace('<', '&lt;').replace('>', '&gt;') + m[3], text)
    text = re.sub(r'(?i)(authorization:\s*)(?:Bearer|Basic)\s+[^\s<]+',
                  r'\1<REDACTED>', text)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--identity', action='append', default=[])
    args = parser.parse_args()
    if args.destination.exists():
        raise SystemExit('Destination already exists; choose a new publication copy')
    files = {}
    secret = re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|'
                        r'gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}')
    with ZipFile(args.source) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue
            path = PurePosixPath(member.filename)
            if path.is_absolute() or '..' in path.parts:
                raise SystemExit('Unsafe archive member path')
            if path.name == 'SHA256SUMS':
                continue
            name = sanitize(member.filename, args.identity)
            text = sanitize(archive.read(member).decode('utf-8'), args.identity)
            if secret.search(text) or re.search(r'/(?:home|Users)/', text):
                raise SystemExit(f'Remaining sensitive material in {name}')
            if name in files:
                raise SystemExit('Duplicate sanitized member name')
            files[name] = text.encode('utf-8')
    files['SHA256SUMS'] = ''.join(
        f'{hashlib.sha256(data).hexdigest()}  ./{name}\n'
        for name, data in sorted(files.items())).encode()
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.destination, 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    with ZipFile(args.destination) as archive:
        assert archive.testzip() is None
        for line in archive.read('SHA256SUMS').decode().splitlines():
            digest, name = line.split('  ', 1)
            assert hashlib.sha256(archive.read(name.removeprefix('./'))).hexdigest() == digest
    print(f'Sanitized {len(files)} files; ZIP integrity and internal checksums verified')


if __name__ == '__main__':
    main()
