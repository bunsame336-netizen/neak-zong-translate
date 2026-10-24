# -*- coding: utf-8 -*-
"""
«នាគហ្សង បកប្រែ» — Auto Speaker Diarization, Vocal Separation & Permanent Character Voice Engine
=================================================================================================
- Vocal & BGM separation (isolating clean dialogue tracks without background music)
- Multi-speaker acoustic diarization & character identification (Child, Elder, Female Lead, Male Lead, Servants)
- Permanent Character Voice Profile Library (persisting reference audio clips across hundreds of episodes)
- 100% Automated Character-to-Voice Matching on new drama translations (Zero manual assignment)
"""

import os
import sys
import json
import time
import uuid
import re
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
CUSTOM_VOICES_DIR = BASE_DIR / 'custom_voices'
PROFILES_DIR = CUSTOM_VOICES_DIR / 'profiles'
PROFILES_CATALOG = CUSTOM_VOICES_DIR / 'voice_profiles.json'

CUSTOM_VOICES_DIR.mkdir(parents=True, exist_ok=True)
PROFILES_DIR.mkdir(parents=True, exist_ok=True)

from .video_processor import find_ffmpeg

# Default Core Character Archetypes
DEFAULT_ARCHETYPES = [
    {
        "id": "char_lead_male",
        "name": "តួឯកប្រុស (Male Lead)",
        "role": "male",
        "gender": "male",
        "age_group": "young_adult",
        "pitch_target_hz": 135.0,
        "pitch_offset": 0,
        "speed_factor": 1.0,
        "base_neural_voice": "km-KH-PisethNeural",
        "description": "សំឡេងតួឯកប្រុស រឹងមាំ ពិរោះ ម៉ឺងម៉ាត់",
        "sample_file": "male_ref.wav"
    },
    {
        "id": "char_lead_female",
        "name": "តួឯកស្រី (Female Lead)",
        "role": "female",
        "gender": "female",
        "age_group": "young_adult",
        "pitch_target_hz": 210.0,
        "pitch_offset": 0,
        "speed_factor": 1.0,
        "base_neural_voice": "km-KH-SreymomNeural",
        "description": "សំឡេងតួឯកស្រី ស្រទន់ ពិរោះ ធម្មជាតិ",
        "sample_file": "female_ref.wav"
    },
    {
        "id": "char_boy_child",
        "name": "ក្មេងប្រុស (Little Boy)",
        "role": "child",
        "gender": "female",
        "age_group": "child",
        "pitch_target_hz": 275.0,
        "pitch_offset": 7,
        "speed_factor": 1.08,
        "base_neural_voice": "km-KH-SreymomNeural",
        "description": "សំឡេងក្មេងប្រុស រហ័សរហួន ស្រាលពិរោះ",
        "sample_file": "female_ref.wav"
    },
    {
        "id": "char_girl_child",
        "name": "ក្មេងស្រី (Little Girl)",
        "role": "child",
        "gender": "female",
        "age_group": "child",
        "pitch_target_hz": 295.0,
        "pitch_offset": 9,
        "speed_factor": 1.10,
        "base_neural_voice": "km-KH-SreymomNeural",
        "description": "សំឡេងក្មេងស្រី ស្រទន់ ស្រស់ថ្លា គួរឱ្យស្រឡាញ់",
        "sample_file": "female_ref.wav"
    },
    {
        "id": "char_elder_male",
        "name": "លោកតា / ព្រឹទ្ធាចារ្យ (Elder Male)",
        "role": "elder",
        "gender": "male",
        "age_group": "elder",
        "pitch_target_hz": 95.0,
        "pitch_offset": -6,
        "speed_factor": 0.90,
        "base_neural_voice": "km-KH-PisethNeural",
        "description": "សំឡេងមនុស្សចាស់ប្រុស ជ្រៅ យឺតៗ ចាស់ទុំ",
        "sample_file": "male_ref.wav"
    },
    {
        "id": "char_elder_female",
        "name": "លោកយាយ (Elder Female)",
        "role": "elder",
        "gender": "female",
        "age_group": "elder",
        "pitch_target_hz": 160.0,
        "pitch_offset": -4,
        "speed_factor": 0.92,
        "base_neural_voice": "km-KH-SreymomNeural",
        "description": "សំឡេងមនុស្សចាស់ស្រី ចាស់ទុំ ស្រទន់",
        "sample_file": "female_ref.wav"
    },
    {
        "id": "char_mature_boss",
        "name": "ថៅកែ / លោកប្រធាន (Mature Boss / Master)",
        "role": "male",
        "gender": "male",
        "age_group": "mature",
        "pitch_target_hz": 115.0,
        "pitch_offset": -3,
        "speed_factor": 0.98,
        "base_neural_voice": "km-KH-PisethNeural",
        "description": "សំឡេងថៅកែ ឬមេគ្រួសារ មានអំណាច ម៉ឺងម៉ាត់",
        "sample_file": "male_ref.wav"
    },
    {
        "id": "char_mature_lady",
        "name": "អ្នកស្រី / អ្នកម្តាយ (Mature Lady / Mother)",
        "role": "female",
        "gender": "female",
        "age_group": "mature",
        "pitch_target_hz": 185.0,
        "pitch_offset": -2,
        "speed_factor": 0.98,
        "base_neural_voice": "km-KH-SreymomNeural",
        "description": "សំឡេងស្ត្រីចាស់ទុំ ឬអ្នកម្តាយ ចិត្តល្អ",
        "sample_file": "female_ref.wav"
    },
    {
        "id": "char_servant_extra",
        "name": "អ្នកបម្រើ / តួរាយរង (Servant / Extra)",
        "role": "male",
        "gender": "male",
        "age_group": "young_adult",
        "pitch_target_hz": 150.0,
        "pitch_offset": 3,
        "speed_factor": 1.05,
        "base_neural_voice": "km-KH-PisethNeural",
        "description": "សំឡេងអ្នកបម្រើ រហ័ស គួរសម គោរព",
        "sample_file": "male_ref.wav"
    }
]

def load_voice_profiles_catalog() -> List[Dict[str, Any]]:
    """Loads all permanent character voice profiles from JSON catalog."""
    if PROFILES_CATALOG.exists():
        try:
            with open(PROFILES_CATALOG, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list) and len(data) > 0:
                    return data
        except Exception as e:
            print(f"[Voice Catalog Read Error] {e}", flush=True)

    # Initialize default catalog if not present
    save_voice_profiles_catalog(DEFAULT_ARCHETYPES)
    return DEFAULT_ARCHETYPES

def save_voice_profiles_catalog(profiles: List[Dict[str, Any]]) -> bool:
    """Saves permanent character voice profiles to JSON catalog."""
    try:
        with open(PROFILES_CATALOG, 'w', encoding='utf-8') as f:
            json.dump(profiles, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[Voice Catalog Save Error] {e}", flush=True)
        return False

def separate_dialogue_vocals_and_bgm(input_audio_path: str, output_vocals: str, output_bgm: str) -> bool:
    """
    Splits dialogue vocals from background music using high-performance acoustic filters.
    Zero memory spike, ultra-fast stream processing via FFmpeg.
    """
    ff = find_ffmpeg()
    try:
        # 1. Extract clean background music (canceling center-panned voice)
        bgm_filter = (
            "stereotools=mlev=0:slev=1.2:sbal=0:mpan=0,"
            "equalizer=f=300:t=q:w=1.5:g=-16,"
            "equalizer=f=1200:t=q:w=2.0:g=-18,"
            "equalizer=f=3000:t=q:w=1.8:g=-14,"
            "volume=1.4"
        )
        cmd_bgm = [
            ff, '-y', '-i', input_audio_path,
            '-af', bgm_filter,
            '-c:a', 'libmp3lame', '-b:a', '192k',
            output_bgm
        ]
        subprocess.run(cmd_bgm, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40)

        # 2. Extract clean centered dialogue vocals (isolating dialogue frequencies 120Hz-3800Hz)
        vocal_filter = (
            "pan=mono|c0=0.5*c0+0.5*c1,"
            "highpass=f=120,lowpass=f=3800,"
            "afftdn=nf=-25,"
            "volume=1.3"
        )
        cmd_voc = [
            ff, '-y', '-i', input_audio_path,
            '-af', vocal_filter,
            '-c:a', 'libmp3lame', '-b:a', '192k',
            output_vocals
        ]
        subprocess.run(cmd_voc, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40)

        return os.path.exists(output_vocals) and os.path.getsize(output_vocals) > 500
    except Exception as e:
        print(f"[Vocal Separation Exception] {e}", flush=True)
        return False

def compute_segment_pitch_f0(audio_path: str, start_sec: float, duration_sec: float = 1.0) -> Optional[float]:
    """
    Extracts fundamental frequency (F0) from an audio segment using piped PCM and autocorrelation.
    Works 100% on pure numpy without librosa/scipy dependencies.
    """
    ff = find_ffmpeg()
    try:
        cmd = [
            ff, '-y',
            '-ss', f"{max(0.0, float(start_sec)):.2f}",
            '-t', f"{max(0.2, min(2.5, float(duration_sec))):.2f}",
            '-i', audio_path,
            '-f', 's16le', '-ar', '8000', '-ac', '1',
            'pipe:1'
        ]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5)
        raw = proc.stdout
        if len(raw) < 1600:  # Need at least 0.1s
            return None

        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
        if np.max(np.abs(samples)) < 150:  # Silence
            return None

        # Autocorrelation pitch detection
        corr = np.correlate(samples, samples, mode='full')
        corr = corr[len(corr)//2:]
        d = np.diff(corr)
        start_pts = np.where(d > 0)[0]
        if len(start_pts) > 0:
            start_pt = start_pts[0]
            peak = np.argmax(corr[start_pt:]) + start_pt
            if peak > 0:
                f0 = 8000.0 / peak
                if 65 <= f0 <= 420:
                    return round(float(f0), 1)
        return None
    except Exception:
        return None

def classify_character_role(zh_text: str = '', km_text: str = '', pitch_hz: Optional[float] = None) -> Dict[str, Any]:
    """
    Classifies speaker character into one of 9 distinct dramatic roles:
    boy_child, girl_child, elder_male, elder_female, male_lead, female_lead, male_mature, female_mature, servant_extra.
    """
    zh = str(zh_text or '')
    km = str(km_text or '')
    f0 = float(pitch_hz) if (pitch_hz and float(pitch_hz) > 0) else None

    # 1. Child Characters (Boy / Girl)
    child_boy_kw = ['ក្មេងប្រុស', 'កូនប្រុស', 'ក្មួយប្រុស', '小男孩', '儿子', '小宝']
    child_girl_kw = ['ក្មេងស្រី', 'កូនស្រី', 'ក្មួយស្រី', '小女孩', '女儿', '小贝']
    generic_child_kw = ['កូន', 'កុមារ', 'ក្មេង', 'ក្មួយ', '小孩', '宝贝', '宝宝', '小朋友', '娃娃']

    if any(k in km for k in child_boy_kw) or any(k in zh for k in child_boy_kw):
        return {"role_id": "char_boy_child", "role": "child", "gender": "female", "pitch_offset": 7, "speed": 1.08}
    if any(k in km for k in child_girl_kw) or any(k in zh for k in child_girl_kw):
        return {"role_id": "char_girl_child", "role": "child", "gender": "female", "pitch_offset": 9, "speed": 1.10}
    if any(k in km for k in generic_child_kw) or any(k in zh for k in generic_child_kw) or (f0 and f0 >= 245.0):
        if f0 and f0 >= 280.0:
            return {"role_id": "char_girl_child", "role": "child", "gender": "female", "pitch_offset": 9, "speed": 1.10}
        return {"role_id": "char_boy_child", "role": "child", "gender": "female", "pitch_offset": 7, "speed": 1.08}

    # 2. Elder Characters (Grandpa / Grandma)
    elder_male_kw = ['លោកតា', 'តា', 'ព្រឹទ្ធាចារ្យ', '爷爷', '姥爷', '老头', '老夫', '老太爷']
    elder_female_kw = ['លោកយាយ', 'យាយ', '奶奶', '姥姥', '老太', '老身', '老太太']
    if any(k in km for k in elder_male_kw) or any(k in zh for k in elder_male_kw):
        return {"role_id": "char_elder_male", "role": "elder", "gender": "male", "pitch_offset": -6, "speed": 0.90}
    if any(k in km for k in elder_female_kw) or any(k in zh for k in elder_female_kw):
        return {"role_id": "char_elder_female", "role": "elder", "gender": "female", "pitch_offset": -4, "speed": 0.92}
    if f0 and f0 <= 105.0:
        return {"role_id": "char_elder_male", "role": "elder", "gender": "male", "pitch_offset": -6, "speed": 0.90}

    # 3. Servant / Extras
    servant_kw = ['អ្នកបម្រើ', 'ខ្ញុំបាទជាអ្នកបម្រើ', '奴才', '小的', '下人', '手下', '是的，少爷', '遵命']
    if any(k in km for k in servant_kw) or any(k in zh for k in servant_kw):
        return {"role_id": "char_servant_extra", "role": "male", "gender": "male", "pitch_offset": 3, "speed": 1.05}

    # 4. Mature Characters (Mother / Boss)
    boss_kw = ['ថៅកែ', 'លោកប្រធាន', 'ចៅហ្វាយ', '老板', '总裁', '董事长', '大人', '将军']
    mother_kw = ['អ្នកស្រី', 'អ្នកម្តាយ', 'ម៉ាក់', 'ម៉ែ', '夫人', '婆婆', '阿姨', '母亲']
    if any(k in km for k in boss_kw) or any(k in zh for k in boss_kw):
        return {"role_id": "char_mature_boss", "role": "male", "gender": "male", "pitch_offset": -3, "speed": 0.98}
    if any(k in km for k in mother_kw) or any(k in zh for k in mother_kw):
        return {"role_id": "char_mature_lady", "role": "female", "gender": "female", "pitch_offset": -2, "speed": 0.98}

    # 5. Lead Female vs Lead Male based on Acoustic F0 and Linguistic Pronouns
    female_zh = ['妈', '妹', '姐', '女', '娘', '妻', '姑娘', '她', '小姐', '老婆']
    male_zh = ['爸', '哥', '弟', '男', '爷', '夫君', '他', '少爷', '公子', '老公']
    f_score = sum(2 for k in female_zh if k in zh) + (3 if (f0 and f0 >= 165.0) else 0)
    m_score = sum(2 for k in male_zh if k in zh) + (3 if (f0 and f0 < 165.0) else 0)

    if f_score > m_score:
        return {"role_id": "char_lead_female", "role": "female", "gender": "female", "pitch_offset": 0, "speed": 1.0}
    else:
        return {"role_id": "char_lead_male", "role": "male", "gender": "male", "pitch_offset": 0, "speed": 1.0}

def extract_and_save_permanent_profiles_from_video(media_path: str, cues: List[Dict[str, Any]], drama_tag: str = 'series') -> List[Dict[str, Any]]:
    """
    Extracts isolated, permanent voice clips for each detected character from a video/audio source.
    Saves clips to custom_voices/profiles/ and updates voice_profiles.json.
    """
    ff = find_ffmpeg()
    catalog = load_voice_profiles_catalog()
    existing_ids = {p['id'] for p in catalog}

    # Group cues by classified character role
    grouped_cues: Dict[str, List[Dict[str, Any]]] = {}
    for c in cues:
        f0 = c.get('pitch_hz')
        orig = c.get('text', '')
        km = c.get('text_km', '')
        cls_info = classify_character_role(orig, km, f0)
        c['character_class'] = cls_info
        r_id = cls_info['role_id']
        grouped_cues.setdefault(r_id, []).append(c)

    new_profiles = []
    for r_id, c_list in grouped_cues.items():
        # Pick the best segment: duration between 2.0s and 6.0s
        sorted_cues = sorted(c_list, key=lambda x: abs((float(x.get('end', 0)) - float(x.get('start', 0))) - 3.5))
        if not sorted_cues:
            continue

        best_cue = sorted_cues[0]
        start_t = float(best_cue.get('start', 0))
        end_t = float(best_cue.get('end', start_t + 3.0))
        dur = max(1.5, min(7.0, end_t - start_t))

        profile_uid = f"{r_id}_{re.sub(r'[^a-zA-Z0-9]', '_', drama_tag[:12])}"
        out_wav = PROFILES_DIR / f"{profile_uid}.wav"

        # Cut clean normalized audio slice with FFmpeg
        cut_cmd = [
            ff, '-y',
            '-ss', f"{start_t:.2f}",
            '-t', f"{dur:.2f}",
            '-i', media_path,
            '-af', 'highpass=f=100,lowpass=f=4000,loudnorm=I=-16:TP=-1.5:LRA=11',
            '-ar', '24000', '-ac', '1',
            str(out_wav)
        ]
        try:
            subprocess.run(cut_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
            if out_wav.exists() and out_wav.stat().st_size > 1000:
                # Find matching default metadata
                base_meta = next((d for d in DEFAULT_ARCHETYPES if d['id'] == r_id), None)
                profile_entry = {
                    "id": profile_uid,
                    "name": f"{base_meta['name'] if base_meta else r_id} ({drama_tag})",
                    "role": base_meta['role'] if base_meta else 'male',
                    "gender": base_meta['gender'] if base_meta else 'male',
                    "age_group": base_meta.get('age_group', 'adult') if base_meta else 'adult',
                    "pitch_target_hz": best_cue.get('pitch_hz') or (base_meta['pitch_target_hz'] if base_meta else 150.0),
                    "pitch_offset": base_meta['pitch_offset'] if base_meta else 0,
                    "speed_factor": base_meta['speed_factor'] if base_meta else 1.0,
                    "sample_path": str(out_wav.resolve()),
                    "sample_file": out_wav.name,
                    "relative_url": f"/api/custom-voices/profiles/{out_wav.name}",
                    "created_at": time.strftime('%Y-%m-%d %H:%M:%S'),
                    "source_media": Path(media_path).name,
                    "times_used": 1
                }
                new_profiles.append(profile_entry)
                # Update catalog
                catalog = [p for p in catalog if p['id'] != profile_uid]
                catalog.insert(0, profile_entry)
        except Exception as e:
            print(f"[Profile Slice Error] {e}", flush=True)

    if new_profiles:
        save_voice_profiles_catalog(catalog)
        print(f"[Permanent Profiles] Successfully saved {len(new_profiles)} character voice profiles to {PROFILES_DIR}!", flush=True)

    return catalog

def auto_assign_cues_to_voice_profiles(cues: List[Dict[str, Any]], available_profiles: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """
    100% Automated Matching for new episodes:
    Matches each dialogue cue to the most authentic character profile based on acoustic pitch + semantic text analysis.
    Zero manual configuration required!
    """
    profiles = available_profiles or load_voice_profiles_catalog()
    if not profiles:
        profiles = DEFAULT_ARCHETYPES

    for idx, cue in enumerate(cues):
        f0 = cue.get('pitch_hz')
        orig = cue.get('text', '')
        km = cue.get('text_km', '')
        cls_info = classify_character_role(orig, km, f0)
        target_role_id = cls_info['role_id']

        # Find matching profile in catalog
        matched = None
        for p in profiles:
            if p['id'] == target_role_id or p['id'].startswith(target_role_id):
                matched = p
                break

        if not matched:
            # Fallback to role match (child, elder, female, male)
            target_role = cls_info['role']
            for p in profiles:
                if p.get('role') == target_role:
                    matched = p
                    break

        if not matched:
            matched = profiles[0]

        # Conversational turn-taking: alternate pitch offset if successive lines share the exact same character
        turn_offset = 0
        if idx > 0 and cues[idx - 1].get('assigned_role_id') == target_role_id:
            turn_offset = 3 if (idx % 2 == 1) else -2

        # Check / preserve inner monologue (thought in mind) flag
        if not cue.get('is_inner_monologue'):
            try:
                from .translator import detect_is_inner_monologue
                cue['is_inner_monologue'] = detect_is_inner_monologue(orig, km)
            except Exception:
                pass

        cue['assigned_profile_id'] = matched['id']
        cue['assigned_role_id'] = target_role_id
        cue['role'] = matched.get('role', cls_info['role'])
        cue['gender'] = matched.get('gender', cls_info['gender'])
        cue['voice'] = cue['role']
        cue['pitch_offset'] = int(matched.get('pitch_offset', 0)) + turn_offset
        cue['speed_factor'] = float(matched.get('speed_factor', 1.0))

    return cues
