# CourseFlow by Avanish

**Free, open-source, offline-first video course organiser and study tracker.**

## Download

| Platform | Release status | Installer |
| --- | --- | --- |
| Fedora | Stable — tested by the maintainer | [RPM release](https://github.com/steve404x/courseflow/releases/tag/v2.1.3) |
| Windows 10/11 x64 | Experimental beta — device testing needed | [Windows beta release](https://github.com/steve404x/courseflow/releases/tag/v2.1.3-windows-beta.1) |

Version **2.1.3**. No subscription, advertisements, mandatory accounts, or built-in telemetry. Your videos and study records remain on your device.

![Historical CourseFlow dashboard with demonstration data](previews/Overview.png)

*Earlier appearance shown with sample data; version 2.1.3 uses the new 4px-corner styling.*

## Features

- Organise local course folders, sections and lectures without moving your media.
- Resume video playback, track unique viewing coverage and lecture completion.
- Plan study dates and daily goals; follow course and study progress.
- Take timestamped notes, bookmarks and flashcards with review scheduling.
- Read attached PDF/code resources, search captions and export learning records.

See [CONTRIBUTING.md](CONTRIBUTING.md) to help improve CourseFlow. The original Avanish-owned source is dual-licensed MIT OR GPL-3.0-only; complete application distributions use GPL v3. See [LICENSING.md](LICENSING.md).

Release date: 29 December 2026

CourseFlow is a desktop app for studying video courses you keep on disk. CourseFlow indexes
folders in place. It has no account, cloud service or built-in update feed.
Fedora and Windows share the same Python/GTK4/GStreamer application source.

## Notebook 2.1.5 appearance standard

- Universal 4px app component corners, including cards, buttons, fields, popups,
  checkboxes, sliders, the player controls, and internal panels.
- Six original Avanish palettes; System, Light and Dark modes.
- Colour, glass, reflection and shadow sliders in Appearance. Existing colour,
  glass, mode and palette preferences retain their values. New defaults are
  42% reflection and 70% shadow.
- Drag across the desktop sidebar or player tab/mode selector to select another
  item. Page transitions follow the direction of navigation and respect GTK's
  system animation preference. The collapsed rail and player tool tabs show
  the selected icon and its name; inactive items are icon-only.
- Padded pencil edit controls; Settings contains About with the version, release
  date and description. The existing expanded-sidebar option remains available.
- CourseFlow is a desktop app, so Notebook's Android-only dock and paper page
  tools are not added. The course library, planner, playback, completion, notes,
  flashcards, search, exports and SQLite schema retain their behavior.

GTK paints translucent gradient material; it does not use the WebView CSS
backdrop blur. Appearance export retains the old schema-2 keys when reflection
and shadow are at their defaults. Non-default values are exported as the two
optional Notebook-compatible fields. Earlier files are still accepted; older
apps with strict theme-file parsing may reject the extra keys until updated.
Choose Light or Dark for an exact cross-device theme match.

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

Close CourseFlow before upgrading. You can make an optional copy of your study records with **Settings → Back up database** first. The package updates the existing app in place and reuses the same database. Download the RPM from the stable GitHub release, then run the following on Fedora Workstation.

```bash
sudo dnf install ~/Downloads/courseflow-2.1.3-2.noarch.rpm
courseflow
```

The launcher is also listed under **CourseFlow by Avanish**. The RPM is unsigned. For future updates, close CourseFlow and install a newer local RPM with DNF. Installed dependencies come from your configured repositories. Video and audio format support depends on Fedora's installed GStreamer plugins. H.264 playback may need the OpenH264 plugin in the recommended dependencies.

### Windows 10/11 x64 (experimental beta, online installer)

Run `CourseFlow-by-Avanish-2.1.3-Windows-x64-Beta-Setup.exe` and approve installation
in the dialog. The installer is unsigned and built for x86-64, not ARM64.
The executable embeds the same CourseFlow source as the RPM and installs a
private MSYS2 UCRT64 runtime with GTK4, GStreamer, Poppler, Python and ffprobe.
An internet connection is required for initial installation and repair. Runtime
downloads are substantial; setup may take several minutes. The official MSYS2
bootstrap's SHA-256 is checked and pacman uses its normal package signature
validation. The app is designed to work locally after installation. This first Windows beta has not yet been validated on a Windows device.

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

The app uses Python, GTK 4, Cairo, Poppler, GStreamer, SQLite and ffprobe. The 2.1.0 RPM was extracted and exercised in an isolated Wayland test display on Fedora 45, including generated MP4/H.264 and WebM/VP8 videos. The tests used a synchronised silent audio sink. Real audio output, hardware decoding, file chooser portals, GNOME Wayland window behaviour and a live DNF installation were not exercised.

The 24 automated tests passed. A separate test opened a temporary 2.0.0 library with the extracted 2.1.0 player. All 15 study tables matched before and after theme transfers and restart. Tests also covered planner changes, review cards, loop playback, notes, resume and both directions of theme transfer with Video 2.0.1. The screenshots use example data.

To run from the source directory with dependencies installed, use `python3 src/courseflow.py`. To build a local RPM or run the model tests, use the following commands from the CourseFlow directory.

```bash
bash build-rpm.sh
python3 -m unittest discover -s tests -v
```

The optional desktop test writes screenshots of the entire test display, so run it on an isolated display with no other windows or personal content. It creates a temporary application data directory and uses generated example courses. It needs FFmpeg with libvpx, libopenh264 and libvorbis, ImageMagick, and the normal application dependencies.

```bash
out=$(mktemp -d)
bash tests/fixtures.sh "$out"
python3 tests/desktop.py "$out/sample" "$out"
```

### 2.1.1 verification

All 26 regression tests passed, including the 24 original learning tests and the Avanish UI migration and generated-CSS tests. The source compiles with Python. The 2.1.0 screenshot previews are historical; native GTK rendering, real video playback and installation on a running Fedora desktop were not exercised for 2.1.1.


### 2.1.2 verification

All 27 automated tests passed, including 108 appearance combinations (six
palettes, two modes, three colour levels and three glass levels) compared with
the frozen JavaScript reference, the portable-theme tests, and all unchanged
study/import/progress tests. The Python sources compile. The model, engine,
player, library, planner, flashcard and study files are byte-identical to 2.1.1.
The earlier screenshots in `previews/` are historical; they are not screenshots
of the new GTK styling.

This build workspace did not provide GTK4 or rpmbuild. Native GTK CSS parsing,
desktop rendering, video playback and Fedora RPM installation were not
exercised for 2.1.2. Build and verify with the official Fedora tool locally:

```bash
sudo dnf install rpm-build
bash Build-CourseFlow-by-Avanish-2.1.2-Fedora.sh
sudo dnf install ./courseflow-2.1.2-1.noarch.rpm
```

The standalone helper builds next to itself, uses no network or sudo, checks the
RPM digest and identity, and does not install anything. Run the installation as
a separate command. Close CourseFlow first; the package keeps its application ID
and data path.


### 2.1.3 verification

33 automated regression and UI-model tests passed on Linux. Python source
compilation, RPM headers and dependency metadata, RPM payload extraction and
file-by-file comparison, and Windows PE headers/imports and embedded payload
comparison were verified. The GTK4 graphical runtime, Windows installer
execution, actual video playback and a live Fedora DNF install were not
available in the build workspace. The previews are historical and should not
be treated as screenshots of 2.1.3. Windows is a first test build, not a
fully validated Windows release.

The maintainer confirmed the 2.1.3 Fedora RPM works. Release 2 adds licensing and packaging documentation without changing application behavior. Windows remains an experimental beta. The complete source is available under the licenses described in LICENSING.md.
