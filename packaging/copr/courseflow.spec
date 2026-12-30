# SPDX-License-Identifier: MIT OR GPL-3.0-only
# Pin the exact approved Fedora 2.2.1 source, independent of Windows releases.
%global commit f6b199c8c4f80e0c8a2ee3c90bf9e8822f899fc4
Name: courseflow
Version: 2.2.1
Release: 1%{?dist}
BuildArch: noarch
Summary: CourseFlow by Avanish, local course player and study dashboard
License: GPL-3.0-only AND OFL-1.1 AND ISC AND MIT
URL: https://github.com/steve404x/courseflow
Source0: %{url}/archive/%{commit}.tar.gz
BuildRequires: python3, tar, gzip, nodejs, desktop-file-utils
AutoReqProv: no
Requires: python3 >= 3.11, python3-gobject, python3-cairo, gtk4 >= 4.12, libadwaita, adwaita-icon-theme, poppler-glib, librsvg2, webkitgtk6.0, fontconfig
Requires: gstreamer1, gstreamer1-plugin-gtk4, gstreamer1-plugins-base, gstreamer1-plugins-good, gstreamer1-plugins-bad-free, gstreamer1-plugin-libav, /usr/bin/ffprobe
Recommends: gstreamer1-plugin-openh264
Recommends: libX11

%description
Watch and organise local video lectures with timestamped notes, study goals,
a calendar, career tracks, and course completion based on watched intervals.

%prep
%setup -q -n courseflow-%{commit}

%build
# Pure Python application; no compiled build artifacts are needed.

%install
install -Dm755 src/courseflow %{buildroot}%{_bindir}/courseflow
for f in COURSEFLOW-GPL-3.0.txt COURSEFLOW-MIT.txt THIRD-PARTY-NOTICES.txt Feather-LICENSE.txt aui_tokens.json uds_panel.py Inter-LICENSE.txt aui-icon-LICENSE.txt learning.py plan.py cards.py look.py artwork.py insights.py appearance.py courseflow.py dashboard.py engine.py library.py model.py palette.py player.py study.py ui.py avanish.courseflow.Desktop.svg; do
 install -Dm644 src/$f %{buildroot}%{_datadir}/courseflow/$f
done
install -d %{buildroot}%{_datadir}/courseflow/uds
install -m644 src/uds/* %{buildroot}%{_datadir}/courseflow/uds/
install -d %{buildroot}%{_datadir}/courseflow/icons
install -m644 src/icons/*.svg %{buildroot}%{_datadir}/courseflow/icons/
install -Dm644 src/avanish.courseflow.Desktop.desktop %{buildroot}%{_datadir}/applications/avanish.courseflow.Desktop.desktop
install -Dm644 src/avanish.courseflow.Desktop.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/avanish.courseflow.Desktop.svg

%check
python3 -m unittest discover -s tests -v
python3 src/courseflow.py --version
desktop-file-validate %{buildroot}%{_datadir}/applications/avanish.courseflow.Desktop.desktop

%files
%license LICENSE LICENSE-MIT LICENSING.md src/COURSEFLOW-GPL-3.0.txt src/COURSEFLOW-MIT.txt src/THIRD-PARTY-NOTICES.txt src/Feather-LICENSE.txt src/aui-icon-LICENSE.txt src/uds/LICENSE.txt src/uds/Inter-LICENSE.txt
%doc README.md RELEASE-NOTES-2.2.1.md
%{_bindir}/courseflow
%{_datadir}/courseflow
%{_datadir}/applications/avanish.courseflow.Desktop.desktop
%{_datadir}/icons/hicolor/scalable/apps/avanish.courseflow.Desktop.svg

%changelog
* Wed Dec 30 2026 Avanish - 2.2.1-1
- Publish the approved Fedora UDS 2.4.2 maintenance release.
- Include the UDS WebKit host and official assets, with runtime dependencies.
- Build from the immutable GitHub source commit; retain Windows beta unchanged.

* Tue Dec 29 2026 Avanish - 2.1.3-3
- Build Fedora RPMs from the published source archive using COPR.
- Preserve the 2.1.3 application source and runtime dependencies.
