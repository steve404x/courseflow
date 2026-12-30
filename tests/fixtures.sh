#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$1"
cd "$1"
mkdir -p 'sample/01 Educational Psychology/01 Learning and development' 'sample/02 Computer Science' 'sample/03 Statistics'
folder='sample/01 Educational Psychology/01 Learning and development'
ffmpeg -loglevel error -y -f lavfi -i 'testsrc2=size=640x360:rate=24:duration=8' -f lavfi -i 'sine=frequency=450:duration=8' -c:v libvpx -b:v 420k -deadline realtime -c:a libvorbis "$folder/01 First lecture.webm"
cp "$folder/01 First lecture.webm" 'sample/02 Computer Science/3 Number systems.webm'
cp "$folder/01 First lecture.webm" 'sample/03 Statistics/1 Introduction.webm'
cp "$folder/01 First lecture.webm" "$folder/10 Classical conditioning.webm"
h264=libopenh264
if ! ffmpeg -encoders 2>/dev/null | grep ' libopenh264 ' >/dev/null; then h264=libx264; fi
ffmpeg -loglevel error -y -f lavfi -i 'testsrc2=size=640x360:rate=24:duration=12' -f lavfi -i 'sine=frequency=850:duration=12' -c:v "$h264" -b:v 650k -c:a aac "$folder/02 Understanding development.mp4"
printf "1\n00:00:00,250 --> 00:00:02,500\nA quick introduction to the science of learning.\n\n2\n00:00:04,000 --> 00:00:06,800\nActive recall helps you practise.\n" > "$folder/01 First lecture.en.srt"
python3 - <<'PY'
import cairo
s=cairo.PDFSurface('sample/01 Educational Psychology/01 Learning and development/01 Study notes.pdf',400,460)
c=cairo.Context(s)
c.set_source_rgb(.06,.2,.48);c.set_font_size(22);c.move_to(35,55);c.show_text('Learning and development')
c.set_font_size(15);c.move_to(35,104);c.show_text('1. Observing change across the lifespan')
c.move_to(35,144);c.show_text('2. Recording changes in behaviour')
c.show_page();s.finish()
PY
