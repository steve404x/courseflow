# CourseFlow by Avanish 2.2.1

Release date: 30 December 2026

**Fedora release:** CourseFlow 2.2.1 is available through the [COPR repository](https://copr.fedorainfracloud.org/coprs/steve404x/courseflow/) for Fedora 44 and 45 (x86_64). Both targets passed [build 11620638](https://copr.fedorainfracloud.org/coprs/steve404x/courseflow/build/11620638/). The existing [Windows 2.1.3 beta](https://github.com/steve404x/courseflow/releases/tag/v2.1.3-windows-beta.1) remains unchanged. See [LICENSING.md](LICENSING.md) for the existing MIT OR GPL-3.0-only source grant and GPL-3.0-only distribution terms.

A desktop app for studying video courses you keep on disk. CourseFlow indexes
folders in place. It has no account, cloud service or built-in update feed.
Fedora and Windows share the same Python/GTK4/GStreamer application source.

## Avanish Unified Design System 2.4.2

Fedora uses a hybrid integration: the unchanged SDK theme, CSS, Core and
Navigation modules are vendored in `src/uds/`. The sidebar and Settings
screen use real SDK buttons, selection indicators, sliders, switches,
select menus, dialogs and theme tokens. The existing native GTK4 course
browser, dashboards, planner, study panels, player and file dialogs retain
their native functionality, using the same official palette values,
4px corners, compact spacing and directional transitions. This keeps
GStreamer out of the WebView rendering pipeline.

The sidebar scrolls when window height is limited and supports an expanded
mode, keyboard navigation and drag selection. The six palettes, three modes,
four intensity controls and theme-file import/export retain their existing
settings. Native font setup validates the actual Pango glyphs and falls back
to system sans-serif rather than rendering missing glyphs. Fullscreen hides
the app header and sidebar; existing media-control auto-hide remains intact.

Settings is preloaded and kept alive during navigation. Switching to/from
the SDK pane avoids GTK snapshot animations that can render a black frame;
both WebKit panes paint the same opaque, window-aligned theme gradient as
the native application. The sidebar animates its native width in both
directions using the SDK easing curve and retains its SDK selection indicator.
GTK paints translucent gradient material rather than CSS backdrop blur.
If WebKit cannot load, the app falls back to the native GTK navigation and
Settings interface. Windows remains a native GTK interface (no Windows
installer was produced or tested for 2.2.1). The SQLite data path, schema,
imported course folders and all application features retain compatibility.
The existing appearance JSON import/export format is preserved. The app
requires no account or network for study.

## Study tools

### Plan the week

Open **Planner → Plan a course**, choose a course and a starting date, then set a daily budget in minutes. The suggested budget comes from your daily goal. Select **Weekdays only** to skip weekends. The preview shows how many lectures and days are needed and when you will finish. The planner keeps each lecture intact, so a long lecture may exceed the daily budget. Unknown durations reserve one day’s budget. It uses remaining lecture time at normal speed, respects existing plans and skips completed lectures.

Select a date and choose **Add lecture** to schedule a single unfinished lesson. The calendar button in a course also schedules individual lectures. Click the date on a planned lecture to move or remove it. Undo is available directly after adding a course plan. Undo removes unchanged entries from that batch without changing completion. Each lecture has one planned date. The checkboxes in the planner and library refer to the same completion record.

### Practise at the right moment

- In the player, press **Q** to pause and create a flashcard linked to the current timestamp. Use the flashcard button next to a note, bookmark or transcript line to copy its text into the answer. Add a question and save. You can also create standalone cards on the Flashcards page.
- Choose **Review now**, recall your answer, then select **Show answer**. Again returns the card to the end of this session. Hard, Good and Easy set progressively longer intervals. The buttons preview the next wait. Undo reverses the latest rating in the open session. Select the time to replay the source video.
- In **Notebook**, star important notes and bookmarks, search across text, course and lecture titles, or filter by type and course. Markdown export includes the matching entries. Open **Unfinished notes** to resume a draft. Your note timestamp follows the moment you began typing.
- To practise a difficult passage, press **[** at its start and **]** at least one second later. The repeat button below the player cycles through start, end and off. Press **backslash** to clear the loop. Seek outside the passage to end repeat. Press **U** to find the first unwatched gap of at least one second. Playback sampling can let the loop run slightly past its endpoint.

### Read your results

**Insights** compares the last 7, 30 or 90 days with the preceding period, including today in the current period. It shows current and best streaks, study time per active day and goal hits against your current daily target. Select graph points for a breakdown. Estimates for each course use its saved playback speed. Export daily figures and flashcards as separate CSV files. Times and review dates use the computer’s local calendar.

## Install

### Fedora

Close CourseFlow before upgrading. You can make an optional copy of your study records with **Settings → Back up database** first. The package updates the existing app in place and reuses the same database. The recommended installation for Fedora 44 and 45 (x86_64) is COPR:

```bash
sudo dnf copr enable steve404x/courseflow
sudo dnf install courseflow
```

For existing COPR installations, run `sudo dnf upgrade --refresh courseflow`. WebKitGTK 6.0 is a runtime dependency resolved by DNF. Alternatively, build an unsigned local RPM using `bash build-rpm.sh` and install it:

```bash
sudo dnf install ~/Downloads/courseflow-2.2.1-1.noarch.rpm
courseflow
```

The launcher is also listed under **CourseFlow by Avanish**. The RPM is unsigned. For future COPR updates, close CourseFlow and run `sudo dnf upgrade courseflow`. Installed dependencies come from your configured repositories. Video and audio format support depends on Fedora's installed GStreamer plugins. H.264 playback may need the OpenH264 plugin in the recommended dependencies.

### Windows 10/11 x64 (online installer)

If you build the optional Windows installer locally (not validated as part of this Fedora-only update), run `CourseFlow-by-Avanish-2.2.1-Windows-x64-Setup.exe` and approve installation
in the dialog. The installer is unsigned and built for x86-64, not ARM64.
The executable embeds the same CourseFlow source as the RPM and installs a
private MSYS2 UCRT64 runtime with GTK4, GStreamer, Poppler, Python and ffprobe.
An internet connection is required for initial installation and repair. Runtime
downloads are substantial; setup may take several minutes. The official MSYS2
bootstrap's SHA-256 is checked and pacman uses its normal package signature
validation. The application works locally after the installation.

Installation is per user; it creates a Start menu shortcut and an Apps &
Features uninstall entry. It does not replace a global Python or MSYS2
installation. Close an existing CourseFlow instance before upgrading. A
dependency check runs before the updated application source replaces the old
copy. Windows study data lives at
`%LOCALAPPDATA%\avanish.courseflow\library.sqlite`. Uninstall preserves it
and does not remove imported course folders.

Runtime, launcher, and installer scripts are in `windows/`. Build the
Windows installer from Linux with Python 3 and GNU binutils:

```bash
python3 windows/build_windows.py dist
```

MSYS2 installer documentation:
https://www.msys2.org/docs/installer/

## First course

1. Click **Import** or drop folders onto the window. Choose **One folder per course** for a single course with sections, or **Master folder** for a directory with a separate course in each immediate subfolder. Avoid importing overlapping folders in two different modes.
2. Check the preview for lecture counts, duration and resource counts. Click **Add to library**. Your course files stay in place. A scan can take time on a large or external drive.
3. In **Library**, choose a course, then a lecture. The arrow button on the course row continues playback. The checkbox before each lecture marks it complete or incomplete.
4. **Settings** lets you change the greeting, System, Light or Dark mode, six unified palettes, the daily target, default speed, automatic playback, folder watching and other options. Expand the icon sidebar using its top button.

### File organisation

Numbered course folders stay in numerical order within each parent, even after renaming a course or watching a later chapter. Resume still uses your last activity. In **All courses**, numbered folders without videos appear after scanning alongside their siblings with an **Open folder** action. These folders do not count toward lecture totals or completion.

Use numbered folders for sections and numbered filenames for ordering. For example, a course named Educational Psychology could contain a section named `01 Learning`, a video named `02 Classical conditioning.mp4`, a matching `02 Classical conditioning.en.srt` and an exercise named `02 Practice.pdf`. Related materials are matched by filename or a unique leading number within a section. You can also attach files from the player's Resources panel. Code project directories with common project manifests are grouped as a single resource. TypeScript text files are treated as resources.

Use **Reorder** in the course to rearrange lectures within a section. Edit a course to rename it, select a local cover image, or add comma-separated tags. The first tag groups subject totals. Use **Career tracks** for your own ordered lists of courses with combined progress.

The app checks watched folders about every 45 seconds while open. Use the Library refresh button for a manual scan. A moved or renamed video can recover its progress from a unique missing entry using file size and samples of file content. Ambiguous duplicates and re-encoded files may need manual review. Rescanning an unavailable volume keeps its records. To move an entire course, import the new location and verify the results before removing the original folder from Watched folders.

## Reading your progress

- A lecture checks itself after **90% of its unique timeline** has played. Pausing, jumping ahead and replaying the same part do not add extra coverage. Playback speed changes how much course material you can cover per minute.
- Manual checks update the completion graph and counts immediately. They never add study time. Unticking a lecture above the 90% threshold keeps it unchecked until you tick it again. Unticking below threshold allows automatic completion later.
- **Study time** measures actual playback time, including review sessions. **Lectures done** counts current completions by date. Unticking removes that completion from the graph.
- Switch between daily, weekly, monthly and yearly periods. Hover over a point or calendar square and click it for a breakdown. The calendar shows approximately one year of playback.
- Time remaining estimates unwatched video at normal speed, excluding completed lectures. Estimated days use the daily goal. Estimates can be incomplete if a file's duration could not be read. Dashboard sections can be switched on and off using the tools button.
- Example dashboard images use test data. A fresh install starts empty.

## Playback and study

Standard mode has a lecture list and a quick note editor. Cinema gives the video more space. Study puts your notes and resources next to the video. Drag the dividers to adjust panel size. The preferred mode, panel width, playback speed and track preferences are stored by course. Individual files can have different available audio and subtitle streams.

Choose Resources to read a PDF, browse a code file or open the folder containing a project or archive. Tick exercises as you complete them. By default, autoplay stops when a lecture has unreviewed attached resources. Change this in Settings. Use **Save at time** to keep a note. Drafts are saved locally by lecture as you type and when you leave the player. Use Notebook to edit, delete, revisit or export notes and bookmarks.

The transcript and search index read external SRT, VTT, SSA and ASS files. Embedded subtitles can be played when supported by GStreamer. For transcript search, add an external subtitle file. Up to 12 MiB of each external caption file is indexed. Disabling subtitle search in Storage removes the local text index. Code previews show the first 512 KiB and do not run the code.

| Shortcut | Action |
|---|---|
| Ctrl+O / Ctrl+K | Import or search |
| Space / K | Pause or resume |
| Left / Right | Seek 5 seconds |
| J / L | Seek 10 seconds |
| Up / Down / M | Volume up, down or mute |
| N / Shift+N | Next or previous lecture |
| Comma / Period | Slow down or speed up |
| C / B | Toggle captions or add a bookmark |
| Q | Create a flashcard at the playback position |
| [ / ] | Set the start or end of a repeating passage |
| Backslash | Clear repeat |
| U | Jump to the first unwatched gap |
| P / R | Lecture list or resources |
| F / T | Fullscreen or mini player |
| I / ? | Media information or shortcuts |
| Esc | Leave text entry or fullscreen, then return to the course |

The mini player remembers its last size. On X11 it requests above-window placement. On Wayland, the desktop compositor controls placement and stacking. If the mini player sits behind other applications, right-click its title bar and select **Always on Top** where available.

## Storage and backups

On Fedora, the local database lives at `$XDG_DATA_HOME/avanish.courseflow/library.sqlite`, normally `~/.local/share/avanish.courseflow/library.sqlite`. On Windows it lives at `%LOCALAPPDATA%\avanish.courseflow\library.sqlite`. It contains local paths, captured subtitle text, study history, notes, drafts, plans, cards and review dates. It is not password protected.

Use **Settings → Back up database** to create a consistent SQLite backup. This covers the index and learning data. Back up your media separately. To restore, close the app, move the existing database and its matching WAL and SHM sidecar files to a safe folder, then place your backup in the data directory as `library.sqlite`. Keep your original files until you verify the restore.

## Testing and builds

The complete source includes the original study/playback code, build scripts,
SDK source and regression tests. To build locally on Fedora, install
`rpm-build` and run the following from the CourseFlow directory:

```bash
bash build-rpm.sh
python3 -m unittest discover -s tests -v
```

The optional desktop tests require a private graphical test display with
GTK4, WebKitGTK 6.0, GStreamer, Poppler and the usual application runtime
dependencies. They use a temporary SQLite database and generated media, never
your existing library. Install FFmpeg (VP8, Vorbis and H.264 encoding) and
ImageMagick for the playback test. A separate Playwright test exercises the
SDK-backed panels without the app, using a locally installed Chromium.

```bash
out=$(mktemp -d)
bash tests/fixtures.sh "$out"
python3 tests/desktop.py "$out/sample" "$out"
python3 tests/uds_gtk_smoke.py
python3 tests/uds_browser.py /path/to/chromium
```

See `RELEASE-NOTES-2.2.1.md` for the exact test scope and limitations.
