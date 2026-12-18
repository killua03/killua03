#!/usr/bin/env bash
# Pasang toolkit animasi stickman (lihat STICKMAN_REPOS.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/vendor"

# 1. Clone repo stickman (shallow)
for r in doorlessai/stickman-video-director i-amraj/free_stick_man_video_skill \
         atharv01h/Stickman-Studio white-shadow-hash/Stickmen \
         tahiep2012/Stickman-Video blixvip/stick; do
  d="$ROOT/vendor/${r#*/}"
  [ -d "$d" ] || git clone --depth 1 "https://github.com/$r.git" "$d"
done

# 2. Skill utama: install runtime + daftarkan ke Claude Code
SKILL="$ROOT/vendor/stickman-video-director/skills/directing-stickman-videos"
(cd "$SKILL" && npm install --no-fund --no-audit && node scripts/autopilot.mjs doctor)
mkdir -p "$HOME/.claude/skills"
ln -sfn "$SKILL" "$HOME/.claude/skills/directing-stickman-videos"

# 3. Library animasi JS (GSAP, anime.js, Remotion, Motion Canvas)
(cd "$ROOT/animation-lab" && npm install --no-fund --no-audit)

# 4. FFmpeg + Manim (butuh cairo/pango)
if command -v apt-get >/dev/null; then
  apt-get install -y ffmpeg libcairo2-dev libpango1.0-dev pkg-config || true
fi
if ! python3 -c "import manim" 2>/dev/null; then
  # srt (dependensi manim) kadang gagal build; fallback: pasang file murninya
  if ! pip install srt; then
    tmp="$(mktemp -d)"; pip download --no-deps --no-binary :all: srt -d "$tmp"
    tar xzf "$tmp"/srt-*.tar.gz -C "$tmp"
    sp="$(python3 -c "import sysconfig;print(sysconfig.get_paths()['purelib'])")"
    cp "$tmp"/srt-*/srt.py "$sp/"
    mkdir -p "$sp/srt-3.5.3.dist-info"
    printf 'Metadata-Version: 2.1\nName: srt\nVersion: 3.5.3\n' > "$sp/srt-3.5.3.dist-info/METADATA"
    : > "$sp/srt-3.5.3.dist-info/RECORD"
  fi
  pip install manim
fi
echo "✅ Selesai. Lihat STICKMAN_REPOS.md"
