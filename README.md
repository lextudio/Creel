# Creel

Creel is an **experiment** in repository layout for a cross-platform file manager built on
[Files](https://github.com/files-community/Files). It is not a released product.

The idea is to keep three platforms on one set of sources without asking the Files project to
carry Linux or macOS code:

- [`lextudio/Files`](https://github.com/lextudio/Files) is a fork of Files that holds the shared
  sources and the Windows code. It is mounted here as the submodule `external/Files`
  (branch `creel/shared`).
- This repository holds everything that exists only for Linux and macOS, with its history taken
  from [LinuxFiles](https://github.com/MemerGamer/LinuxFiles): the platform projects, the
  desktop-only partial files, the Uno Platform (Skia desktop) project files, tests, docs,
  packaging and scripts.

The project files under `src/` compile Creel's own files together with the matching folder in
`external/Files/src/` as linked items.

## Status

- The desktop app builds and starts on macOS from this layout. Linux has not been built from it.
- The shared sources in the fork still contain `#if !WINDOWS` branches; moving those into Creel is
  future work, and the fork's Windows target has not been built since the split.
- A few tests that read repository files by path still expect the old single-repository layout.
- The CI workflows under `.github/workflows` came over with the history and have not been adapted.

## Build

Requires the .NET SDK 11.0.100 or later.

```sh
git clone --recurse-submodules https://github.com/lextudio/Creel.git
cd Creel
dotnet build src/Files.App -f net10.0-desktop
dotnet build tests/Files.Platform.Tests
```

## Keeping the project files in step

The shared projects are derived from the fork's project files:

```sh
python3 scripts/creel/sync-project.py Files.Shared Files.Core.Storage Files.Core.SourceGenerator \
    Files.App.Storage Files.App.Controls Files.App
python3 scripts/creel/link-test-sources.py
```

Run both after the submodule moves to a commit that changes a project file.

## License

Files is MIT licensed; the Linux and macOS additions are MIT and MPL-2.0. See `LICENSE-MIT`,
`LICENSE-MPL` and `NOTICE.md`.
