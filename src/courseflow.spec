%global __spec_install_post %{nil}
%global __os_install_post %{nil}
Name: courseflow
Version: 2.2.1
Release: 1
BuildArch: noarch
Summary: CourseFlow by Avanish, local course player and study dashboard
License: GPL-3.0-only AND OFL-1.1 AND ISC AND MIT
AutoReqProv: no
Requires: python3 >= 3.11, python3-gobject, python3-cairo, gtk4 >= 4.12, libadwaita, adwaita-icon-theme, poppler-glib, librsvg2, webkitgtk6.0, fontconfig
Requires: gstreamer1, gstreamer1-plugin-gtk4, gstreamer1-plugins-base, gstreamer1-plugins-good, gstreamer1-plugins-bad-free, gstreamer1-plugin-libav, /usr/bin/ffprobe
Recommends: gstreamer1-plugin-openh264
Recommends: libX11

%description
Watch and organise local video lectures with timestamped notes, study goals,
a calendar, career tracks, and course completion based on watched intervals.

%install
install -Dm755 %{_sourcedir}/courseflow %{buildroot}%{_bindir}/courseflow
for f in COURSEFLOW-GPL-3.0.txt COURSEFLOW-MIT.txt THIRD-PARTY-NOTICES.txt Feather-LICENSE.txt Inter-LICENSE.txt aui_tokens.json uds_panel.py aui-icon-LICENSE.txt learning.py plan.py cards.py look.py artwork.py insights.py appearance.py courseflow.py dashboard.py engine.py library.py model.py palette.py player.py study.py ui.py avanish.courseflow.Desktop.svg; do
 install -Dm644 %{_sourcedir}/$f %{buildroot}%{_datadir}/courseflow/$f
done
install -d %{buildroot}%{_datadir}/courseflow/uds
install -m644 %{_sourcedir}/uds/* %{buildroot}%{_datadir}/courseflow/uds/
install -d %{buildroot}%{_datadir}/courseflow/icons
install -m644 %{_sourcedir}/icons/*.svg %{buildroot}%{_datadir}/courseflow/icons/
install -Dm644 %{_sourcedir}/avanish.courseflow.Desktop.desktop %{buildroot}%{_datadir}/applications/avanish.courseflow.Desktop.desktop
install -Dm644 %{_sourcedir}/avanish.courseflow.Desktop.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/avanish.courseflow.Desktop.svg

%files
%{_bindir}/courseflow
%{_datadir}/courseflow
%{_datadir}/applications/avanish.courseflow.Desktop.desktop
%{_datadir}/icons/hicolor/scalable/apps/avanish.courseflow.Desktop.svg
