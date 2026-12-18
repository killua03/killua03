# 20 Repo GitHub Gratis untuk Animasi Stickman

Daftar dari tweet, dengan URL lengkap yang sudah dicek lewat GitHub search.
Kolom **Status** menunjukkan apa yang sudah dipasang oleh `setup.sh`.

## Pembuatan Stickman & Video dengan AI

| # | Repo | Fungsi | Status |
|---|------|--------|--------|
| 1 | [doorlessai/stickman-video-director](https://github.com/doorlessai/stickman-video-director) | Skill Claude Code: naskah → video stickman (20+ gaya, voiceover, caption, SFX). ★12k | ✅ dipasang sebagai skill `directing-stickman-videos` |
| 2 | [i-amraj/free_stick_man_video_skill](https://github.com/i-amraj/free_stick_man_video_skill) | Kumpulan skill: rig FK, ~35 prop SVG, background prosedural, GSAP | 📦 di-clone (referensi) |
| 3 | [atharv01h/Stickman-Studio](https://github.com/atharv01h/Stickman-Studio) | Studio AI offline untuk reels stickman dari teks | 📦 di-clone |
| 4 | `krishnagoswami…/…` | URL terpotong di tweet, belum ketemu | ❓ |
| 5 | [white-shadow-hash/Stickmen](https://github.com/white-shadow-hash/Stickmen) | Engine animasi stickman prosedural + Ollama + render OpenCV | 📦 di-clone |
| 6 | [tahiep2012/Stickman-Video](https://github.com/tahiep2012/Stickman-Video) | Proyek video stickman | 📦 di-clone |
| 7 | `XQMecho/huocai…` | URL terpotong di tweet, belum ketemu (huocai = 火柴人 "stickman") | ❓ |

## Alat Animasi Stickman

| # | Repo | Fungsi | Status |
|---|------|--------|--------|
| 8 | [blixvip/stick](https://github.com/blixvip/stick) | Software animasi stick figure (Win/Linux/web), ekspor MP4/GIF | 📦 di-clone |
| 9 | [filippocalippo/StykAnimate-App](https://github.com/filippocalippo/StykAnimate-App) | Aplikasi animasi stick figure, buka file Pivot/Stick Nodes | 🖥️ aplikasi desktop, link saja |
| 10 | [MvRicciutelli/SAM-Stickman-Animation-Maker](https://github.com/MvRicciutelli/SAM-Stickman-Animation-Maker) | Stickman Animation Maker (Windows) | 🖥️ Windows, link saja |

## Gerak & Animasi

| # | Repo | Fungsi | Status |
|---|------|--------|--------|
| 11 | [motion-canvas/motion-canvas](https://github.com/motion-canvas/motion-canvas) | Animasi explainer berbasis kode (TS) | ✅ npm `@motion-canvas/core`, `@motion-canvas/2d` |
| 12 | [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | Video dari React → MP4 | ✅ npm `remotion`, `@remotion/cli`, `@remotion/renderer` |
| 13 | [greensock/GSAP](https://github.com/greensock/GSAP) | Library animasi JS | ✅ npm `gsap` |
| 14 | [juliangarnier/anime](https://github.com/juliangarnier/anime) | anime.js | ✅ npm `animejs` |
| 15 | [ManimCommunity/manim](https://github.com/ManimCommunity/manim) | Animasi gaya matematika/diagram (Python) | ✅ pip `manim` |

## Animasi 2D (aplikasi desktop GUI)

| # | Repo | Status |
|---|------|--------|
| 16 | [pencil2d/pencil](https://github.com/pencil2d/pencil) | 🖥️ install di komputer sendiri |
| 17 | [opentoonz/opentoonz](https://github.com/opentoonz/opentoonz) | 🖥️ install di komputer sendiri |
| 18 | [synfig/synfig](https://github.com/synfig/synfig) | 🖥️ install di komputer sendiri |

## Produksi Video

| # | Repo | Status |
|---|------|--------|
| 19 | `MvRicciutelli/…` | URL terpotong; kemungkinan repo yang sama dengan #10 |
| 20 | [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) | ✅ sudah ada (`ffmpeg`, `ffprobe`) |

## Cara pakai

```bash
./setup.sh                    # clone + install semuanya (di sesi/mesin baru)
```

Lalu minta Claude, misalnya: *"Buat video stickman 30 detik 9:16 gaya whiteboard tentang …"*.
Skill `directing-stickman-videos` akan dipakai otomatis.

Folder `vendor/` (±3 GB hasil clone) tidak di-commit; `setup.sh` membuatnya ulang.
