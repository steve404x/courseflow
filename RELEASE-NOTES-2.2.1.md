# CourseFlow by Avanish 2.2.1 — 30 December 2026

Fedora maintenance release for the UDS 2.4.2 integration.

- Settings now loads once, remains attached to the GTK stack, and is shown
  only after its SDK theme configuration is acknowledged. A native themed
  loading state covers cold starts. Transitions involving WebKit do not
  use GTK snapshots, avoiding the reported black-frame flicker.
- Both embedded panes have an opaque theme-colored renderer fallback and
  a full-window gradient aligned with native content using the exact
  SDK background tokens. This fixes the reported white Settings background.
- Sidebar expansion/collapse animates the GTK width on the frame clock over
  190 ms using the SDK easing curve. Route slots stay fixed, and icon and
  label placement follows the changing viewport. Redundant theme/selector
  refreshes are avoided; route navigation is coalesced.
- No change to the SQLite schema, data location, features, package ID, or
  playback and course-management logic. All eight vendored UDS files
  remain byte-identical to the official SDK.

Validation: 34 Python unit tests, the GTK/WebKit integration suite for all
ten routes and settings controls, and the new GTK/WebKit rendering
regression passed. The latter verifies cold and repeated Settings visits,
the themed background tokens and geometry in light/dark modes, actual
intermediate sidebar widths in both directions, and that route updates
do not reapply the SDK theme. Tests ran with a virtual Linux display using
software rendering, not the physical Fedora laptop's Wayland/GPU setup.
No Windows installer was built or tested. No GitHub publishing was done.
