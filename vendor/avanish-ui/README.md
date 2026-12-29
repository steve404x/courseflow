# @avanish_ui — 1.0.0
Approved-design implementation kit for Avanish's Fedora, Android and web ecosystem. Package name @avanish/ui is an npm-compatible spelling; @avanish_ui is the product name. This is a local source release, not an npm publication.

## Start
1. Open playground/Avanish-UI-Playground-1.0.0.html directly in a modern browser. No internet, installation or server is needed. It retains 154 named previews/variants, seven theme families and locally embedded document font samples.
2. tokens/design.json and icons/registry.json are the authoritative, approved values. All 49 decisions are specified in docs/DESIGN-STANDARD.md.
3. For the web module example, from the extracted package run: python3 -m http.server 8080 --bind 127.0.0.1. Open http://127.0.0.1:8080/web/example.html. Native WebView/WebKit integrations can bundle the same assets locally, subject to their module loading/origin configuration.
4. See docs/INTEGRATION.md before adopting the library in a real application.

## Contents
- 7 theme families / 14 exact palettes, semantic status pairs, size, motion, accessibility and performance defaults.
- 56 approved semantic names, 186 source glyphs (172 from the local Lucide 0.468.0 catalogue plus 14 supplementary local outline glyphs), SVG and Android VectorDrawable resources; light/dark/monochrome launcher artwork and adaptive icon resources.
- 14 bundled font families: **13 of the 14 approved families plus DM Mono as temporary technical fallback**. JetBrains Mono was not available. Only Manrope 400/700 font files were available; 500/600 specifications remain in the token file, but fallback weight selection is approximate. Licences are included with every font family and Lucide.
- Framework-independent web primitives and advanced patterns, appearance preferences with system/scheduled mode, safe contrast, local settings import/export, examples.
- GTK stylesheet generator and icon resolver; Java/XML Android library source with primitives, vector resources, font assets and horizontal navigation. The full component lab is also available through locally bundled WebView/WebKit.
- Standalone playground retains previous preview functionality and adds final approved theme tokens, default pair, document fonts, density and performance options.

## Build and test
    python3 scripts/build.py
    python3 scripts/vectors.py
    node tests/core.mjs
    python3 tests/assets.py
    node tests/playground-regression.cjs
Run from the extracted package root. Generators use bundled assets, no network. Native app builds require host Android Gradle Plugin/SDK or GTK/PyGObject runtime. A full native AAR/production app build is not included because the Android SDK jar and browser executables are missing in this workspace.

## Scope and limitations
This is the first source release of the approved design system, not a verified final native rollout. The web API covers core reusable controls and advanced patterns; the playground demonstrates more complex components and application screens. Not every preview is a native production component. Native GTK and Android adapters provide theme resources and reusable primitives, not full widget parity. Native glass uses solid fallbacks; native backdrop blur and platform accessibility require host integration/testing. Authentication, database sync, encryption, reminders, real background transfers, system tray, device pairing, and updates remain host responsibilities. None of those services or existing apps were modified. No visual browser, physical device, CPU/battery benchmark or native build tests were possible here. Mocked browser regression, module logic, palette contrast on solid surfaces, resource parsing and generated GTK palette tests passed. Actual contrast across composites, keyboard/screen-reader, touch and performance QA remain required.

## Licensing
Bundled third-party fonts use SIL Open Font License; glyph catalogue includes Lucide/Feather licence. See per-family OFL files and icons/Lucide-LICENSE.txt. The user's application/source remains their own; no external publication.
