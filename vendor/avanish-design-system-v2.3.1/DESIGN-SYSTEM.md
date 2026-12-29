# Avanish Unified Design · 2.3.1

This revision combines Flow's floating navigation and clear page hierarchy, Attendance's softened card elevation and translucent borders, and Notebook's milky checklist finish. These are references from the user's own applications. The design has six unchanged palette records: Ice Blue, Snow White, Sage Green, Autumn, Sky Blue and Lavender. All support light, dark and system mode. Android and Fedora ship identical shared browser assets.

## Material and appearance

- Colour: the light gradient begins with a richer theme colour and fades into a softly tinted base; dark mode begins deep and moves toward the theme's darker atmospheric colours. No images. The colour intensity slider changes interpolation toward a neutral palette without changing the six palette records.
- Glass: 0–100% adjusts both the translucent fill and true backdrop blur, 0–12 CSS px for top-level cards and 0–14 CSS px for floating navigation/chrome. Nested panels do not stack filters. At maximum glass, cards transmit more of their surroundings; controls retain a more readable fill.
- Reflection: 0–100% changes only the gentle top-to-bottom white film. No streaks, mirror effect, refraction approximation, inset border or simulated glare.
- Shadow: 0–100% changes the opacity of the outer, soft theme-toned elevation. No rectangular layer or repeated bottom rim.
- Single 1 CSS px rim: translucent white in light mode and theme-coloured translucent rim in dark mode. Selection uses a single stronger accent outline. Selected rows are tinted, not elevated.
- Dialogues, notifications, dropdowns and menus have opaque tinted cores even at maximum glass. The glass preview uses a set of lines behind the sample so the blur is visible.
- Foreground tokens for muted text and accent text adapt for contrast against the computed theme atmosphere and surface bases. The base palette colour values and solid primary buttons stay unchanged.

## Geometry and interaction

| Token | Value |
|---|---|
| Control radius | 9 CSS px |
| Surface radius | 10 CSS px |
| Card radius | 11 CSS px |
| Application chrome radius | 14 CSS px |
| Dialog radius | 15 CSS px |
| Spacing | 4, 8, 12, 16, 24, 32 CSS px |
| Card gap | 8 CSS px |
| Primary buttons | 44 CSS px minimum height |

Mobile has five bottom-dock routes with icon and text labels, active-state tint and crisp outline, accessible current-page state, and safe-area spacing. Categories and extended component navigation remain in the drawer. Desktop has compact sidebar navigation, shared palette top header, and an app-level themed native GTK titlebar. The external Android status/navigation bars remain controlled by the existing host; these are not the shared dock or header. No physical phone or Fedora WebKitGTK rendering was available for verification.

The existing 123 component and pattern demos remain. The inventory and known implementation scope are documented in SPECIFICATION.md and COMPONENT-COVERAGE.md. Preserve native semantics, accessible names and keyboard equivalents; maintain reduced-motion support. Use the ui modules and shared tokens for future application designs, not the demo data.

## Overlay material — v2.3.1

All sample overlay families now use the same opaque theme-derived vertical/diagonal coating, one crisp rim, and outside elevation. The backdrop uses a theme-tinted scrim and the adjustable glass blur, not a transparent dialog. Both shared overlay hosts use a consistent heading and close action, independently scrollable content, and compact action rows. Center dialogs, alerts, confirmations, anchored dropdowns, search, floating sheets, side drawers, menu popovers, and notifications have type-specific layouts. Menus can flip upward near the viewport edge and expand inside a scrolling dialog, avoiding clipped dropdown options. Nested dialogs retain focus and make the parent temporarily inert; only the frontmost scrim blurs the background. Reduced motion disables decorative transitions. Date and time pickers keep their existing semantics, including the hour/minute sliders.
