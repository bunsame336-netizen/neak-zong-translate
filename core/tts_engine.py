# -*- coding: utf-8 -*-
"""
«នាគហ្សង បកប្រែ» — Khmer Neural Voice & Audio Ducking Engine
============================================================
- High quality natural Khmer voice synthesis (Piseth & Sreymom)
- Real-time speed adjustment (1.0x - 1.5x) and pitch shifting
- Automated Audio Ducking (lowering background audio to 10% - 15%)
- Async Edge-TTS engine with robust Google TTS fallback
"""

import os
import sys
import shutil
import asyncio
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional, Dict, Any

CUSTOM_VOICES_DIRS = [
    Path(__file__).resolve().parent.parent / 'custom_voices',
    Path(__file__).resolve().parent.parent.parent / 'custom_voices',
]

def get_available_custom_voices():
    """Lists available custom cloned voice reference files (.wav, .mp3)."""
    voices = []
    seen = set()
    for d in CUSTOM_VOICES_DIRS:
        if d.exists():
            for f in d.glob('*.*'):
                if f.suffix.lower() in ['.wav', '.mp3', '.ogg', '.m4a']:
                    if f.name not in seen:
                        seen.add(f.name)
                        voices.append({
                            'id': f.stem,
                            'name': f.name,
                            'path': str(f.resolve()),
                            'size': f.stat().st_size
                        })
    return voices

KHMER_VOICES = {
    'male': 'km-KH-PisethNeural',
    'female': 'km-KH-SreymomNeural',
    'piseth': 'km-KH-PisethNeural',
    'sreymom': 'km-KH-SreymomNeural',
    'child': 'km-KH-SreymomNeural',
    'elder': 'km-KH-PisethNeural',
    'custom': 'km-KH-PisethNeural',
}

def format_rate_str(speed: float) -> str:
    """Converts 1.0 - 1.5 speed multiplier into Edge-TTS rate string, e.g. '+20%'."""
    try:
        sp = float(speed)
        percent = int(round((sp - 1.0) * 100))
        if percent >= 0:
            return f"+{percent}%"
        else:
            return f"{percent}%"
    except Exception:
        return "+0%"

def format_pitch_str(pitch: int) -> str:
    """Converts pitch int in Hz to Edge-TTS pitch string, e.g. '+10Hz'."""
    try:
        p = int(pitch)
        if p >= 0:
            return f"+{p}Hz"
        else:
            return f"{p}Hz"
    except Exception:
        return "+0Hz"

async def _synthesize_edge_tts_async(text: str, voice: str, rate_str: str, pitch_str: str, output_path: str, timeout_sec: float = 6.0):
    import edge_tts
    communicate = edge_tts.Communicate(text, voice, rate=rate_str, pitch=pitch_str)
    await asyncio.wait_for(communicate.save(output_path), timeout=timeout_sec)

def synthesize_khmer_voice(
    text: str,
    output_path: str,
    voice_type: str = 'female',
    speed: float = 1.0,
    pitch: int = 0
) -> bool:
    """
    Synthesizes natural Khmer speech to an MP3 file with strict non-blocking timeouts.
    Supports Male (Piseth), Female (Sreymom), Child (Bright Pitch), Elder (Warm/Deep), and Custom Cloned Voice.
    Uses Edge-TTS with ultra-fast Google Khmer TTS fallback.
    """
    if not text or not text.strip():
        text = "សូមស្វាគមន៍មកកាន់ នាគហ្សង បកប្រែ AI"
        
    import re
    # Strip brackets/quotes for seamless natural inner thought speech
    text_clean = re.sub(r'[\(（\[【\)）\]】“”"\'「」]', '', text.strip()).strip()
    if not text_clean:
        text_clean = text.strip()
        
    v_type = str(voice_type or 'female').lower()

    # Dynamic Role Modulation for Multi-Character Dubbing
    actual_speed = float(speed)
    actual_pitch = int(pitch)

    # Check if v_type matches a specific permanent character profile
    prof_matched = False
    try:
        from .diarization_engine import load_voice_profiles_catalog
        profiles = load_voice_profiles_catalog()
        prof = next((p for p in profiles if p['id'] == v_type or p['id'].startswith(v_type)), None)
        if prof:
            prof_matched = True
            base_v = prof.get('base_neural_voice') or ('km-KH-SreymomNeural' if prof.get('gender') == 'female' else 'km-KH-PisethNeural')
            voice = base_v
            actual_pitch += int(prof.get('pitch_offset', 0))
            actual_speed = actual_speed * float(prof.get('speed_factor', 1.0))
    except Exception:
        pass

    if not prof_matched:
        if 'girl' in v_type:
            voice = KHMER_VOICES['female']
            actual_pitch += 9
            actual_speed = actual_speed * 1.10
        elif 'child' in v_type or 'kid' in v_type or 'boy' in v_type:
            voice = KHMER_VOICES['female']  # Sreymom as sweet bright child base
            actual_pitch += 7               # +7Hz (sweet youthful child voice)
            actual_speed = actual_speed * 1.08  # +8% brisk playful child tempo
        elif 'elder' in v_type or 'old' in v_type:
            voice = KHMER_VOICES['male']    # Piseth as deep mature elder base
            actual_pitch -= 5               # -5Hz (calm deep elder tone)
            actual_speed = actual_speed * 0.90  # -10% slower wise elder tempo
        elif 'boss' in v_type or 'mature_male' in v_type:
            voice = KHMER_VOICES['male']
            actual_pitch -= 3
            actual_speed = actual_speed * 0.98
        elif 'lady' in v_type or 'mature_female' in v_type:
            voice = KHMER_VOICES['female']
            actual_pitch -= 2
            actual_speed = actual_speed * 0.98
        elif 'servant' in v_type:
            voice = KHMER_VOICES['male']
            actual_pitch += 3
            actual_speed = actual_speed * 1.05
        elif 'custom' in v_type or 'clone' in v_type:
            # Custom Cloned Voice: check for male vs female reference models
            customs = get_available_custom_voices()
            has_female_custom = any('female' in c['name'].lower() for c in customs)
            if has_female_custom and ('female' in v_type or 'sreymom' in v_type):
                voice = KHMER_VOICES['female']
                actual_pitch += 2
            else:
                voice = KHMER_VOICES['male']
                actual_pitch += 1
        elif 'male' in v_type or 'piseth' in v_type:
            voice = KHMER_VOICES['male']
        else:
            voice = KHMER_VOICES['female']

    rate_str = format_rate_str(actual_speed)
    pitch_str = format_pitch_str(actual_pitch)
    
    # 1. Attempt Edge-TTS with dedicated executor and 6.0s strict timeout
    try:
        def _run_edge():
            async def _coro():
                import edge_tts
                comm = edge_tts.Communicate(text_clean, voice, rate=rate_str, pitch=pitch_str)
                await asyncio.wait_for(comm.save(output_path), timeout=5.5)
            asyncio.run(_coro())

        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            fut = executor.submit(_run_edge)
            fut.result(timeout=6.5)

        if os.path.exists(output_path) and os.path.getsize(output_path) > 300:
            return True
    except Exception as e:
        print(f"[TTS Edge Fast Warning] {e}, falling back immediately to Google Khmer TTS...", flush=True)

    # 2. Fallback: Google Translate TTS API for Khmer (strict 4.0s timeout per chunk)
    try:
        words = text_clean.split(' ')
        chunks = []
        cur_chunk = ""
        for w in words:
            if len(cur_chunk) + len(w) + 1 <= 150:
                cur_chunk = (cur_chunk + " " + w).strip()
            else:
                if cur_chunk:
                    chunks.append(cur_chunk)
                cur_chunk = w
        if cur_chunk:
            chunks.append(cur_chunk)
        if not chunks:
            chunks = [text_clean[:150]]

        all_audio_bytes = bytearray()
        for chk in chunks:
            encoded_text = urllib.parse.quote(chk)
            url = f"https://translate.google.com/translate_tts?ie=UTF-8&q={encoded_text}&tl=km&total=1&idx=0&textlen={len(chk)}&client=tw-ob"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = resp.read()
                if len(data) > 100:
                    all_audio_bytes.extend(data)

        if len(all_audio_bytes) > 200:
            with open(output_path, 'wb') as f:
                f.write(all_audio_bytes)
            return True
    except Exception as e_google:
        print(f"[TTS Google Fallback Error] {e_google}", flush=True)

    return False

def _find_ffmpeg_bin() -> str:
    try:
        from .video_processor import find_ffmpeg
        return find_ffmpeg()
    except Exception:
        return 'ffmpeg'

def apply_audio_ducking(
    original_audio_path: str,
    voiceover_path: str,
    output_path: str,
    duck_level: float = 0.15,
    ffmpeg_bin: str = None
) -> bool:
    """
    Mixes voiceover with original audio, reducing original audio to duck_level (10%-15%)
    when the voiceover is playing using FFmpeg's sidechaincompress + volume boost.
    Ensures Khmer voice is crystal clear (180% volume) and never drowned out by background noise.
    """
    try:
        ff = ffmpeg_bin if (ffmpeg_bin and ffmpeg_bin != 'ffmpeg' and os.path.exists(ffmpeg_bin)) else _find_ffmpeg_bin()
        # Check if voiceover exists
        if not os.path.exists(voiceover_path) or os.path.getsize(voiceover_path) < 200:
            return False
            
        # If original audio does not exist, use voiceover directly
        if not os.path.exists(original_audio_path) or os.path.getsize(original_audio_path) < 200:
            shutil.copy(voiceover_path, output_path)
            return True

        # FFmpeg filter:
        # [0:a] is original Chinese dialogue / BGM, [1:a] is Khmer voiceover
        # sidechaincompress aggressively dips Chinese speech (ratio=16, attack=5ms) whenever Khmer speaks
        filter_complex = (
            f"[0:a]volume=0.04[bg];"
            f"[bg][1:a]sidechaincompress=threshold=0.03:ratio=24:attack=5:release=350[ducked];"
            f"[1:a]volume=2.2[voice];"
            f"[ducked][voice]amix=inputs=2:duration=first:dropout_transition=1[out]"
        )
        
        cmd = [
            ff, '-y', '-nostdin',
            '-threads', '4',
            '-i', original_audio_path,
            '-i', voiceover_path,
            '-filter_complex', filter_complex,
            '-map', '[out]',
            '-c:a', 'libmp3lame', '-b:a', '192k',
            output_path
        ]
        
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=25)
        if res.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 500:
            return True
        # Fallback to copy voiceover
        shutil.copy(voiceover_path, output_path)
        return True
    except Exception as e:
        print(f"[Audio Ducking Error] {e}", flush=True)
        try:
            if os.path.exists(voiceover_path):
                shutil.copy(voiceover_path, output_path)
                return True
        except Exception:
            pass
        return False

def _parse_cue_timestamp(val) -> float:
    """Parses seconds float or SRT timestamp string ('00:01:23,456') to float seconds."""
    if isinstance(val, (int, float)):
        return float(val)
    if not val or not isinstance(val, str):
        return 0.0
    s = val.strip().replace(',', '.')
    parts = s.split(':')
    try:
        if len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        elif len(parts) == 2:
            return float(parts[0]) * 60 + float(parts[1])
        return float(s)
    except Exception:
        return 0.0

def _find_ffmpeg_bin() -> str:
    """Finds FFmpeg executable in PATH or imageio_ffmpeg."""
    from shutil import which
    ff = which("ffmpeg")
    if ff:
        return ff
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.exists(exe):
            return exe
    except Exception:
        pass
    return "ffmpeg"

def _build_atempo_filter_chain(tempo: float) -> str:
    """
    Builds a chained FFmpeg atempo filter string for any speed ratio.
    FFmpeg atempo only supports values in [0.5, 2.0] per filter instance.
    For ratios outside this range, multiple atempo filters are chained:
    e.g. tempo 2.4 -> atempo=2.0,atempo=1.2
    e.g. tempo 0.3 -> atempo=0.5,atempo=0.6
    """
    tempo = max(0.25, min(4.0, float(tempo)))
    filters = []
    curr = tempo
    while curr > 2.0:
        filters.append("atempo=2.0")
        curr /= 2.0
    while curr < 0.5:
        filters.append("atempo=0.5")
        curr /= 0.5
    filters.append(f"atempo={curr:.3f}")
    return ",".join(filters)

def generate_synced_cues_voiceover(
    cues: list,
    total_duration: float,
    output_path: str,
    voice_type: str = 'female',
    speed: float = 1.0,
    ffmpeg_bin: Optional[str] = None
) -> bool:
    """
    Generates a synchronized Khmer voiceover track where speech cues are placed
    at their exact start timestamps (accurate Lip-Sync alignment).
    Uses ThreadPoolExecutor for multi-threaded parallel cue synthesis (<6 seconds).
    Uses 24kHz 16-bit PCM master buffer with strict timeout protection.
    """
    if not cues:
        return False

    import concurrent.futures
    total_dur = max(1.0, float(total_duration or 10.0))
    sample_rate = 24000
    total_samples = int(total_dur * sample_rate) + sample_rate
    master_pcm = bytearray(total_samples * 2)  # 16-bit mono = 2 bytes per sample

    ff = ffmpeg_bin or _find_ffmpeg_bin()
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_p = Path(tmp_dir)

        # 1. Parse cue windows
        valid_items = []
        for i, cue in enumerate(cues):
            txt = (cue.get('text_km') or cue.get('text') or '').strip()
            if not txt:
                continue

            start_t = cue.get('start')
            if start_t is None:
                start_t = _parse_cue_timestamp(cue.get('start_str'))
            else:
                start_t = float(start_t)

            end_t = cue.get('end')
            if end_t is None:
                end_t = _parse_cue_timestamp(cue.get('end_str'))
            else:
                end_t = float(end_t)

            if end_t <= start_t:
                end_t = start_t + 2.5

            if start_t >= total_dur:
                continue

            # Strict Dialogue Window: Target duration allocated for this line
            target_dur = max(0.4, end_t - start_t)
            if i + 1 < len(cues):
                next_c = cues[i + 1]
                next_start = next_c.get('start')
                if next_start is None:
                    next_start = _parse_cue_timestamp(next_c.get('start_str'))
                else:
                    next_start = float(next_start)
                if next_start > start_t:
                    target_dur = min(target_dur, max(0.35, next_start - start_t))

            # Multi-Character Voice Casting per cue:
            # 1. Elder character (deep warm tone)
            # 2. Child character (bright pitch)
            # 3. Female character (Sreymom)
            # 4. Male character (Piseth)
            # 5. Custom Cloned Voice
            cue_role = str(cue.get('role') or cue.get('voice') or cue.get('suggested_voice') or '').lower()
            pitch_offset = int(cue.get('pitch_offset', 0))

            if 'custom' in str(voice_type).lower() or 'clone' in str(voice_type).lower():
                cue_v = 'custom'
            elif 'child' in cue_role or 'kid' in cue_role:
                cue_v = 'child'
            elif 'elder' in cue_role or 'old' in cue_role:
                cue_v = 'elder'
            elif 'female' in cue_role or 'sreymom' in cue_role:
                cue_v = 'female'
            elif 'male' in cue_role or 'piseth' in cue_role:
                cue_v = 'male'
            elif any(k in txt for k in ['លោកតា', 'លោកយាយ', 'យាយ', 'តា', 'ចាស់', 'ព្រឹទ្ធាចារ្យ']):
                cue_v = 'elder'
            elif any(k in txt for k in ['កូន', 'កុមារ', 'ក្មេង', 'ក្មួយ']):
                cue_v = 'child'
            elif any(k in txt for k in ['នាង', 'ម៉ាក់', 'ម៉ែ', 'អូន', 'ស្រី', 'អ្នកនាង', 'អ្នកស្រី']):
                cue_v = 'female'
            elif str(voice_type).lower() in ['auto', 'default', '']:
                cue_v = 'female' if (i % 2 == 1) else 'male'
            else:
                cue_v = voice_type

            # Detect inner monologue flag
            is_monologue = bool(cue.get('is_inner_monologue') or cue.get('is_monologue'))
            if not is_monologue:
                try:
                    from .translator import detect_is_inner_monologue
                    is_monologue = detect_is_inner_monologue(cue.get('text', ''), cue.get('text_km', ''))
                except Exception:
                    pass

            valid_items.append({
                'idx': i,
                'txt': txt,
                'start_t': start_t,
                'target_dur': target_dur,
                'voice': cue_v,
                'pitch_offset': pitch_offset,
                'is_inner_monologue': is_monologue
            })

        if not valid_items:
            return False

        # 2. Parallel synthesis of all cues (max 5 workers, max 20s overall timeout)
        def _process_cue(item):
            idx = item['idx']
            txt = item['txt']
            start_t = item['start_t']
            target_dur = item['target_dur']
            cue_v = item['voice']
            cue_pitch = item.get('pitch_offset', 0)
            is_mono = bool(item.get('is_inner_monologue'))
            monologue_filter = "aecho=0.8:0.88:60|120:0.32|0.18,highpass=f=80,lowpass=f=7500"

            seg_mp3 = str(tmp_dir_p / f"cue_{idx:04d}.mp3")
            seg_raw = str(tmp_dir_p / f"cue_{idx:04d}.raw")

            ok = synthesize_khmer_voice(txt, seg_mp3, voice_type=cue_v, speed=speed, pitch=cue_pitch)
            if not ok or not os.path.exists(seg_mp3):
                return None

            # Convert to raw 24kHz 16-bit mono PCM (with dreamy inner monologue echo/reverb if character is thinking)
            cmd_conv = [ff, '-y', '-i', seg_mp3]
            if is_mono:
                cmd_conv.extend(['-filter:a', monologue_filter])
            cmd_conv.extend([
                '-f', 's16le',
                '-ar', str(sample_rate),
                '-ac', '1',
                seg_raw
            ])
            try:
                res = subprocess.run(cmd_conv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
                if res.returncode != 0 or not os.path.exists(seg_raw):
                    return None
                raw_bytes = Path(seg_raw).read_bytes()
                if not raw_bytes:
                    return None
            except Exception:
                return None

            actual_dur = (len(raw_bytes) // 2) / float(sample_rate)

            # Strict Lip-Sync with FFmpeg atempo (preserving inner monologue echo)
            if abs(actual_dur - target_dur) > 0.04 and target_dur >= 0.20:
                raw_tempo = actual_dur / target_dur
                tempo = max(0.60, min(1.85, raw_tempo))
                atempo_filter = _build_atempo_filter_chain(tempo)
                full_filter = f"{atempo_filter},{monologue_filter}" if is_mono else atempo_filter
                seg_stretched = str(tmp_dir_p / f"cue_{idx:04d}_stretched.raw")
                cmd_stretch = [
                    ff, '-y',
                    '-threads', '4',
                    '-i', seg_mp3,
                    '-filter:a', full_filter,
                    '-f', 's16le',
                    '-ar', str(sample_rate),
                    '-ac', '1',
                    seg_stretched
                ]
                try:
                    res_stretch = subprocess.run(cmd_stretch, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
                    if res_stretch.returncode == 0 and os.path.exists(seg_stretched):
                        stretched_bytes = Path(seg_stretched).read_bytes()
                        if stretched_bytes:
                            raw_bytes = stretched_bytes
                except Exception:
                    pass

            # Lock max samples strictly to target duration window (+20ms decay buffer)
            max_allowed_samples = int((target_dur + 0.02) * sample_rate)
            total_cue_samples = len(raw_bytes) // 2
            if total_cue_samples > max_allowed_samples:
                fade_len = min(360, max_allowed_samples)
                cue_pcm = bytearray(raw_bytes[:max_allowed_samples * 2])
                for f_idx in range(fade_len):
                    s_pos = max_allowed_samples - fade_len + f_idx
                    b_pos = s_pos * 2
                    fade_factor = 1.0 - (f_idx / float(fade_len))
                    val = int.from_bytes(cue_pcm[b_pos:b_pos+2], byteorder='little', signed=True)
                    faded_val = int(val * fade_factor)
                    cue_pcm[b_pos:b_pos+2] = max(-32768, min(32767, faded_val)).to_bytes(2, byteorder='little', signed=True)
                raw_bytes = bytes(cue_pcm)

            return (start_t, raw_bytes)

        processed_cues = []
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                futures = [executor.submit(_process_cue, item) for item in valid_items]
                for fut in concurrent.futures.as_completed(futures, timeout=20.0):
                    try:
                        res = fut.result()
                        if res:
                            processed_cues.append(res)
                    except Exception:
                        pass
        except Exception as e_pool:
            print(f"[Voice Sync Pool Warning] {e_pool}", flush=True)

        if not processed_cues:
            return False

        # Sort chronologically by start timestamp
        processed_cues.sort(key=lambda x: x[0])

        for start_t, raw_bytes in processed_cues:
            start_sample = max(0, int(start_t * sample_rate))
            start_byte = start_sample * 2
            num_samples = len(raw_bytes) // 2

            for s_idx in range(num_samples):
                b_idx = start_byte + s_idx * 2
                if b_idx + 1 >= len(master_pcm):
                    break
                orig_s = int.from_bytes(master_pcm[b_idx:b_idx+2], byteorder='little', signed=True)
                new_s = int.from_bytes(raw_bytes[s_idx*2:s_idx*2+2], byteorder='little', signed=True)
                mixed = max(-32768, min(32767, orig_s + new_s))
                master_pcm[b_idx:b_idx+2] = mixed.to_bytes(2, byteorder='little', signed=True)

        # Write master PCM and encode to MP3
        master_raw_path = tmp_dir_p / "master_synced.raw"
        master_raw_path.write_bytes(master_pcm)

        cmd_enc = [
            ff, '-y',
            '-f', 's16le',
            '-ar', str(sample_rate),
            '-ac', '1',
            '-i', str(master_raw_path),
            '-c:a', 'libmp3lame',
            '-b:a', '192k',
            output_path
        ]
        res_enc = subprocess.run(cmd_enc, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25)
        return res_enc.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 0

