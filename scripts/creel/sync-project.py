#!/usr/bin/env python3
"""Derive a Creel project file from the matching project in the Files submodule.

Creel owns the desktop (Linux/macOS) project files but shares source files with the
Files fork mounted at external/Files. The generated project keeps the fork project's
settings and adds the fork's sources, XAML pages, string resources and assets as
linked items next to Creel's own files:

- every relative `Remove` pattern also applies to the linked sources;
- relative `Include`/`Update` paths that only exist in the fork are redirected there;
- `DefaultItemExcludes` (how the project hides XAML pages and assets from the SDK's
  late default globs) is mirrored onto the linked pages and assets.

Usage: sync-project.py <ProjectName>...   (run from anywhere inside the Creel repository)
"""
import glob
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / 'external' / 'Files' / 'src'

HEAD_ITEMS = r'''
    <!--  Sources shared with the Files fork (external/Files); Creel's own files sit beside this project  -->
    <PropertyGroup>
        <FilesSharedDir>$([MSBuild]::NormalizeDirectory('$(MSBuildThisFileDirectory)', '..', '..', 'external', 'Files', 'src', '$(MSBuildProjectName)'))</FilesSharedDir>
    </PropertyGroup>
    <ItemGroup>
        <Compile Include="$(FilesSharedDir)**\*.cs" Exclude="$(FilesSharedDir)bin\**;$(FilesSharedDir)obj\**" Link="%(RecursiveDir)%(Filename)%(Extension)" />
    </ItemGroup>
'''

TAIL_ITEMS = r'''
    <!--  Shared XAML pages, string resources and assets. DefaultItemExcludes is final here, so mirror it onto the fork's folder
          (property functions escape semicolons, hence Unescape).  -->
    <PropertyGroup>
        <_FilesSharedExcludes>$(FilesSharedDir)bin\**;$(FilesSharedDir)obj\**;$([MSBuild]::Unescape('$(FilesSharedDir)$(DefaultItemExcludes.Trim(`;`).Replace(`;`, `;$(FilesSharedDir)`))'))</_FilesSharedExcludes>
    </PropertyGroup>
    <ItemGroup>
        <Page Include="$(FilesSharedDir)**\*.xaml" Exclude="$(FilesSharedDir)App.xaml;$(_FilesSharedExcludes)" Link="%(RecursiveDir)%(Filename)%(Extension)" />
        <PRIResource Include="$(FilesSharedDir)**\*.resw" Exclude="$(_FilesSharedExcludes)" Link="%(RecursiveDir)%(Filename)%(Extension)" />
        <Content Include="$(FilesSharedDir)Assets\**" Exclude="$(FilesSharedDir)**\*.svg;$(FilesSharedDir)**\*.cs;@(Content);$(_FilesSharedExcludes)" Link="Assets\%(RecursiveDir)%(Filename)%(Extension)" />
    </ItemGroup>
'''

REMOVE = re.compile(r'(<(?:Compile|Page|Content|None|PRIResource|EmbeddedResource)\s+Remove=")([^"$][^"]*)(")')
INCLUDE = re.compile(r'(<(Compile|Page|Content|None|PRIResource|AdditionalFiles|ApplicationDefinition|Manifest)\s+(Include|Update)=")([^"$.][^"]*)("\s*)([^>]*>)')


def exists(base: Path, rel: str) -> bool:
    return bool(glob.glob(str(base / rel.replace('\\', '/')), recursive=True))


def sync(name: str) -> None:
    local = ROOT / 'src' / name
    shared = SHARED / name
    text = (shared / f'{name}.csproj').read_text(encoding='utf-8-sig')
    text = REMOVE.sub(lambda m: f'{m.group(1)}{m.group(2)};$(FilesSharedDir){m.group(2)}{m.group(3)}', text)

    def redirect(m: re.Match) -> str:
        rel = m.group(4)
        if ';' in rel or exists(local, rel) or not exists(shared, rel):
            return m.group(0)
        link = ''
        if m.group(3) == 'Include' and '*' not in rel:
            link = f' Link="{rel}"'
        elif m.group(3) == 'Include':
            # keep the folder a wildcard include sits in, or the file lands in the output root
            head = re.split(r'[\\/][^\\/]*\*', rel, maxsplit=1)[0]
            folder = head.replace('/', '\\') + '\\' if head != rel else ''
            link = f' Link="{folder}%(RecursiveDir)%(Filename)%(Extension)"'
        return f'{m.group(1)}$(FilesSharedDir){rel}"{link}{m.group(5)[1:]}{m.group(6)}'

    text = INCLUDE.sub(redirect, text)

    def icon(m: re.Match) -> str:
        rel = m.group(2)
        return m.group(0) if exists(local, rel) or not exists(shared, rel) else f'{m.group(1)}$(FilesSharedDir){rel}{m.group(3)}'

    text = re.sub(r'(<ApplicationIcon>)([^<$]+)(</ApplicationIcon>)', icon, text)
    start = text.index('<PropertyGroup')
    text = text[:start].rstrip(' ') + HEAD_ITEMS.strip('\n') + '\n\n    ' + text[start:]
    close = text.rindex('</Project>')
    text = text[:close].rstrip('\n') + '\n' + TAIL_ITEMS + '\n' + text[close:]
    out = local / f'{name}.csproj'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding='utf-8')
    print(f'wrote {out.relative_to(ROOT)}')


for project in sys.argv[1:]:
    sync(project)
