# Master design specification — @avanish_ui 1.0.0
All 49 decisions approved in the design conversation. Exact machine-readable colours, spacing, sizes, timings and semantic names live in the canonical JSON registries; this document records their intended application. A locked decision is a requirement, not proof every host app implements it yet.

## Phase 1: Colours and themes
1. Seven themes: Liquid Ice, Midnight Aurora, Snow White, Sage Green, Lavender, Autumn, Sky Blue. Default light=Liquid Ice, default dark=Midnight Aurora; explicit theme choice uses its own variant.
2. Fourteen exact palettes, each with background, glass, secondary, border, highlight, accent, primary text and muted text. Use tokens/design.json. Preserve visually distinct cyan, neutral white and azure families.
3. Native theme accent, cyan/sky/ocean/sage/lavender/rose/amber/graphite presets, custom HEX/RGB with contrast-safe foreground. Accent affects controls and selection; not semantic statuses.
4. Text hierarchy: primary text for titles/body, secondary for metadata, muted/disabled distinct, links contrast-safe accent; active icon accent, inactive secondary, ordinary actions primary. 4.5:1 text, 3:1 large text/essential graphics where applicable; black or white on accent.
5. Semantic success, warning, error, information and pending colours independently defined for light/dark; use icon or label as well. Reserve red for destructive/error states.
6. Liquid glass light 55% opacity, 16px blur, 80% border, 10% glow; dark 100% opacity, 40px requested blur (skip invisible backdrop on opaque surface), 100% border, 30% glow. Solid fallback, reduce effects, readable overlays.
7. Standard border 1px, selected/focus 2px. None/low/medium/high elevation; subtle gradient backgrounds, solid primarily accented buttons, no continuous animated gradients. Respect performance setting.
8. Light/dark/system/scheduled, theme/accent/opacity/blur/glow/shadows/gradients/density/motion, reset and JSON appearance export/import. Optional host-authorised cross-device sync, safe local defaults. No sync implementation in design library.

## Phase 2: Typography
9. Manrope universal interface, JetBrains Mono technical, tabular numerals, appropriate fallbacks for unsupported glyphs, local fonts.
10. Display 36/700, page 28/600, section 22/600, card 18/600, subtitle 16/500, body 14/400, button/label 14/600, secondary 12/400, caption 11/400. Line heights 1.5 body and 1.25 headings; logical desktop pixels/Android sp; tighter large heading tracking; left aligned.
11. 14 approved families: Manrope, Inter, DM Sans, Lora, Merriweather, JetBrains Mono, Kalam, Caveat, Patrick Hand, Handlee, Architects Daughter, Indie Flower, Shadows Into Light, Dancing Script. Separate document and interface preferences, font preview/import in writing apps, licence notices. Temporary DM Mono and nearest Manrope weight fallback are blockers recorded in manifest.

## Phase 3: Iconography
12. Lucide geometry, theme-aware duotone, 24×24, 2.5 stroke, rounded caps, 16/20 small, 32/48 large, 48dp mobile touch.
13. Exactly 56 initial action mappings in registry, central semantic names. No local remapping in production; add specialised icons centrally. Icon-only labels/tooltips.
14. Shared Liquid Ice launcher artwork, Midnight alternative, unique app symbol, consistent padding/weight, no initials/app text, Android adaptive and monochrome, Fedora SVG transparent exterior. Actual OS theme responsiveness platform-dependent.

## Phase 4: Geometry & layout
15. 6px standard cards/buttons/inputs/nav/menu; 3 checkbox, 4 badge, 12 dialogs and sheet top, circular radios/avatars and pill switches/progress. No unnecessary pill treatment.
16. 4-point spacing scale; default margin 12, internal 16, icon gap 8, related 8–12, component gap 20, section 24, major 32. Compact 8/12/12, comfortable 12/16/20, spacious 16/24/24 (margin/padding/gap).
17. Control heights 32/40/48, row heights 40/48/56, checkboxes/radios 16/20/24; switch 32×18/40×22/48×26, avatars 32/40/48. Desktop default medium, Android large, mobile 48dp hit target, FAB 56dp.
18. Responsive breakpoints below 600 compact, 600–839 medium, 840–1199 expanded, 1200–1599 large, 1600+ extra large. Based on available window, not nominal device. Single column, adaptive grid, bottom nav/rail/sidebar, settings and modals adapt.

## Phase 5: Navigation
19. Android bottom bar above system inset, horizontal scroll overflow (never multirow), icon+short label default, icon-only optional, accent selection, reveal selected, preserve scroll, swipe on bar, 48dp targets; aim five visible on standard phone.
20. Desktop sidebar 224px expanded, 64px collapsed; tablet rail 72dp. Item 44/48, icon 24, gap 4, padding 12. Vertical scroll, resize/collapse where practical, remember state, account/settings accessible, keyboard/tooltips.
21. Title bar 36, desktop toolbar 48/40, Android toolbar 56/48; icons 24, horizontal padding 12, gap 8. Leading page title/back if needed, trailing relevant actions; no redundant headings, OS names, controls. Native decorations when preferable.
22. Underline page tabs, filled segmented controls, pill filters/chips. Scroll horizontally, reveal selection, preserve independent positions, keyboard navigation; Android swipe where compatible, height 40/48.
23. System back, swipe, pull-refresh, long press, drag, pinch gestures where appropriate; accessible alternatives. Desktop Ctrl+K command, Ctrl+N new, Ctrl+S save, Ctrl+F find, Ctrl+Z undo, Ctrl+Shift+Z redo, Ctrl+Tab next, Escape dismiss, Alt+Left back, Ctrl+, settings, F11 fullscreen. Preserve input/user state; warn before loss. Respect immutable records.

## Phase 6: Components
24. Primary, secondary, outline, ghost, destructive, disabled, icon, split, full-width, FAB. Short labels, one primary per logical group, press/focus/loading, no duplicate submissions, avoid duplicate Add controls.
25. Labels above fields, 6px border, accent focus, clear search, show password, required indicator, below-field validation, retain entered data. Appropriate keyboard/autofill; read-only copyable, distinct disabled.
26. Checkbox independent, radio single, switch immediate, segmented related options, slider/range numeric, rating, removable chips/multiselect. Selected state not colour alone, keyboard/touch, commit per form policy.
27. Glass, selectable, expandable, statistic, action, outlined cards, flat/split/scroll panels, masonry and carousel. Radius 6/pad16/gap20; adaptive content height, no nested card clutter; resizable desktop panels.
28. Record leading icon/avatar/checkbox, title+metadata, trailing status/action. Open on click, select long press/Ctrl-click/Shift-range, contextual right-click, reversible swipe, optional reorder, virtualisation, search/group/filter. Batch obeys access controls.
29. Tables sticky header, sort/filter/selection, authorised inline edit, resize/visibility, optional pagination/grouping/CSV; 44/48 row, horizontal dividers, numbers right, horizontal scroll, freeze column where relevant, mobile cards if clearer.
30. Dialog/sheet/context/dropdown/popover/tooltip/fullscreen forms. Dialog 12px/360–480px, sheet top12, menu6, readable opaque surfaces, focus trap/restoration, dismiss Escape/outside where safe, unsaved data warning, no unnecessary modal stacking.
31. Toast ~3s, actionable snackbar ~6s accessible adjustment, persistent critical banner, notifications, badges, progress and loading/skeleton. Deduplication, retry, no blanket loading for local operation; undo only reversible operations, reduced motion.
32. Empty/search/offline/error/restricted states: one icon + short heading + needed explanation + relevant recovery. Hide restricted sections and unavailable actions rather than repeating access labels. Preserve queued and unsynced data.
33. Bar/line/area/pie/donut/radar/heatmap/sparkline/combined visualisations, theme accent primary, secondary series distinguishable, semantic status, accurate scales/units, subtle grid, labels/legend where useful, touch/hover details, accessible numerical alternative, no 3D distortion.
34. Day/week/month/year/agenda where relevant, current date and selection distinct, locale/timezone/week start/time format, activity heatmap levels, chronological/reverse timeline, events link to records, adaptive layout.
35. Rich text, 14 approved fonts, inline formatting, list/heading/quote/checklist, alignments, image/link/table/attachment, undo/redo, find/replace, Markdown, focus mode, count. Separate document font, save per data rules, preserve history/cursor, hide editing in read-only. UI library supplies patterns; native editor engine is host-owned.
36. File list/grid/tree/breadcrumb, thumbnail, multiselect, native file picker/drop, local preview PDF/image/text, zoom/pan/rotate/fullscreen, transfer progress/speed/ETA with supported pause/resume/cancel/retry, authorized rename/move/copy/share/delete, confirm overwrites.
37. Local immediate search, remote debounce, authorised records only, case-insensitive, category/date/tag/status filters, result highlights, recent clearable history, one-click filter reset, keyboard navigation, Ctrl+K command palette. Cross-app search separate privacy-aware integration.

## Phase 7: Motion and interaction
38. Press 80–120ms, hover150, toggle180, tabs/menu200, card250, dialog/sidebar300, page/shared400. Spring-inspired significant transitions, quick fade/slide; no decorative continuous motion, interruptible compositor-friendly motion, reduced motion preference.
39. Subtle hover/press/ripple/focus/selection/drag/disabled/error feedback. Native haptic light for selection/long press, important success/failure distinct where supported, no routine typing/scroll/navigation haptics, respect system settings, no mandatory audio. Pending vs completed distinguished.
40. WCAG AA text, 3:1 essential graphics/large text, font scaling, 48dp targets, accessible roles/names, keyboard, focus, no colour-only information, reduce effects/motion, high contrast, layout reflow and alternatives to gestures.

## Phase 8: Application interfaces
41. Settings category order: Appearance, Account, Synchronisation, Privacy & security, Notifications, Backup & restore, Devices, Shortcuts, Performance, About. Reuse labels/icons, hide unsupported options, settings search, category reset, sensitivity confirmations.
42. App name/icon, direct Google where supported, no manual project ID for predefined project, no OS names, secure browser/native provider auth, local secure session/credential storage, account profile/sessions/sign-out, protect local-only data. Auth belongs to host.
43. Compact state, details in settings, automatic/manual sync & retry where supported, queue preservation, conflicts safely resolved. Encrypted backup, metadata, validation/preview, safe merge/replace, no credentials/tokens. Backup engine belongs to host.
44. Group notifications, record deep links, unread badges, dismiss/read/clear, custom reminders, respect OS permissions/DND, lock-screen privacy, persistent only where required. Retain existing app-specific schedules.
45. Device list/state/current, QR where supported, rename/revoke/connect, remote capability visibility, application lock/biometrics where supported, permission requests as needed. No UI-only enforcement; secure pairing protocol may remove number match only after application security review.
46. Quality/balanced(default)/efficiency, startup lazy components, incremental updates, virtual lists, appropriate cache/images, avoid layered blur/polling, suspend offscreen/minimized rendering, adaptive retries, event-driven background, OS battery saver. No unmeasured resource guarantees.
47. About app name/version, release notes, licences, technical info/developer, design version. Semantic versions, stable/preview distinction, trusted authenticated update source, user-authorised install, preserve data/signatures, optional checks and metered preference. Update engine belongs to host.

## Phase 9: Architecture
48. JSON authoritative source, generated CSS/Android resources/GTK definitions; central icons/fonts, reusable per-platform implementations, native performance/accessibility, no background service or internet required for UI. Apps own business logic/data. Adopt new versions by rebuilding.
49. 0.x experimental, 1.0.0 first approved source release, SemVer patches/minors/majors. Playground first then review, token/component updates, tests, release, app adoption. Visual regression, every palette/device, accessibility, performance, data/security checks; document exceptions and version used. Native and physical-device gates remain outstanding.

## Acceptance status
Design approval is complete. Implementation coverage is split between canonical tokens/assets, functional reusable web primitives/patterns, native theme/primitive adapters and interactive playground examples. App integrations must implement and test provider/platform-dependent behaviours before release. No UI change alone authorises security/data change.
