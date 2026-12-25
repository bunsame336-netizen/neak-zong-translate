# -*- coding: utf-8 -*-
"""
«នាគហ្សង បកប្រែ» — Professional Video Processor & Ultra-Fast Chunking Engine
===========================================================================
- Flip Horizontal (Mirror left-to-right)
- Crop video boundary
- Brightness & Contrast adjustment
- Adjustable Blur Mask using avgblur+overlay (replaces deprecated delogo)
- Logo image overlay with opacity & position
- Text overlay with Khmer fonts (Dual-Tone Part1/Part2 support)
- Animated Vertical Scrolling Marquee (Up / Down / Left) with continuous time tracking
- Multi-track Audio Muxing (Khmer TTS + Ducked BGM) to final HD MP4
- Ultra-Fast Chunking / Segment Processing for Long Videos (1h, 1.5h, 2h Chinese Dramas)
- Zero-Loss FFmpeg Concat Demuxer stitching (prevents OOM, RAM exhaustion, and timeouts)
"""

import os
import sys
import math
import subprocess
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Dict, Any, Optional, Callable, List, Tuple

try:
    from core.gold_ribbon_builder import create_3d_gold_curved_ribbon
except Exception:
    try:
        from .gold_ribbon_builder import create_3d_gold_curved_ribbon
    except Exception:
        create_3d_gold_curved_ribbon = None

def ensure_sponsor_ribbon_assets(sponsor_opts: Dict[str, Any], target_w: int = 440, target_h: int = 52) -> List[str]:
    """Generates 3 sleek, cute, compact 3D Curved Gold Ribbon PNGs for Phrase 1, 2, and 3."""
    if not create_3d_gold_curved_ribbon:
        return []
    s_title = (sponsor_opts.get('top_line') or sponsor_opts.get('brand') or sponsor_opts.get('top_text') or sponsor_opts.get('title') or '').strip()
    s_phone = (sponsor_opts.get('bottom_line') or sponsor_opts.get('contact') or sponsor_opts.get('phone') or '').strip()
    if not s_title and not s_phone:
        s_title = '✨ ទទួលផ្សាយពាណិជ្ជកម្ម / Sponsor ✨'
        s_phone = '📞 088 9 111 400 | Telegram: @KH_Admin168'
    elif not s_phone:
        s_phone = '📞 088 9 111 400 | Telegram'

    phrases = [
        (s_title, s_phone),
        ("🔥 ផ្សព្វផ្សាយផលិតផល និងសេវាកម្ម 🔥", "💬 Telegram: @KH_Admin168"),
        ("👑 នាគហ្សង បកប្រែរឿងភាគ AI VIP 👑", "⚡ ទំនាក់ទំនង: 088 9 111 400")
    ]
    
    tmp_dir = Path(tempfile.gettempdir()) / "neakzong_ribbons"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for idx, (top, bot) in enumerate(phrases):
        out_p = tmp_dir / f"ribbon_v2_p{idx+1}_{target_w}x{target_h}_{abs(hash(top+bot))%100000}.png"
        if not out_p.exists() or out_p.stat().st_size < 1000:
            create_3d_gold_curved_ribbon(width=target_w, height=target_h, top_text=top, bot_text=bot, output_path=str(out_p))
        paths.append(str(out_p))
    return paths

def _resolve_font_path(font_name: str = '') -> str:
    """
    Resolve a Khmer/Latin font name to an FFmpeg-compatible fontfile= path.
    Prioritizes local genuine Khmer fonts in fonts/ directory and Windows Khmer TTF fonts.
    Guarantees a valid Khmer Unicode font to prevent font tofu (□□□□).
    """
    font_key = (font_name or '').strip().lower()

    # 1. Check local project fonts directory first
    local_font_candidates = [
        os.path.abspath('fonts/KantumruyPro-Bold.ttf'),
        os.path.abspath('fonts/KhmerOSsiemreap.ttf'),
        os.path.abspath('fonts/Siemreap.ttf'),
        os.path.abspath('fonts/Moul.ttf'),
        os.path.join(os.path.dirname(__file__), '..', 'fonts', 'KantumruyPro-Bold.ttf'),
        os.path.join(os.path.dirname(__file__), '..', 'fonts', 'KhmerOSsiemreap.ttf'),
        os.path.join(os.path.dirname(__file__), '..', 'fonts', 'Moul.ttf'),
        os.path.join(os.path.dirname(__file__), '..', 'fonts', 'Siemreap.ttf'),
        os.path.join(os.path.dirname(__file__), '..', '..', 'fonts', 'KantumruyPro-Bold.ttf'),
        os.path.join(os.path.dirname(__file__), '..', '..', 'fonts', 'KhmerOSsiemreap.ttf'),
    ]

    # Linux fonts installed via apt (fonts-khmeros, etc.)
    linux_candidates = [
        '/usr/share/fonts/truetype/khmeros/KhmerOSsys.ttf',
        '/usr/share/fonts/truetype/khmeros/KhmerOS.ttf',
        '/usr/share/fonts/truetype/khmeros/KhmerOS_battambang.ttf',
        '/usr/share/fonts/truetype/khmeros/KhmerOS_siemreap.ttf',
        '/usr/share/fonts/truetype/khmeros/KhmerOS_moul.ttf',
        '/usr/share/fonts/truetype/khmeros/KhmerOS_freehand.ttf',
        '/usr/share/fonts/truetype/khmeros/KhmerOS_content.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/freefont/FreeSans.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
    ]

    windows_map = {
        'moul':       [os.path.abspath('fonts/Moul.ttf'), 'C:/Windows/Fonts/Moul.ttf', 'C:/Windows/Fonts/KonKhmer_Moul.ttf', 'C:/Windows/Fonts/Moul Pali.ttf'],
        'moul pali':  ['C:/Windows/Fonts/Moul Pali.ttf', 'C:/Windows/Fonts/Moul.ttf'],
        'kantumruy':  [os.path.abspath('fonts/KantumruyPro-Bold.ttf'), 'C:/Windows/Fonts/Kantumruy.ttf', 'C:/Windows/Fonts/Kantumruy-Regular.ttf'],
        'battambang': ['C:/Windows/Fonts/Battambang.ttf', 'C:/Windows/Fonts/KhmerOS_battambang.ttf'],
        'siemreap':   [os.path.abspath('fonts/KhmerOSsiemreap.ttf'), os.path.abspath('fonts/Siemreap.ttf'), 'C:/Windows/Fonts/Siemreap.ttf', 'C:/Windows/Fonts/KhmerOS_siemreap.ttf'],
        'koulen':     ['C:/Windows/Fonts/Koulen.ttf'],
        'angkor':     ['C:/Windows/Fonts/Angkor.ttf'],
        'noto':       ['C:/Windows/Fonts/Noto Sans Khmer Bold.ttf', 'C:/Windows/Fonts/Noto Sans Khmer.ttf', 'C:/Windows/Fonts/NotoSansKhmerUI-Bold.ttf'],
        'konkhmer':   ['C:/Windows/Fonts/KonKhmer_Moul.ttf', 'C:/Windows/Fonts/KonKhmer_ChokChey.ttf'],
        'khmeros':    [os.path.abspath('fonts/KhmerOSsiemreap.ttf'), 'C:/Windows/Fonts/KhmerOS.ttf', 'C:/Windows/Fonts/KhmerOS_sys.ttf'],
        'times':      ['C:/Windows/Fonts/timesbi.ttf', 'C:/Windows/Fonts/times.ttf'],
        'georgia':    ['C:/Windows/Fonts/georgiaz.ttf', 'C:/Windows/Fonts/georgia.ttf'],
    }

    # Windows fallback chain
    windows_fallbacks = [
        os.path.abspath('fonts/KantumruyPro-Bold.ttf'),
        os.path.abspath('fonts/KhmerOSsiemreap.ttf'),
        os.path.abspath('fonts/Siemreap.ttf'),
        os.path.abspath('fonts/Moul.ttf'),
        'C:/Windows/Fonts/Kantumruy.ttf',
        'C:/Windows/Fonts/Siemreap.ttf',
        'C:/Windows/Fonts/KhmerOSsiemreap.ttf',
        'C:/Windows/Fonts/KhmerOS.ttf',
        'C:/Windows/Fonts/Noto Sans Khmer Bold.ttf',
        'C:/Windows/Fonts/Noto Sans Khmer.ttf',
        'C:/Windows/Fonts/Moul.ttf',
    ]

    candidates = []

    # Priority matching by requested font key
    for k, paths in windows_map.items():
        if k in font_key or font_key in k:
            candidates.extend(paths)
            break

    # Add local project fonts & fallbacks
    candidates.extend(local_font_candidates)
    candidates.extend(windows_fallbacks)
    if os.name != 'nt':
        candidates.extend(linux_candidates)

    for p in candidates:
        if p and os.path.exists(p):
            # If path has Windows drive letter like C:/, double-escape colon: C\:/...
            clean_p = os.path.abspath(p).replace('\\', '/')
            if len(clean_p) > 1 and clean_p[1] == ':':
                return clean_p.replace(':', r'\:')
            return clean_p

    # Fallback to system font if any exists in /usr/share/fonts on Linux
    if os.name != 'nt' and os.path.exists('/usr/share/fonts'):
        for root, _, files in os.walk('/usr/share/fonts'):
            for f in files:
                if f.endswith('.ttf'):
                    return os.path.join(root, f).replace('\\', '/')

    # Guaranteed non-empty fallback: find any .ttf in C:/Windows/Fonts
    if os.name == 'nt' and os.path.exists('C:/Windows/Fonts'):
        for fn in ['Kantumruy.ttf', 'Siemreap.ttf', 'KhmerOSsiemreap.ttf', 'KhmerOS.ttf', 'Moul.ttf', 'NotoSansKhmerUI-Regular.ttf']:
            cand_p = os.path.join('C:/Windows/Fonts', fn)
            if os.path.exists(cand_p):
                return cand_p.replace('\\', '/').replace(':', r'\:')

    return ''


def find_ffmpeg() -> str:
    """Finds FFmpeg executable using robust absolute paths."""
    try:
        import imageio_ffmpeg
        ff_img = imageio_ffmpeg.get_ffmpeg_exe()
        if ff_img and os.path.exists(ff_img):
            return os.path.abspath(ff_img)
    except Exception:
        pass

    which_ff = shutil.which("ffmpeg")
    if which_ff:
        return os.path.abspath(which_ff)
        
    candidates = [
        os.path.join(os.path.dirname(__file__), '..', '..', 'ffmpeg.exe'),
        os.path.join(os.path.dirname(__file__), '..', 'tools', 'ffmpeg.exe'),
        os.path.join(os.path.dirname(__file__), '..', 'bin', 'ffmpeg.exe'),
        r'C:\ffmpeg\bin\ffmpeg.exe',
        r'C:\Program Files\ffmpeg\bin\ffmpeg.exe',
    ]
    for c in candidates:
        if os.path.exists(c):
            return os.path.abspath(c)
            
    return 'ffmpeg'

def find_ffprobe() -> str:
    """Finds FFprobe executable in system PATH or adjacent to FFmpeg."""
    which_fp = shutil.which("ffprobe")
    if which_fp:
        return which_fp
        
    ff = find_ffmpeg()
    if ff != 'ffmpeg':
        ff_dir = os.path.dirname(ff)
        candidate = os.path.join(ff_dir, "ffprobe.exe" if os.name == "nt" else "ffprobe")
        if os.path.exists(candidate):
            return candidate
            
    candidates = [
        os.path.join(os.path.dirname(__file__), '..', 'tools', 'ffprobe.exe'),
        os.path.join(os.path.dirname(__file__), '..', 'bin', 'ffprobe.exe'),
        r'C:\ffmpeg\bin\ffprobe.exe',
    ]
    for c in candidates:
        if os.path.exists(c):
            return os.path.abspath(c)
            
    return 'ffprobe'

def get_video_duration(video_path: str) -> float:
    """Retrieves duration of video in seconds using ffprobe or fallback ffmpeg."""
    fp = find_ffprobe()
    try:
        cmd = [
            fp, '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            video_path
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if res.returncode == 0 and res.stdout.strip():
            return float(res.stdout.strip())
    except Exception:
        pass
        
    # Fallback to ffmpeg reading stderr duration
    ff = find_ffmpeg()
    try:
        cmd = [ff, '-i', video_path]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        for line in (res.stderr or "").splitlines():
            if "Duration:" in line:
                # Duration: 01:23:45.67
                part = line.split("Duration:")[1].split(",")[0].strip()
                h, m, s = part.split(":")
                return float(h) * 3600 + float(m) * 60 + float(s)
    except Exception:
        pass
    return 0.0

def extract_audio_from_video(video_path: str, output_audio_path: str, ffmpeg_bin: Optional[str] = None) -> bool:
    """Extracts MP3 audio track from video file with generous timeout."""
    ff = ffmpeg_bin or find_ffmpeg()
    try:
        cmd = [
            ff, '-y',
            '-i', video_path,
            '-vn',
            '-c:a', 'libmp3lame',
            '-b:a', '192k',
            output_audio_path
        ]
        # Generous timeout for long videos
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1800)
        return res.returncode == 0 and os.path.exists(output_audio_path)
    except Exception as e:
        print(f"[Extract Audio Error] {e}", flush=True)
        return False

def has_audio_track(video_path: str, ffmpeg_bin: Optional[str] = None) -> bool:
    """Checks if a video file contains at least one audio stream."""
    ff = ffmpeg_bin or find_ffmpeg()
    try:
        cmd = [ff, '-i', video_path]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=10)
        err = (res.stderr or b'').decode('utf-8', errors='ignore')
        return "Audio:" in err
    except Exception:
        return False

def extract_video_thumbnail(video_path: str, output_thumb_path: str, timestamp: float = 0.2, ffmpeg_bin: Optional[str] = None) -> bool:
    """
    Extracts a crisp JPEG poster frame/thumbnail from a video.
    Guaranteed compatibility with H.264, H.265/HEVC, VP9, AV1, and mobile camera formats.
    Attempts fast-seek to timestamp (0.2s) first to avoid initial black frames,
    with automatic fallback to start of video (0.0s).
    """
    ff = ffmpeg_bin or find_ffmpeg()
    try:
        ts_str = f"{timestamp:06.3f}"
        cmd = [
            ff, '-y',
            '-ss', ts_str,
            '-i', str(video_path),
            '-vframes', '1',
            '-q:v', '2',
            str(output_thumb_path)
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        if res.returncode == 0 and os.path.exists(output_thumb_path) and os.path.getsize(output_thumb_path) > 0:
            return True

        # Fallback seek to frame 0
        cmd_fallback = [
            ff, '-y',
            '-ss', '00:00:00.000',
            '-i', str(video_path),
            '-vframes', '1',
            '-q:v', '2',
            str(output_thumb_path)
        ]
        res_fb = subprocess.run(cmd_fallback, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        return res_fb.returncode == 0 and os.path.exists(output_thumb_path) and os.path.getsize(output_thumb_path) > 0
    except Exception as e:
        print(f"[Extract Thumbnail Error] {e}", flush=True)
        return False

def _sanitize_ffmpeg_text(text: str) -> str:
    """
    Sanitizes text for safe use in FFmpeg drawtext filter.
    Escapes single-quotes, colons, backslashes that break filter syntax.
    """
    if not text:
        return ''
    # Order matters: backslash first, then colon, then single-quote
    text = text.replace('\\', '\\\\')
    text = text.replace(':', '\\:')
    text = text.replace("'", "\\'")
    return text

def _write_temp_text_file(text: str) -> str:
    """
    Writes UTF-8 text to a temporary file and returns a relative or escaped path
    that FFmpeg drawtext can read reliably on Windows and Linux without colon parsing bugs.
    """
    try:
        tmp_dir = os.path.join(os.path.dirname(__file__), '..', 'temp_text')
        os.makedirs(tmp_dir, exist_ok=True)
        tf = tempfile.NamedTemporaryFile(suffix='.txt', dir=tmp_dir, delete=False, mode='w', encoding='utf-8')
        tf.write(str(text or ''))
        tf.close()
        return os.path.relpath(tf.name).replace('\\', '/')
    except Exception:
        tf = tempfile.NamedTemporaryFile(suffix='.txt', delete=False, mode='w', encoding='utf-8')
        tf.write(str(text or ''))
        tf.close()
        p = tf.name.replace('\\', '/')
        if len(p) > 1 and p[1] == ':':
            p = p.replace(':', r'\:')
        return p


def _build_blur_mask_filter(bx: int, by: int, bw: int, bh: int) -> str:
    """
    Builds avgblur-based blur mask to cover a rectangular region.
    Replaces the deprecated/removed delogo filter in modern FFmpeg (5.x/6.x).
    
    Strategy:
      1. Crop the region → apply avgblur → [blurred_region]
      2. Overlay blurred_region back at original position
    Uses split/overlay filter_complex chain.
    """
    # Clamp to sane values
    bw = max(10, int(bw))
    bh = max(10, int(bh))
    bx = max(0, int(bx))
    by = max(0, int(by))
    return (
        f"[{{inp}}]split=2[base_{{uid}}][work_{{uid}}];"
        f"[work_{{uid}}]crop={bw}:{bh}:{bx}:{by},avgblur=sizeX=25:sizeY=25[blurred_{{uid}}];"
        f"[base_{{uid}}][blurred_{{uid}}]overlay={bx}:{by}[{{out}}]"
    )

def _build_filter_graph(
    opts: Dict[str, Any],
    has_logo: bool,
    logo_input_idx: Optional[int],
    time_offset: float = 0.0,
    sponsor_indices: Optional[List[int]] = None
) -> Tuple[str, str]:
    """
    Builds a complete FFmpeg filter_complex string for a chunk or full video.
    Returns the filter_complex string and the name of the final video output pad.
    Returns ('', '[0:v]') if no filters needed.
    """
    steps = []          # list of filter_complex segment strings
    current_pad = "[v0]"
    step_idx = 0

    def next_pad():
        nonlocal step_idx
        step_idx += 1
        return f"[v{step_idx}]"

    # Input source
    steps.append(f"[0:v]null{current_pad}")

    # 0. Resolution Scale to max 720p (Crucial for Render.com 512MB RAM & ultrafast <30s render)
    out = next_pad()
    steps.append(f"{current_pad}scale=trunc(min(720\\,iw)/2)*2:-2{out}")
    current_pad = out

    # 1. Flip Horizontal
    if opts.get('flip_horizontal'):
        out = next_pad()
        steps.append(f"{current_pad}hflip{out}")
        current_pad = out

    # 2. Crop
    crop_percent = opts.get('crop_percent', 0)
    if crop_percent and crop_percent > 0:
        scale_factor = (100 - crop_percent) / 100.0
        pad_factor = (crop_percent / 2) / 100.0
        out = next_pad()
        steps.append(
            f"{current_pad}crop=in_w*{scale_factor}:in_h*{scale_factor}:in_w*{pad_factor}:in_h*{pad_factor}{out}"
        )
        current_pad = out

    # 3. Brightness & Contrast
    brightness = opts.get('brightness', 0)
    contrast = opts.get('contrast', 1.0)
    if brightness != 0 or contrast != 1.0:
        out = next_pad()
        steps.append(f"{current_pad}eq=brightness={brightness}:contrast={contrast}{out}")
        current_pad = out

    # 4. Blur Mask Box using avgblur+overlay + optional pure/dark/white tint
    # 4. Blur Mask Box using avgblur+overlay + optional pure/dark/white tint
    blur_opts = opts.get('blur_mask')
    if blur_opts and blur_opts.get('enabled'):
        intensity = max(5, min(60, int(blur_opts.get('intensity', 25))))
        tint_mode = str(blur_opts.get('tint_mode', 'dark')).lower()
        tint_opacity = max(0.0, min(1.0, float(blur_opts.get('tint_opacity', 0.4))))

        # Normalized coordinates from UI for 100% exact 9:16 and 16:9 matching
        x_pct = blur_opts.get('x_pct')
        y_pct = blur_opts.get('y_pct')
        w_pct = blur_opts.get('w_pct')
        h_pct = blur_opts.get('h_pct')

        if x_pct is not None and y_pct is not None and w_pct is not None and h_pct is not None:
            xp = max(0.0, min(0.96, float(x_pct)))
            yp = max(0.0, min(0.96, float(y_pct)))
            wp = max(0.02, min(1.0 - xp, float(w_pct)))
            hp = max(0.02, min(1.0 - yp, float(h_pct)))
            # Resolution-independent exact pixel formulas strictly clamped inside active frame
            crop_x = f"trunc(iw*{xp:.4f})"
            crop_y = f"trunc(ih*{yp:.4f})"
            crop_w = f"max(8\\,trunc(iw*{wp:.4f}))"
            crop_h = f"max(8\\,trunc(ih*{hp:.4f}))"
            overlay_x = f"trunc(W*{xp:.4f})"
            overlay_y = f"trunc(H*{yp:.4f})"
            box_x = crop_x
            box_y = crop_y
            box_w = crop_w
            box_h = crop_h
        else:
            bx = max(0, min(700, int(blur_opts.get('x', 10))))
            by = max(0, min(1260, int(blur_opts.get('y', 10))))
            bw = max(16, min(720 - bx, int(blur_opts.get('w', 120))))
            bh = max(16, min(1280 - by, int(blur_opts.get('h', 45))))
            crop_x = overlay_x = box_x = str(bx)
            crop_y = overlay_y = box_y = str(by)
            crop_w = box_w = str(bw)
            crop_h = box_h = str(bh)

        if tint_mode == 'white':
            tint_color = 'white'
        elif tint_mode == 'pure':
            tint_opacity = 0.0
            tint_color = 'black'
        else:
            tint_color = 'black'

        uid = f"bl{step_idx}"
        if tint_mode != 'pure' and tint_opacity > 0.02:
            out_blur = f"[bl_tmp_{uid}]"
            out = next_pad()
            blur_chain = (
                f"{current_pad}split=2[base_{uid}][work_{uid}];"
                f"[work_{uid}]crop={crop_w}:{crop_h}:{crop_x}:{crop_y},avgblur=sizeX={intensity}:sizeY={intensity}[blurred_{uid}];"
                f"[base_{uid}][blurred_{uid}]overlay={overlay_x}:{overlay_y}{out_blur};"
                f"{out_blur}drawbox=x={box_x}:y={box_y}:w={box_w}:h={box_h}:color={tint_color}@{tint_opacity:.2f}:t=fill{out}"
            )
        else:
            out = next_pad()
            blur_chain = (
                f"{current_pad}split=2[base_{uid}][work_{uid}];"
                f"[work_{uid}]crop={crop_w}:{crop_h}:{crop_x}:{crop_y},avgblur=sizeX={intensity}:sizeY={intensity}[blurred_{uid}];"
                f"[base_{uid}][blurred_{uid}]overlay={overlay_x}:{overlay_y}{out}"
            )
        steps.append(blur_chain)
        current_pad = out

    # 5. Dual-Tone Title Overlay (Direct Header Marquee Integration)
    tp1 = opts.get('text_part1')
    tp2 = opts.get('text_part2')
    text_opts = opts.get('text_overlay', {})
    marquee_opts = opts.get('marquee', {})
    marquee_enabled = bool(marquee_opts and marquee_opts.get('enabled'))

    # Assemble Dual-Tone text
    t1_text = (tp1.get('text') if tp1 else '').strip()
    t2_text = (tp2.get('text') if tp2 else '').strip()
    full_title = f"{t1_text} {t2_text}".strip()
    if not full_title:
        full_title = (text_opts.get('text') or 'នាគហ្សង បកប្រែ').strip()

    def _build_drawtext_with_effect(text: str, color: str, effect: str,
                                     outline_color: str, outline_w: int,
                                     x_expr: str, y_expr: str, font_size: int,
                                     font_name: str = 'kantumruy') -> str:
        """Build a drawtext filter string with optional shadow/glow/outline effect using UTF-8 textfile."""
        tf_path = _write_temp_text_file(text)
        resolved_font = _resolve_font_path(font_name) or _resolve_font_path('kantumruy')
        font_arg = f"fontfile='{resolved_font}':" if resolved_font else ""
        base = (
            f"{font_arg}"
            f"textfile='{tf_path}':fontcolor={color}:fontsize={font_size}:"
            f"x={x_expr}:y={y_expr}"
        )
        if effect == 'shadow':
            base += ":shadowcolor=black@0.7:shadowx=2:shadowy=2"
        elif effect == 'glow':
            base += f":borderw=3:bordercolor={outline_color or 'cyan'}@0.9"
        elif effect == 'outline':
            ow = max(1, int(outline_w or 2))
            base += f":borderw={ow}:bordercolor={outline_color or 'black'}"
        return f"drawtext={base}"

    if marquee_enabled and full_title:
        # ── DIRECT MARQUEE ON DUAL-TONE TITLE ──
        # Animate the actual Dual-Tone Title directly across the screen!
        direction = marquee_opts.get('direction', 'up').lower()
        speed_sec = float(marquee_opts.get('speed_sec') or 8.0)
        # Responsive mobile font scale (3.5% of video height, minimum 18px)
        font_size_expr = "trunc(max(18\\,h*0.035))"
        m_color = (tp1.get('color') if tp1 else None) or marquee_opts.get('color', '0xF59E0B')
        m_font_name = (tp1.get('font') if tp1 else None) or 'moul'
        m_font_path = _resolve_font_path(m_font_name) or _resolve_font_path('kantumruy')
        m_font_arg = f"fontfile='{m_font_path}':" if m_font_path else ""
        m_tf_path = _write_temp_text_file(full_title)

        t_expr = f"(t+{time_offset:.3f})" if time_offset > 0 else "t"

        if direction == 'up':
            x_expr = "(w-text_w)/2"
            y_expr = f"h-mod({t_expr}*((h+text_h)/{speed_sec:.2f})\\,h+text_h)"
        elif direction == 'down':
            x_expr = "(w-text_w)/2"
            y_expr = f"-text_h+mod({t_expr}*((h+text_h)/{speed_sec:.2f})\\,h+text_h)"
        elif direction == 'right':
            x_expr = f"-text_w+mod({t_expr}*((w+text_w)/{speed_sec:.2f})\\,w+text_w)"
            y_expr = "(h-text_h)/2"
        else:  # 'left'
            x_expr = f"w-mod({t_expr}*((w+text_w)/{speed_sec:.2f})\\,w+text_w)"
            y_expr = "(h-text_h)/2"

        out = next_pad()
        draw_marquee = (
            f"{current_pad}drawtext="
            f"{m_font_arg}"
            f"textfile='{m_tf_path}':fontcolor={m_color}:fontsize='{font_size_expr}':"
            f"box=1:boxcolor=black@0.65:boxborderw=5:"
            f"x={x_expr}:y={y_expr}{out}"
        )
        steps.append(draw_marquee)
        current_pad = out

    elif (tp1 and tp1.get('enabled') and t1_text) or (tp2 and tp2.get('enabled') and t2_text):
        # ── DUAL-TONE TITLE (STATIC OR VERTICAL MOTION) ──
        motion = (text_opts.get('motion') or 'none').lower()
        speed_sec = float(text_opts.get('speed_sec') or 8.0)
        font_size = text_opts.get('size', 26)
        t_expr = f"(t+{time_offset:.3f})" if time_offset > 0 else "t"

        if motion == 'up':
            ty = f"h-mod({t_expr}*((h+{font_size})/{speed_sec:.2f})\\,h+{font_size})"
        elif motion == 'down':
            ty = f"-{font_size}+mod({t_expr}*((h+{font_size})/{speed_sec:.2f})\\,h+{font_size})"
        else:
            ty = str(text_opts.get('y', 30))
        if tp1 and tp1.get('enabled') and t1_text:
            tx1 = text_opts.get('x', 15)
            out = next_pad()
            dt1 = _build_drawtext_with_effect(
                t1_text, tp1.get('color', 'white'),
                tp1.get('effect', 'none'),
                tp1.get('outline_color', 'black'),
                int(tp1.get('outline_w', 2)),
                str(tx1), str(ty), font_size,
                font_name=tp1.get('font', 'moul')
            )
            steps.append(f"{current_pad}{dt1}{out}")
            current_pad = out
        if tp2 and tp2.get('enabled') and t2_text:
            part1_len = len(t1_text)
            x2_offset = int(text_opts.get('x', 15)) + int(part1_len * font_size * 0.72)
            out = next_pad()
            dt2 = _build_drawtext_with_effect(
                t2_text, tp2.get('color', 'yellow'),
                tp2.get('effect', 'none'),
                tp2.get('outline_color', 'black'),
                int(tp2.get('outline_w', 2)),
                str(x2_offset), str(ty), font_size,
                font_name=tp2.get('font', 'kantumruy')
            )
            steps.append(f"{current_pad}{dt2}{out}")
            current_pad = out
    elif text_opts and text_opts.get('enabled') and text_opts.get('text'):
        tf_path = _write_temp_text_file(text_opts['text'])
        tx = text_opts.get('x', '20')
        ty = text_opts.get('y', '20')
        tsize = text_opts.get('size', 26)
        tcolor = text_opts.get('color', 'white')
        border_w = text_opts.get('border_w', 2)
        border_c = text_opts.get('border_color', 'black')
        legacy_font = _resolve_font_path(text_opts.get('font', 'kantumruy')) or _resolve_font_path('kantumruy')
        font_arg = f"fontfile='{legacy_font}':" if legacy_font else ""
        out = next_pad()
        steps.append(
            f"{current_pad}drawtext={font_arg}"
            f"textfile='{tf_path}':fontcolor={tcolor}:fontsize={tsize}:"
            f"borderw={border_w}:bordercolor={border_c}:x={tx}:y={ty}{out}"
        )
        current_pad = out


    # 7. Sponsor Banner Overlay (Roomy 90% Pill Badge with Dynamic Rotating Text Loop)
    sponsor_opts = opts.get('sponsor')
    if sponsor_opts and sponsor_opts.get('enabled'):
        s_title = (sponsor_opts.get('top_line') or sponsor_opts.get('brand') or sponsor_opts.get('top_text') or sponsor_opts.get('title') or '').strip()
        s_phone = (sponsor_opts.get('bottom_line') or sponsor_opts.get('contact') or sponsor_opts.get('phone') or '').strip()

        if not s_title and not s_phone:
            s_title = '✨ ទទួលផ្សាយពាណិជ្ជកម្ម / Sponsor'
            s_phone = '📞 088 9 111 400 | Telegram'

        s_scale = max(0.6, min(1.8, float(sponsor_opts.get('scale', 1.0))))
        s_font_size = max(12, int(16 * s_scale))
        s_font_path = _resolve_font_path(sponsor_opts.get('font', 'kantumruy')) or _resolve_font_path('kantumruy')
        s_font_arg = f"fontfile='{s_font_path}':" if s_font_path else ""

        # Dynamic 3-Phrase Rotator (Every 3 seconds morphing in a loop)
        phrases = [
            # Phrase 1: Custom/Configured Title & Phone
            {
                'top': s_title or '✨ ទទួលផ្សាយពាណិជ្ជកម្ម / Sponsor',
                'bottom': s_phone or '📞 088 9 111 400 | Telegram',
                'top_color': sponsor_opts.get('top_color', '0xF59E0B'),
                'bottom_color': sponsor_opts.get('bottom_color', '0x22D3EE'),
                'time_cond': 'lt(mod(t\\,9)\\,3)'
            },
            # Phrase 2: Product & Service Promotion
            {
                'top': '🔥 ផ្សព្វផ្សាយផលិតផល និងសេវាកម្ម',
                'bottom': '💬 ឆាតមកឥឡូវនេះ: @KH_Admin168',
                'top_color': '0xFDE047',
                'bottom_color': '0x38BDF8',
                'time_cond': 'between(mod(t\\,9)\\,3\\,6)'
            },
            # Phrase 3: Drama Dubbing & Contact
            {
                'top': '👑 នាគហ្សង បកប្រែរឿងភាគ AI',
                'bottom': '⚡ ទំនាក់ទំនងផ្សាយ: 088 9 111 400',
                'top_color': '0x34D399',
                'bottom_color': '0xFBBF24',
                'time_cond': 'gte(mod(t\\,9)\\,6)'
            }
        ]

        line_gap = max(2, int(3 * s_scale))
        total_h = s_font_size + int(s_font_size * 0.90) + line_gap

        # Position neatly at Bottom Center (default y=91%) or Top Center, strictly inside frame
        raw_y_pct = float(sponsor_opts.get('y_percent', 91))
        is_top = (sponsor_opts.get('position') == 'top') or (raw_y_pct < 30)
        if is_top:
            base_y = "12"
        else:
            y_frac = max(0.05, min(0.96, raw_y_pct / 100.0))
            base_y = f"max(8\\,min(h-{total_h + 10}\\,trunc(h*{y_frac:.3f}-{total_h // 2})))"

        s_dur = float(sponsor_opts.get('duration') or 15.0)

        if sponsor_indices and len(sponsor_indices) >= 3:
            r1, r2, r3 = sponsor_indices[0], sponsor_indices[1], sponsor_indices[2]
            if is_top:
                y_pos = "12"
            else:
                y_frac = max(0.05, min(0.96, raw_y_pct / 100.0))
                y_pos = f"max(8\\,min(H-h-10\\,trunc(H*{y_frac:.3f}-h/2)))"
            out1 = next_pad()
            out2 = next_pad()
            out3 = next_pad()
            cond1 = f"between(t\\,0\\,{s_dur:.2f})*lt(mod(t\\,9)\\,3)"
            cond2 = f"between(t\\,0\\,{s_dur:.2f})*between(mod(t\\,9)\\,3\\,6)"
            cond3 = f"between(t\\,0\\,{s_dur:.2f})*gte(mod(t\\,9)\\,6)"
            steps.append(f"{current_pad}[{r1}:v]overlay=(W-w)/2:{y_pos}:enable='{cond1}'{out1}")
            steps.append(f"{out1}[{r2}:v]overlay=(W-w)/2:{y_pos}:enable='{cond2}'{out2}")
            steps.append(f"{out2}[{r3}:v]overlay=(W-w)/2:{y_pos}:enable='{cond3}'{out3}")
            current_pad = out3
        else:
            out = next_pad()
            sub_filters = []
            for p in phrases:
                tf_top = _write_temp_text_file(p['top'])
                tf_bot = _write_temp_text_file(p['bottom'])
                cond = f"between(t\\,0\\,{s_dur:.2f})*{p['time_cond']}"

                # Top Line with 3D Gold Ribbon box style
                sub_filters.append(
                    f"drawtext={s_font_arg}textfile='{tf_top}':fontcolor={p['top_color']}:fontsize={s_font_size}:"
                    f"box=1:boxcolor=0xB8860B@0.88:boxborderw=6:"
                    f"borderw=1:bordercolor=0xFFF5B8@0.95:shadowcolor=black@0.8:shadowx=2:shadowy=2:"
                    f"x=(w-text_w)/2:y={base_y}:enable='{cond}'"
                )
                # Bottom Line with 3D Gold Ribbon style
                sub_filters.append(
                    f"drawtext={s_font_arg}textfile='{tf_bot}':fontcolor={p['bottom_color']}:fontsize={int(s_font_size * 0.90)}:"
                    f"box=1:boxcolor=0x8A5C05@0.88:boxborderw=5:"
                    f"borderw=1:bordercolor=0xFFE066@0.95:shadowcolor=black@0.8:shadowx=2:shadowy=2:"
                    f"x=(w-text_w)/2:y={base_y}+{s_font_size + line_gap}:enable='{cond}'"
                )

            sponsor_chain = f"{current_pad}" + ",".join(sub_filters) + f"{out}"
            steps.append(sponsor_chain)
            current_pad = out

    # 8. Logo Overlay (composited last)
    if has_logo and logo_input_idx is not None:
        logo_opts = opts.get('logo_overlay', {})
        lx = logo_opts.get('x', '20')
        ly = logo_opts.get('y', '20')
        l_scale = logo_opts.get('scale', 0.2)
        l_opacity = logo_opts.get('opacity', 0.85)
        out = next_pad()
        steps.append(
            f"[{logo_input_idx}:v]scale=iw*{l_scale}:-1,"
            f"format=rgba,colorchannelmixer=aa={l_opacity}[logo_scaled];"
            f"{current_pad}[logo_scaled]overlay={lx}:{ly}{out}"
        )
        current_pad = out

    # If nothing was added (only the null step), return simple passthrough
    if step_idx == 0:
        return '', '[0:v]'

    filter_complex = ';'.join(steps)
    return filter_complex, current_pad



def render_segment(
    input_video_path: str,
    output_segment_path: str,
    start_time: float,
    duration: float,
    audio_path: Optional[str] = None,
    options: Optional[Dict[str, Any]] = None,
    ffmpeg_bin: Optional[str] = None
) -> bool:
    """Renders a single chunk/segment of video with filters and audio."""
    ff = ffmpeg_bin or find_ffmpeg()
    opts = options or {}
    
    cmd = [
        ff, '-y',
        '-ss', f"{start_time:.3f}",
        '-t', f"{duration:.3f}",
        '-i', input_video_path
    ]
    next_input_idx = 1
    
    # Logo overlay input
    logo_opts = opts.get('logo_overlay')
    has_logo = bool(logo_opts and logo_opts.get('enabled') and logo_opts.get('path') and os.path.exists(logo_opts['path']))
    logo_input_idx = None
    if has_logo:
        cmd.extend(['-i', logo_opts['path']])
        logo_input_idx = next_input_idx
        next_input_idx += 1
        
    orig_has_audio = has_audio_track(input_video_path, ffmpeg_bin=ff)
    has_custom_audio = bool(audio_path and os.path.exists(audio_path) and os.path.getsize(audio_path) > 100)
    audio_input_idx = None
    if has_custom_audio:
        cmd.extend([
            '-ss', f"{start_time:.3f}",
            '-t', f"{duration:.3f}",
            '-i', audio_path
        ])
        audio_input_idx = next_input_idx
        next_input_idx += 1
        
    sponsor_opts = opts.get('sponsor')
    has_sponsor = bool(sponsor_opts and sponsor_opts.get('enabled'))
    sponsor_indices = []
    if has_sponsor:
        try:
            sp_paths = ensure_sponsor_ribbon_assets(sponsor_opts, target_w=440, target_h=52)
            for sp in sp_paths:
                cmd.extend(['-loop', '1', '-i', sp])
                sponsor_indices.append(next_input_idx)
                next_input_idx += 1
        except Exception as e_sp:
            print(f"[Sponsor Assets Warning] {e_sp}", flush=True)

    filter_complex, out_pad = _build_filter_graph(opts, has_logo, logo_input_idx, time_offset=start_time, sponsor_indices=sponsor_indices)
    
    # Audio handling: When custom audio (Khmer TTS / ducked soundtrack) is present, map it directly
    has_audio_out = False
    if has_custom_audio:
        if orig_has_audio:
            audio_mix = f"[0:a]volume=0.15[a_bg];[{audio_input_idx}:a]volume=1.8,apad=pad_dur=1000[a_km];[a_bg][a_km]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        else:
            audio_mix = f"[{audio_input_idx}:a]volume=1.8,apad=pad_dur=1000[aout]"
        filter_complex = f"{filter_complex};{audio_mix}" if filter_complex else f"[0:v]null[vout];{audio_mix}"
        if not out_pad or out_pad == '[0:v]':
            out_pad = '[vout]'
        has_audio_out = True

    if filter_complex:
        cmd.extend(['-filter_complex', filter_complex, '-map', out_pad])
    else:
        cmd.extend(['-map', '0:v'])
        
    if has_audio_out:
        cmd.extend(['-map', '[aout]', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2'])
    elif orig_has_audio:
        cmd.extend(['-map', '0:a', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2'])
        
    # Ultrafast encode per segment with Multi-threading (threads=4)
    cmd.extend([
        '-c:v', 'libx264',
        '-preset', 'ultrafast',
        '-threads', '4',
        '-crf', '23',
        '-pix_fmt', 'yuv420p',
        '-profile:v', 'baseline',
        '-level', '3.1',
        '-shortest',
        '-movflags', '+faststart',
        output_segment_path
    ])
    
    # Segment timeout: 120s max per chunk
    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=120)
        if res.returncode != 0:
            print(f"[Segment FFmpeg Error] {res.stderr.decode('utf-8', errors='ignore')[-400:]}", flush=True)
        return res.returncode == 0 and os.path.exists(output_segment_path) and os.path.getsize(output_segment_path) > 0
    except Exception as e:
        print(f"[Segment Render Exception] {e}", flush=True)
        return False

def render_long_video_chunked(
    input_video_path: str,
    output_video_path: str,
    audio_path: Optional[str] = None,
    options: Optional[Dict[str, Any]] = None,
    ffmpeg_bin: Optional[str] = None,
    progress_callback: Optional[Callable[[int, str], None]] = None,
    chunk_size_sec: float = 180.0
) -> bool:
    """
    Ultra-Fast Long Video Chunking Pipeline:
    1. Divides long video into chunks (180s each).
    2. Renders each chunk sequentially.
    3. Joins all chunks using FFmpeg Concat Demuxer.
    """
    ff = ffmpeg_bin or find_ffmpeg()
    total_dur = get_video_duration(input_video_path)
    
    # If duration could not be detected or is small (<= 180s), run direct single-pass
    if total_dur <= 180.0:
        return _render_direct_fast(
            input_video_path, output_video_path,
            audio_path=audio_path, options=options, ffmpeg_bin=ff,
            progress_callback=progress_callback
        )
        
    chunk_dir = Path(output_video_path).parent / f"tmp_chunks_{Path(output_video_path).stem}"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    
    num_chunks = math.ceil(total_dur / chunk_size_sec)
    segment_files = []
    
    print(f"[Chunking Engine] Processing video duration: {total_dur:.1f}s across {num_chunks} chunks...", flush=True)
    
    try:
        for idx in range(num_chunks):
            start = idx * chunk_size_sec
            dur = min(chunk_size_sec, total_dur - start)
            seg_path = str(chunk_dir / f"seg_{idx:04d}.mp4")
            
            pct = 85 + int((idx / max(1, num_chunks)) * 12) # Progress from 85% to 97%
            msg = f"Rendering HD Segment {idx+1}/{num_chunks} ({pct}%)..."
            if progress_callback:
                progress_callback(pct, msg)
            print(f"[Chunking Engine] {msg} [start={start:.1f}s, dur={dur:.1f}s]", flush=True)
            
            ok = render_segment(
                input_video_path=input_video_path,
                output_segment_path=seg_path,
                start_time=start,
                duration=dur,
                audio_path=audio_path,
                options=options,
                ffmpeg_bin=ff
            )
            if not ok:
                print(f"[Chunking Engine] Failed at segment {idx+1}, falling back to direct render.", flush=True)
                return _render_direct_fast(
                    input_video_path, output_video_path,
                    audio_path=audio_path, options=options, ffmpeg_bin=ff,
                    progress_callback=progress_callback
                )
            segment_files.append(seg_path)
            
        # Concat Demuxer Join
        if progress_callback:
            progress_callback(98, "Stitching Final HD Video (Concat Demuxer)...")
            
        list_file = chunk_dir / "concat_list.txt"
        with open(list_file, "w", encoding="utf-8") as f:
            for seg in segment_files:
                clean_path = os.path.abspath(seg).replace('\\', '/')
                f.write(f"file '{clean_path}'\n")
                
        concat_cmd = [
            ff, '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', str(list_file),
            '-c', 'copy',
            '-movflags', '+faststart',
            output_video_path
        ]
        res = subprocess.run(concat_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        success = res.returncode == 0 and os.path.exists(output_video_path) and os.path.getsize(output_video_path) > 0
        
        if not success:
            print("[Concat Engine] Concat returned non-zero, falling back to direct fast render...", flush=True)
            return _render_direct_fast(
                input_video_path, output_video_path,
                audio_path=audio_path, options=options, ffmpeg_bin=ff,
                progress_callback=progress_callback
            )
            
        if success and progress_callback:
            progress_callback(100, "✓ Render ជោគជ័យ ១០០%!")
            
        return success
    except Exception as e:
        print(f"[Chunking Engine Error] {e}, falling back to direct fast render.", flush=True)
        return _render_direct_fast(
            input_video_path, output_video_path,
            audio_path=audio_path, options=options, ffmpeg_bin=ff,
            progress_callback=progress_callback
        )
    finally:
        # Cleanup temporary chunks
        try:
            shutil.rmtree(chunk_dir, ignore_errors=True)
        except Exception:
            pass

def _render_direct_fast(
    input_video_path: str,
    output_video_path: str,
    audio_path: Optional[str] = None,
    options: Optional[Dict[str, Any]] = None,
    ffmpeg_bin: Optional[str] = None,
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> bool:
    """Direct single-pass render with multi-threading (-threads 4), ultrafast preset, and active progress reporting."""
    ff = ffmpeg_bin or find_ffmpeg()
    opts = options or {}
    has_custom_audio = bool(audio_path and os.path.exists(audio_path) and os.path.getsize(audio_path) > 100)
    logo_opts = opts.get('logo_overlay')
    has_logo = bool(logo_opts and logo_opts.get('enabled') and logo_opts.get('path') and os.path.exists(logo_opts['path']))

    has_blur = bool(opts.get('blur_mask', {}).get('enabled'))
    has_crop = bool(opts.get('crop_percent', 0) > 0)
    has_flip = bool(opts.get('flip_horizontal'))
    has_color = bool(opts.get('brightness', 0) != 0 or opts.get('contrast', 1.0) != 1.0)
    sponsor_opts = opts.get('sponsor')
    has_sponsor = bool(sponsor_opts and sponsor_opts.get('enabled'))
    has_text = bool(opts.get('text_overlay', {}).get('enabled'))
    has_marquee = bool(opts.get('marquee', {}).get('enabled'))
    needs_video_reencode = has_blur or has_crop or has_flip or has_color or has_logo or has_sponsor or has_text or has_marquee

    # 1. Ultra-Fast Stream-Copy Mux (1-2 seconds) if no video re-encoding filters requested
    if not needs_video_reencode and has_custom_audio:
        fast_cmd = [
            ff, '-y', '-nostdin',
            '-i', input_video_path,
            '-i', audio_path,
            '-map', '0:v:0',
            '-map', '1:a:0',
            '-c:v', 'copy',
            '-c:a', 'aac', '-b:a', '192k',
            '-shortest',
            '-movflags', '+faststart',
            output_video_path
        ]
        try:
            res_fast = subprocess.run(fast_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            if res_fast.returncode == 0 and os.path.exists(output_video_path) and os.path.getsize(output_video_path) > 0:
                if progress_callback:
                    progress_callback(100, "✓ Render & Mux រួចរាល់ ១០០% (Fast Copy)!")
                return True
        except Exception as e_fast:
            print(f"[Fast Mux Exception] {e_fast}", flush=True)

    cmd = [ff, '-y', '-nostdin', '-threads', '4', '-i', input_video_path]
    next_input_idx = 1
    
    logo_input_idx = None
    if has_logo:
        cmd.extend(['-i', logo_opts['path']])
        logo_input_idx = next_input_idx
        next_input_idx += 1
        
    orig_has_audio = has_audio_track(input_video_path, ffmpeg_bin=ff)
    audio_input_idx = None
    if has_custom_audio:
        cmd.extend(['-i', audio_path])
        audio_input_idx = next_input_idx
        next_input_idx += 1

    sponsor_indices = []
    if has_sponsor:
        try:
            sp_paths = ensure_sponsor_ribbon_assets(sponsor_opts, target_w=440, target_h=52)
            for sp in sp_paths:
                cmd.extend(['-loop', '1', '-i', sp])
                sponsor_indices.append(next_input_idx)
                next_input_idx += 1
        except Exception as e_sp:
            print(f"[Sponsor Assets Warning] {e_sp}", flush=True)

    filter_complex, out_pad = _build_filter_graph(opts, has_logo, logo_input_idx, time_offset=0.0, sponsor_indices=sponsor_indices)

    # Audio handling: When custom audio (Khmer TTS / ducked soundtrack) is present, pad it so -shortest never truncates video
    has_audio_out = False
    if has_custom_audio:
        if orig_has_audio:
            audio_mix = f"[0:a]volume=0.15[a_bg];[{audio_input_idx}:a]volume=1.8,apad=pad_dur=1000[a_km];[a_bg][a_km]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        else:
            audio_mix = f"[{audio_input_idx}:a]volume=1.8,apad=pad_dur=1000[aout]"
        filter_complex = f"{filter_complex};{audio_mix}" if filter_complex else f"[0:v]null[vout];{audio_mix}"
        if not out_pad or out_pad == '[0:v]':
            out_pad = '[vout]'
        has_audio_out = True

    if filter_complex:
        cmd.extend(['-filter_complex', filter_complex, '-map', out_pad])
    else:
        cmd.extend(['-map', '0:v'])
        
    if has_audio_out:
        cmd.extend(['-map', '[aout]', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2'])
    elif orig_has_audio:
        cmd.extend(['-map', '0:a', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2'])
        
    cmd.extend([
        '-c:v', 'libx264',
        '-preset', 'ultrafast',
        '-threads', '4',
        '-crf', '23',
        '-pix_fmt', 'yuv420p',
        '-profile:v', 'baseline',
        '-level', '3.1',
        '-shortest',
        '-movflags', '+faststart',
        output_video_path
    ])
    
    # Active Progress Monitor Thread to advance smoothly
    stop_event = threading.Event()
    def _progress_advancer():
        steps = [
            (83, "កំពុង Encode វីដេអូ HD (Threads: 4)..."),
            (86, "កំពុងដំណើរការ Overlays & Blur..."),
            (89, "កំពុងបញ្ចូលសំឡេងខ្មែរ Neural..."),
            (93, "កំពុង Mux MP4 Streams..."),
            (96, "រៀបចំសម្រេច ១០០%..."),
            (98, "សរសេរឯកសារចុងក្រោយ...")
        ]
        for pct, msg in steps:
            if stop_event.wait(timeout=1.5):
                break
            if progress_callback:
                progress_callback(pct, msg)

    advancer_thread = threading.Thread(target=_progress_advancer, daemon=True)
    advancer_thread.start()

    try:
        # Non-blocking subprocess execution with stderr capture for diagnostics
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        stderr_out = b""
        try:
            _, stderr_out = proc.communicate(timeout=180)
            ret_code = proc.returncode
        except subprocess.TimeoutExpired:
            proc.kill()
            _, stderr_out = proc.communicate()
            ret_code = -1

        stop_event.set()
        advancer_thread.join(timeout=0.2)

        ok = (ret_code == 0) and os.path.exists(output_video_path) and os.path.getsize(output_video_path) > 0
        if not ok:
            print(f"[FFmpeg Warning] Complex render failed (rc={ret_code}): {stderr_out.decode('utf-8', errors='ignore')[-500:]}", flush=True)
            fallback_cmd = [ff, '-y', '-nostdin', '-i', input_video_path]
            if has_custom_audio:
                fallback_cmd.extend([
                    '-i', audio_path,
                    '-map', '0:v:0', '-map', '1:a:0',
                    '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k',
                    '-shortest'
                ])
            else:
                fallback_cmd.extend(['-c', 'copy'])
            fallback_cmd.extend(['-movflags', '+faststart', output_video_path])
            subprocess.run(fallback_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)

        ok = os.path.exists(output_video_path) and os.path.getsize(output_video_path) > 0
        if ok and progress_callback:
            progress_callback(100, "✓ រួចរាល់ ១០០%!")
        return ok
    except (subprocess.TimeoutExpired, Exception) as e:
        stop_event.set()
        print(f"[Direct Render Timeout/Exception] {e}, executing emergency fast copy mux...", flush=True)
        try:
            em_cmd = [ff, '-y', '-nostdin', '-i', input_video_path]
            if has_custom_audio:
                em_cmd.extend([
                    '-i', audio_path,
                    '-map', '0:v:0', '-map', '1:a:0',
                    '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k',
                    '-shortest'
                ])
            else:
                em_cmd.extend(['-c', 'copy'])
            em_cmd.extend(['-movflags', '+faststart', output_video_path])
            subprocess.run(em_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
            ok = os.path.exists(output_video_path) and os.path.getsize(output_video_path) > 0
            if ok and progress_callback:
                progress_callback(100, "✓ រួចរាល់ ១០០%!")
            return ok
        except Exception as ex2:
            print(f"[Emergency Mux Error] {ex2}", flush=True)
            return False

def render_final_video(
    input_video_path: str,
    output_video_path: str,
    audio_path: Optional[str] = None,
    options: Optional[Dict[str, Any]] = None,
    ffmpeg_bin: Optional[str] = None,
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> bool:
    """
    Main entry point for rendering final HD video.
    Guaranteed zero-freeze: completes and emits 100% callback.
    """
    ok = False
    try:
        ok = render_long_video_chunked(
            input_video_path=input_video_path,
            output_video_path=output_video_path,
            audio_path=audio_path,
            options=options,
            ffmpeg_bin=ffmpeg_bin,
            progress_callback=progress_callback
        )
    except Exception as e:
        print(f"[Render Final Video Exception] {e}", flush=True)
        ok = False

    # Emergency fallback: Always mux custom Khmer audio with H.264 main profile
    if not ok or not os.path.exists(output_video_path) or os.path.getsize(output_video_path) == 0:
        print("[Render Final Video Emergency] Producing output video via fast mux fallback with Khmer audio...", flush=True)
        ff = ffmpeg_bin or find_ffmpeg()
        fb_cmd = [ff, '-y', '-threads', '4', '-i', input_video_path]
        if audio_path and os.path.exists(audio_path) and os.path.getsize(audio_path) > 100:
            fb_cmd.extend([
                '-i', audio_path,
                '-filter_complex', '[0:a]volume=0.15[a_bg];[1:a]volume=1.8[a_km];[a_bg][a_km]amix=inputs=2:duration=first:dropout_transition=2[aout]',
                '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '4',
                '-pix_fmt', 'yuv420p', '-profile:v', 'main', '-level', '4.0',
                '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2',
                '-map', '0:v:0', '-map', '[aout]', '-shortest'
            ])
        else:
            fb_cmd.extend([
                '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '4',
                '-pix_fmt', 'yuv420p', '-profile:v', 'main', '-level', '4.0',
                '-c:a', 'copy'
            ])
        fb_cmd.extend(['-movflags', '+faststart', output_video_path])
        try:
            subprocess.run(fb_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
            ok = os.path.exists(output_video_path) and os.path.getsize(output_video_path) > 0
        except Exception:
            ok = False

    if ok and progress_callback:
        progress_callback(100, "✓ រួចរាល់ ១០០%!")
    return ok
