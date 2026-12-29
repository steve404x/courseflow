# CourseFlow licensing

Copyright (c) 2026 Avanish

## Original source: two options

Avanish-owned CourseFlow code and original project materials in this repository
are offered under your choice of the [MIT License](LICENSE-MIT) **OR** the
[GNU General Public License version 3](LICENSE) (SPDX: `MIT OR GPL-3.0-only`),
unless a file identifies a different third-party license. This grant applies
to the CourseFlow snapshot in this repository; it does not relicense separate
Avanish applications or the upstream design-system repository.

## Distributed application

The complete CourseFlow application, including Fedora and Windows builds that
use the GPL-licensed Poppler PDF library, is distributed under GPL-3.0-only,
with the original third-party licenses preserved. The MIT option is for
Avanish-owned source, not a waiver of any third-party copyleft or notice
requirements. Scripts and the preferred source for modifying the release are
available in this repository and the source archive attached to the release.

## Third-party components

- Inter fonts: SIL Open Font License 1.1, see `src/Inter-LICENSE.txt`.
- Historical Manrope font assets: SIL OFL 1.1, see `src/Manrope-OFL.txt`.
- Lucide/Feather glyphs: ISC and MIT; see `src/aui-icon-LICENSE.txt` and
  `src/Feather-LICENSE.txt`. Original copyright notices remain intact.
- GTK, libadwaita, GStreamer, Poppler, Cairo, librsvg, Python, SQLite and
  FFmpeg/ffprobe are external dependencies with their own licenses. The Fedora
  package obtains dependencies from configured repositories; the Windows beta
  installs them from official MSYS2 UCRT64 repositories, rather than bundling
  their binaries in the installer. See their upstream package licenses.

No proprietary lecture videos, PDF books, private data, or authentication
credentials are included.
