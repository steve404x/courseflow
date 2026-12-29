# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Installer check: fail before replacing the installed source if the runtime is incomplete."""
import sqlite3
from ui import Gtk, Gst, Adw, Poppler, Rsvg
assert (Gtk.get_major_version(),Gtk.get_minor_version()) >= (4,12), "GTK 4.12+ required"
Gst.init(None)
for element in ("playbin","gtk4paintablesink","scaletempo"):
    assert Gst.ElementFactory.find(element), f"Missing GStreamer element: {element}"
with sqlite3.connect(":memory:") as conn:
    assert conn.execute("select 1").fetchone() == (1,)
print("GTK, PDF, GStreamer and SQLite dependencies available")
