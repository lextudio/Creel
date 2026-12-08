#!/usr/bin/env python3
"""Point the platform tests at shared sources that live in the Files submodule.

tests/Files.Platform.Tests compiles a handful of app source files directly. Files that
Creel owns stay as they are; files that only exist in external/Files are redirected
there, and wildcard includes are widened to cover both locations. Safe to run again.

Usage: link-test-sources.py   (run from anywhere inside the Creel repository)
"""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / 'tests' / 'Files.Platform.Tests' / 'Files.Platform.Tests.csproj'
LOCAL = re.compile(r'^\.\.[/\\]\.\.[/\\]src[/\\]')
SHARED_PREFIX = '../../external/Files/src/'


def redirect(spec: str) -> list[str]:
    if not LOCAL.match(spec):
        return [spec]
    rel = LOCAL.sub('', spec).replace('\\', '/')
    shared = SHARED_PREFIX + rel
    if '*' in spec:
        return [spec, shared]
    if (ROOT / 'src' / rel).exists() or not (ROOT / 'external' / 'Files' / 'src' / rel).exists():
        return [spec]
    return [shared]


def rewrite(match: re.Match) -> str:
    specs: list[str] = []
    for spec in match.group(2).split(';'):
        for item in redirect(spec):
            if item not in specs:
                specs.append(item)
    return match.group(1) + ';'.join(specs) + match.group(3)


text = PROJECT.read_text(encoding='utf-8')
updated = re.sub(r'(<Compile Include=")([^"]+)(")', rewrite, text)
PROJECT.write_text(updated, encoding='utf-8')
print(f'{os.path.relpath(PROJECT, ROOT)}: {"updated" if updated != text else "unchanged"}')
