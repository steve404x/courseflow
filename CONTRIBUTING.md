# Contribute to CourseFlow

CourseFlow is built to help students learn from their own local video courses.
We welcome respectful bug reports, documentation, accessibility improvements,
translations, supported platform improvements and tests.

1. Search existing issues before opening a new one. Tell us your OS version,
   CourseFlow version, expected behavior, and reproducible steps.
2. Fork the project and create a branch. Keep changes focused.
3. Run `python3 -m unittest discover -s tests -v` (Node.js is used for palette
   reference tests). On Fedora, run `bash build-rpm.sh dist` after installing
   `rpm-build` and creating the `dist` directory.
4. Submit a pull request explaining your changes and tests. Include screenshots
   with demonstration data if the UI changes.
5. The maintainer reviews changes before merging. Do not include personal
   study databases, imported videos, course documents, passwords or tokens.

By submitting original contributions, you agree to offer them under the
project's MIT OR GPL-3.0-only dual-license terms. Retain any third-party
copyright and license notices. The distributed application is GPL v3.

Windows is experimental: testers are especially welcome. Include the setup
log only after removing personal paths and other identifying information.
