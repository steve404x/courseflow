# CourseFlow by Avanish 2.2.0 — 30 December 2026

Fedora hybrid upgrade to Avanish UDS 2.4.2, based on CourseFlow 2.1.3.

## Integration

- `src/uds/theme.js`, `style.css`, `ui-core.js`, `ui-navigation.js`, and the
  two Inter fonts and licenses are verbatim files from the official UDS
  2.4.2 SDK. `SDK-SHA256SUMS` records their original hashes.
- A local GTK4 WebKit host composes the SDK's Core buttons, icons, input,
  field, modal, switch, slider and select with its actual theme card styles,
  Navigation selector (including vertical pointer and keyboard selection),
  and theme application. No Playground app, demonstration code or sample
  user data is installed.
- All ten destinations are available in the original compact and expanded
  sidebar. Settings includes the existing display name, all six palettes,
  system/light/dark modes, four material adjustments, JSON theme transfer,
  study goal and customization, playback preferences, rescan, storage,
  watched folders, backup and About actions.
- The course browser, player, study panels, charts, data/edit dialogs and
  file choosers remain GTK4. Their native material adapter is compared against
  the official SDK's calculated tokens. GTK has no CSS backdrop-filter;
  its glass is simulated using the same translucent material values. The
  WebKit views use the original CSS; they cannot blur native content outside
  their own view. Fedora routes retain directional vertical selection.
- Font registration now validates actual Pango glyph rendering in both
  weights and falls back to the platform sans-serif face if necessary.
  Native charts use PangoCairo for consistent text.
- Fullscreen hides the header, navigation and study footer. The original
  video-control auto-hide behavior, pause/seek/resume and keyboard
  shortcuts are retained.
- Native navigation and Settings are available as a fallback if WebKit
  is unavailable or fails to initialize.

## Data and compatibility

Existing package name `courseflow`, app ID `avanish.courseflow.Desktop`,
local SQLite database path and schema are unchanged. Core model, GStreamer
engine, library, planner, flashcard, insight, learning, study and artwork
modules are byte-identical to 2.1.3. Settings are stored in the same prefs
table. CourseFlow has no Firebase dependency, account or cloud sync. All
data remains local. No new study features or sample library were added.
The source includes the original Windows build scripts updated to bundle
the source assets; a Windows installer is outside this Fedora release
and was not built or tested.

## Validation

- 34 automated Python tests passed, including the 33 original tests
  and a byte-level integrity check for the vendored SDK. The 108
  native/CSS colour combinations are compared to the SDK's exact JavaScript.
- Actual GTK 4.18/WebKitGTK 6.0 integration: all ten routes, expanded rail,
  color palette, mode, four sliders, playback preference, theme import,
  export, reset, persistence and font rendering passed.
- Actual GStreamer 1.26 playback suite with generated VP8/WebM and
  H.264/MP4 videos: course import and sorting, external captions, transcript,
  PDF resources, mini player, layout modes, seek, playback rate, manual and
  automatic completion, resume, active Library route, full-screen
  chrome visibility and all the original desktop regression checks passed.
- The native-only fallback route and appearance smoke test passed.
- Fedora RPM header, dependency metadata, digest, version command and
  payload extraction verified. All 68 installed source, SDK and icon
  files matched the validated source. The RPM is unsigned, as in 2.1.3.

The graphical tests ran in an isolated Linux virtual display rather than on
Avanish's actual Fedora laptop. The video tests used a synchronized silent
audio sink; physical speaker output, hardware acceleration, portal file
chooser integration and an actual DNF installation on Fedora were not
verified. The native GTK fallback preserves behavior without WebKit. No
GitHub push or remote publishing was performed.

To upgrade, close CourseFlow and install the local 2.2.0 RPM using DNF.
The existing library and preferences are reused. A database backup can be
made from Settings first.
