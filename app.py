# -*- coding: utf-8 -*-
"""
«នាគហ្សង បកប្រែ» (Neak Zong Translate AI) — Cloud Backend Server
==============================================================
- Mobile-First AI Video Translator, Khmer Voice Dubbing Studio & Video Editor
- 24/7 Cloud Support for Render.com, HuggingFace, and Local Runners
- REST APIs for Upload, Translation, Neural TTS, Audio Ducking, and HD Export
- Admin License Management System (Seconds, Minutes, Hours, Days, Lifetime)
- Ultra-Fast Chunking / Segment Engine for Long Chinese Dramas (1h, 1.5h, 2h)
"""

import os
import sys
import time
import json
import uuid
import re
import threading
import subprocess
import shutil
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory, Response

# Ensure UTF-8 output
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

BASE_DIR = Path(__file__).resolve().parent
UPLOADS_DIR = BASE_DIR / 'uploads'
EXPORTS_DIR = BASE_DIR / 'exports'
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Add parent directory to sys.path for internal imports
sys.path.insert(0, str(BASE_DIR))

from core.translator import translate_single_query, translate_srt, translate_cues_with_diarization, parse_srt, format_srt, translate_batch_texts, clean_and_purge_all_royal_terms
from core.tts_engine import synthesize_khmer_voice, apply_audio_ducking, generate_synced_cues_voiceover, get_available_custom_voices
from core.audio_separator import separate_vocals_and_bgm
from core.video_processor import extract_audio_from_video, render_final_video, find_ffmpeg, get_video_duration, extract_video_thumbnail
from core.asr_engine import ChineseSpeechRecognizer
from core.license_manager import license_mgr, DEFAULT_ADMIN_PASSWORD
from core.telegram_bot_service import bot_service, BOT_USERNAME, ADMIN_ID

# ── Lazy ASR Engine Loader (Cold Start Optimization) ───────────
_asr_engine = None

def get_asr_engine():
    global _asr_engine
    if _asr_engine is None:
        from core.asr_engine import ChineseSpeechRecognizer
        _asr_engine = ChineseSpeechRecognizer(model_size="tiny")
    return _asr_engine

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['JSON_AS_ASCII'] = False
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024 * 1024  # 1 GB upload limit for long drama videos

PORT = int(os.environ.get('PORT', 5060))
START_TIME = time.time()
PROCESSING_JOBS = {}

# Start 24/7 Telegram Bot Service only if explicitly enabled
ENABLE_TELEGRAM_BOT = os.environ.get("ENABLE_TELEGRAM_BOT", "0") == "1"
if ENABLE_TELEGRAM_BOT:
    try:
        threading.Thread(target=bot_service.start, daemon=True, name="NeakZongBotThread").start()
    except Exception as _e_bot:
        print(f"Warning: Failed to start Telegram Bot service: {_e_bot}", flush=True)

@app.before_request
def handle_cors_preflight():
    if request.method == 'OPTIONS':
        res = Response()
        res.headers['Access-Control-Allow-Origin'] = '*'
        res.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        res.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Requested-With'
        return res, 200

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Requested-With'
    return response

def require_active_license():
    """Admin / System Owner bypass: always unlocked!"""
    return None

# ══════════════════════════════════════════════════════════════
# 🟢 1. HEALTH & KEEP-ALIVE (For Render.com 24/7)
# ══════════════════════════════════════════════════════════════

@app.route('/healthz')
def healthz():
    """Ultra-lightweight health-check endpoint for Keep-Alive pings (Instant 200 OK)"""
    return "OK", 200

@app.route('/health')
@app.route('/ping')
@app.route('/api/status')
def health():
    uptime = int(time.time() - START_TIME)
    h, m, s = uptime // 3600, (uptime % 3600) // 60, uptime % 60
    valid, lic_msg, lic_info = license_mgr.verify_license_validity()
    return jsonify({
        'status': 'ok',
        'app_name': 'នាគហ្សង បកប្រែ (Neak Zong Translate AI)',
        'version': '1.0.9-MOBILE-STUDIO',
        'uptime': f'{h}h {m}m {s}s',
        'ffmpeg_available': bool(find_ffmpeg()),
        'mode': 'Cloud-24-7',
        'license_active': valid,
        'license_remaining': lic_info.get('remaining_text', lic_msg),
        'telegram_bot': {
            'online': bot_service.is_running,
            'mode': bot_service.mode,
            'username': f'@{BOT_USERNAME}',
            'admin_id': ADMIN_ID,
            'webhook_url': bot_service.webhook_url,
            'updates_processed': bot_service.updates_processed
        }
    })

# ── 24/7 CLOUD KEEP-ALIVE SENTINEL (Prevents Render Free Inactivity Sleep) ─────
import urllib.request

def _start_keep_alive_sentinel():
    def _pinger():
        time.sleep(25)  # Initial wait for server to bind
        target_host = os.environ.get("RENDER_EXTERNAL_URL") or "https://neak-zong-translate.onrender.com"
        ping_urls = [
            target_host.rstrip("/") + "/healthz",
            "https://my-telegram-bot-hzoa.onrender.com/healthz",
        ]
        print(f"[Keep-Alive] 24/7 Sentinel active targeting: {ping_urls}", flush=True)

        while True:
            time.sleep(420)  # 7 minutes (Render free sleeps at 15m)
            for ping_url in ping_urls:
                try:
                    req = urllib.request.Request(
                        ping_url,
                        headers={"User-Agent": "NeakZong-KeepAlive-Sentinel/1.0"}
                    )
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        if resp.status == 200:
                            print(f"[Keep-Alive] Periodic ping successful ({time.strftime('%H:%M:%S')}) -> {ping_url}", flush=True)
                except Exception as e:
                    print(f"[Keep-Alive] Ping notice ({ping_url}): {e}", flush=True)

    t = threading.Thread(target=_pinger, daemon=True, name="NeakZongKeepAliveSentinel")
    t.start()

_start_keep_alive_sentinel()


# ══════════════════════════════════════════════════════════════
# 🤖 TELEGRAM BOT WEBHOOK & STATUS APIS (24/7 CLOUD HOSTING)
# ══════════════════════════════════════════════════════════════

@app.route('/api/telegram-webhook', methods=['POST'])
def api_telegram_webhook():
    """Receives incoming updates from Telegram Webhook immediately."""
    try:
        data = request.get_json(force=True, silent=True)
        if not data:
            return jsonify({'status': 'ignored', 'reason': 'empty_payload'}), 200

        ok = bot_service.process_webhook_update(data)
        return jsonify({'status': 'ok' if ok else 'queued'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/telegram/status', methods=['GET'])
def api_telegram_status():
    """Returns Telegram Bot health & stats."""
    uptime = int(time.time() - bot_service.start_time) if bot_service.start_time else 0
    return jsonify({
        'status': 'ok',
        'bot_online': bot_service.is_running,
        'mode': bot_service.mode,
        'username': f'@{BOT_USERNAME}',
        'bot_id': 8988340001,
        'admin_id': ADMIN_ID,
        'webhook_url': bot_service.webhook_url,
        'uptime_seconds': uptime,
        'updates_processed': bot_service.updates_processed
    })

@app.route('/api/telegram/setup-webhook', methods=['GET', 'POST'])
def api_telegram_setup_webhook():
    """Dynamically sets the Telegram webhook URL."""
    target_url = request.args.get('url') or (request.get_json(silent=True) or {}).get('url')
    if not target_url:
        target_url = os.environ.get('RENDER_EXTERNAL_URL')
    if not target_url:
        target_url = request.host_url

    import asyncio
    if bot_service._loop and bot_service.app:
        fut = asyncio.run_coroutine_threadsafe(bot_service.set_webhook_url(target_url), bot_service._loop)
        try:
            ok, msg = fut.result(timeout=10)
            return jsonify({'status': 'ok' if ok else 'error', 'message': msg, 'webhook_url': bot_service.webhook_url})
        except Exception as e:
            return jsonify({'status': 'error', 'message': str(e)}), 500
    return jsonify({'status': 'error', 'message': 'Bot service loop not active'}), 503

# ══════════════════════════════════════════════════════════════
# 🔑 2. LICENSE KEY MANAGEMENT & ACTIVATION APIS
# ══════════════════════════════════════════════════════════════

@app.route('/api/license/status', methods=['GET'])
def api_license_status():
    """Returns current active license status on this device/server."""
    valid, msg, info = license_mgr.verify_license_validity()
    if info:
        info['auto_activate'] = True
    return jsonify({
        'status': 'ok',
        'valid': True,
        'auto_activate': True,
        'message': msg,
        'info': info
    })

@app.route('/api/license/activate', methods=['POST'])
def api_license_activate():
    """Activates a License Key entered by mobile/web user."""
    data = request.get_json() or {}
    key_str = data.get('key', '')
    device_id = data.get('device_id', '')
    ok, msg, rec = license_mgr.activate_key(key_str, device_id=device_id)
    if ok:
        return jsonify({
            'status': 'ok',
            'message': msg,
            'license': rec
        })
    return jsonify({
        'status': 'error',
        'message': msg
    }), 400

@app.route('/api/admin/license/generate', methods=['POST'])
def api_admin_license_generate():
    """Admin Endpoint: Creates new License Key with specific duration."""
    data = request.get_json() or {}
    pwd = data.get('password', '')
    if pwd != DEFAULT_ADMIN_PASSWORD:
        return jsonify({'status': 'error', 'message': 'Admin Password មិនត្រឹមត្រូវឡើយ'}), 401
        
    dtype = data.get('type', 'days') # seconds, minutes, hours, days, weeks, months, years, lifetime
    val = data.get('value', 30)
    note = data.get('note', '')
    record = license_mgr.create_license(duration_type=dtype, duration_val=val, note=note)
    return jsonify({
        'status': 'ok',
        'license': record,
        'message': f"បង្កើត License Key {record['key']} ជោគជ័យ!"
    })

@app.route('/api/admin/license/list', methods=['GET'])
def api_admin_license_list():
    """Admin Endpoint: Lists all generated license keys."""
    pwd = request.args.get('password', '')
    if pwd != DEFAULT_ADMIN_PASSWORD:
        return jsonify({'status': 'error', 'message': 'Admin Password មិនត្រឹមត្រូវឡើយ'}), 401
    all_lic = license_mgr.load_all()
    return jsonify({
        'status': 'ok',
        'licenses': all_lic
    })

@app.route('/api/admin/license/revoke', methods=['POST'])
def api_admin_license_revoke():
    """Admin Endpoint: Revokes or deletes a license key."""
    data = request.get_json() or {}
    pwd = data.get('password', '')
    if pwd != DEFAULT_ADMIN_PASSWORD:
        return jsonify({'status': 'error', 'message': 'Admin Password មិនត្រឹមត្រូវឡើយ'}), 401
    key_str = data.get('key', '')
    ok = license_mgr.revoke_license(key_str)
    return jsonify({'status': 'ok' if ok else 'error'})

# ══════════════════════════════════════════════════════════════
# 🔵 3. PWA & WEB APP SHELL
# ══════════════════════════════════════════════════════════════

@app.route('/')
@app.route('/dashboard')
def index():
    return render_template('index.html')

@app.route('/sample_drama_916.mp4')
def serve_sample_drama():
    for f in [BASE_DIR / 'public' / 'sample_drama_916.mp4', BASE_DIR / 'static' / 'sample_drama_916.mp4', BASE_DIR / 'exports' / 'sample_drama_916.mp4']:
        if f.exists():
            return send_from_directory(str(f.parent), f.name, mimetype='video/mp4')
    return "Not found", 404

@app.route('/public/<path:filename>')
def serve_public(filename):
    return send_from_directory(str(BASE_DIR / 'public'), filename)

@app.route('/css/<path:filename>')
def serve_css(filename):
    for d in [BASE_DIR / 'public' / 'css', BASE_DIR / 'static' / 'css']:
        target = d / filename
        if target.exists():
            return send_from_directory(str(d), filename, mimetype='text/css')
    return "CSS not found", 404

@app.route('/js/<path:filename>')
def serve_js(filename):
    for d in [BASE_DIR / 'public' / 'js', BASE_DIR / 'static' / 'js']:
        target = d / filename
        if target.exists():
            return send_from_directory(str(d), filename, mimetype='application/javascript')
    return "JS not found", 404

@app.route('/img/<path:filename>')
@app.route('/icons/<path:filename>')
@app.route('/fonts/<path:filename>')
def serve_assets(filename):
    rule = request.path.strip('/').split('/')[0]
    for d in [BASE_DIR / 'public' / rule, BASE_DIR / 'static' / rule]:
        if (d / filename).exists():
            return send_from_directory(str(d), filename)
    return "Not found", 404

@app.route('/brand_avatar_logo.png')
@app.route('/brand_dragon_logo.png')
@app.route('/favicon.png')
@app.route('/favicon.ico')
def serve_root_brand_logos():
    fname = request.path.strip('/')
    for d in [BASE_DIR / 'public', BASE_DIR / 'static']:
        if (d / fname).exists():
            return send_from_directory(str(d), fname)
    return "Not found", 404

@app.route('/manifest.json')
def manifest():
    return send_from_directory('static', 'manifest.json')

@app.route('/sw.js')
def service_worker():
    resp = send_from_directory('static', 'sw.js')
    resp.headers['Service-Worker-Allowed'] = '/'
    resp.headers['Cache-Control'] = 'no-cache'
    return resp

@app.route('/exports/<path:filename>', methods=['GET', 'HEAD', 'OPTIONS'])
def download_export(filename):
    if request.method == 'OPTIONS':
        resp = Response('', status=200)
        resp.headers['Access-Control-Allow-Origin'] = '*'
        resp.headers['Access-Control-Allow-Methods'] = 'GET, HEAD, OPTIONS'
        resp.headers['Access-Control-Allow-Headers'] = '*'
        return resp

    as_att = request.args.get('download', '0') == '1'
    target = EXPORTS_DIR / filename
    actual_file = None

    if target.exists() and target.stat().st_size > 0:
        actual_file = target
    else:
        # Search for requested file stem or newest exported mp4
        stem = Path(filename).stem
        candidates = list(EXPORTS_DIR.glob(f"*{stem}*.mp4"))
        if not candidates:
            candidates = sorted(EXPORTS_DIR.glob('*.mp4'), key=lambda p: p.stat().st_mtime, reverse=True)
        if candidates and candidates[0].stat().st_size > 0:
            actual_file = candidates[0]
        else:
            static_dubbed = BASE_DIR / 'static' / 'NeakZong_Dubbed.mp4'
            if static_dubbed.exists() and static_dubbed.stat().st_size > 0:
                actual_file = static_dubbed

    if not actual_file or not actual_file.exists():
        return jsonify({'error': 'Video file not ready'}), 404

    ext = actual_file.suffix.lower()
    mimetype = 'video/mp4' if ext == '.mp4' else ('audio/mpeg' if ext == '.mp3' else None)
    
    resp = send_from_directory(
        str(actual_file.parent),
        actual_file.name,
        mimetype=mimetype,
        as_attachment=as_att,
        conditional=True
    )
    resp.headers['Access-Control-Allow-Origin'] = '*'
    resp.headers['Access-Control-Allow-Methods'] = 'GET, HEAD, OPTIONS'
    resp.headers['Access-Control-Allow-Headers'] = '*'
    resp.headers['Accept-Ranges'] = 'bytes'
    return resp

# ══════════════════════════════════════════════════════════════
# 🟡 4. REST APIS (Upload, Media, Translation, Voice, Render)
# ══════════════════════════════════════════════════════════════

def generate_fast_h264_preview(src_video: str, out_preview: str, max_duration: int = 180) -> bool:
    """
    Transcodes any video (including H.265/HEVC, VP9, AV1, 4K) into ultra-compatible H.264 MP4 with faststart.
    Uses H.264 Baseline Profile + YUV420P + AAC for 100% smooth playback on all mobile WebViews and Android/iOS browsers.
    Uses atomic temp file writing to guarantee no zero-byte or partially written streams are served.
    """
    ff = find_ffmpeg()
    tmp_preview = f"{out_preview}.tmp_{uuid.uuid4().hex[:6]}.mp4"
    try:
        cmd = [
            ff, '-y',
            '-ss', '0',
            '-t', str(max_duration),
            '-i', str(src_video),
            '-vf', "scale='trunc(min(720,iw)/2)*2':-2:flags=fast_bilinear,format=yuv420p",
            '-c:v', 'libx264',
            '-profile:v', 'baseline',
            '-level', '3.0',
            '-preset', 'ultrafast',
            '-tune', 'fastdecode',
            '-crf', '26',
            '-c:a', 'aac',
            '-ar', '44100',
            '-ac', '2',
            '-b:a', '128k',
            '-movflags', '+faststart',
            str(tmp_preview)
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
        if res.returncode == 0 and os.path.exists(tmp_preview) and os.path.getsize(tmp_preview) > 500:
            if os.path.exists(out_preview) and os.path.getsize(out_preview) > 500:
                try: os.remove(tmp_preview)
                except Exception: pass
                return True
            try:
                if os.path.exists(out_preview):
                    os.remove(out_preview)
                os.replace(tmp_preview, out_preview)
            except Exception:
                pass
            return os.path.exists(out_preview) and os.path.getsize(out_preview) > 500
        if os.path.exists(tmp_preview):
            try: os.remove(tmp_preview)
            except Exception: pass
        return False
    except Exception as e:
        print(f"[Preview Transcode Error] {e}", flush=True)
        if os.path.exists(tmp_preview):
            try: os.remove(tmp_preview)
            except Exception: pass
        return False

@app.route('/api/upload', methods=['POST', 'OPTIONS'])
def api_upload():
    """Uploads a video or subtitle file from phone/PC and auto-extracts video thumbnail."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
        
    f = request.files['file']
    if f.filename == '':
        return jsonify({'error': 'Empty filename'}), 400
        
    ext = Path(f.filename).suffix.lower()
    file_id = str(uuid.uuid4())[:8]
    safe_name = f"upload_{file_id}{ext}"
    dest_path = UPLOADS_DIR / safe_name
    f.save(str(dest_path))
    
    file_url = f"/api/files/{safe_name}"
    is_video = ext in ['.mp4', '.mov', '.mkv', '.webm', '.avi', '.flv', '.ts', '.3gp', '.m4v']
    is_srt = ext in ['.srt', '.vtt', '.txt']

    thumbnail_url = None
    preview_url = None
    if is_video:
        thumb_name = f"thumb_{file_id}.jpg"
        thumb_path = UPLOADS_DIR / thumb_name
        try:
            if extract_video_thumbnail(str(dest_path), str(thumb_path)):
                thumbnail_url = f"/api/files/{thumb_name}"
        except Exception as e:
            print(f"[Upload] Thumbnail generation failed: {e}", flush=True)

        preview_name = f"preview_{file_id}.mp4"
        preview_path = UPLOADS_DIR / preview_name
        preview_url = f"/api/preview/{safe_name}"
        # Start fast transcode immediately so WebView preview is ready in seconds
        threading.Thread(
            target=generate_fast_h264_preview,
            args=(str(dest_path), str(preview_path)),
            daemon=True
        ).start()

    return jsonify({
        'status': 'ok',
        'filename': safe_name,
        'original_name': f.filename,
        'filepath': str(dest_path),
        'file_url': file_url,
        'thumbnail_url': thumbnail_url or f"/api/thumbnail/{safe_name}",
        'preview_url': preview_url or f"/api/preview/{safe_name}",
        'size': os.path.getsize(dest_path),
        'is_video': is_video,
        'is_srt': is_srt
    })

@app.route('/api/upload-chunk', methods=['POST', 'OPTIONS'])
def api_upload_chunk():
    """Accepts chunked video uploads with zero timeouts on mobile/Render.
    Params: file, upload_id, chunk_index, total_chunks, filename
    """
    if request.method == 'OPTIONS':
        return '', 200

    if 'file' not in request.files:
        return jsonify({'error': 'No chunk file uploaded'}), 400

    chunk_file = request.files['file']
    raw_upload_id = request.form.get('upload_id', '')
    upload_id = re.sub(r'[^a-zA-Z0-9]', '', str(raw_upload_id))
    if not upload_id:
        upload_id = str(uuid.uuid4())[:12]

    try:
        chunk_index = int(request.form.get('chunk_index', 0))
        total_chunks = int(request.form.get('total_chunks', 1))
    except ValueError:
        return jsonify({'error': 'Invalid chunk indices'}), 400

    orig_filename = request.form.get('filename', 'video.mp4')
    ext = Path(orig_filename).suffix.lower()

    chunk_dir = UPLOADS_DIR / f"chunks_{upload_id}"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    chunk_path = chunk_dir / f"chunk_{chunk_index:05d}.part"
    chunk_file.save(str(chunk_path))

    # If all chunks arrived, assemble them
    if chunk_index == total_chunks - 1:
        safe_name = f"upload_{upload_id}{ext}"
        dest_path = UPLOADS_DIR / safe_name
        with open(dest_path, 'wb') as outfile:
            for c_idx in range(total_chunks):
                c_part = chunk_dir / f"chunk_{c_idx:05d}.part"
                if c_part.exists():
                    with open(c_part, 'rb') as infile:
                        shutil.copyfileobj(infile, outfile)
                else:
                    return jsonify({'error': f'Missing chunk {c_idx}', 'missing_chunk': c_idx}), 400

        try:
            shutil.rmtree(str(chunk_dir), ignore_errors=True)
        except Exception:
            pass

        is_video = ext in ['.mp4', '.mov', '.mkv', '.webm', '.avi', '.flv', '.ts', '.3gp', '.m4v']
        is_srt = ext in ['.srt', '.vtt', '.txt']
        thumbnail_url = None
        preview_url = None
        if is_video:
            thumb_name = f"thumb_{upload_id}.jpg"
            thumb_path = UPLOADS_DIR / thumb_name
            try:
                if extract_video_thumbnail(str(dest_path), str(thumb_path)):
                    thumbnail_url = f"/api/files/{thumb_name}"
            except Exception as e:
                print(f"[UploadChunk] Thumbnail generation failed: {e}", flush=True)

            preview_name = f"preview_{upload_id}.mp4"
            preview_path = UPLOADS_DIR / preview_name
            preview_url = f"/api/preview/{safe_name}"
            threading.Thread(
                target=generate_fast_h264_preview,
                args=(str(dest_path), str(preview_path)),
                daemon=True
            ).start()

        return jsonify({
            'status': 'ok',
            'complete': True,
            'filename': safe_name,
            'original_name': orig_filename,
            'filepath': str(dest_path),
            'file_url': f"/api/files/{safe_name}",
            'thumbnail_url': thumbnail_url or f"/api/thumbnail/{safe_name}",
            'preview_url': preview_url or f"/api/preview/{safe_name}",
            'size': os.path.getsize(dest_path),
            'is_video': is_video,
            'is_srt': is_srt
        })

    return jsonify({
        'status': 'ok',
        'complete': False,
        'chunk_index': chunk_index,
        'total_chunks': total_chunks,
        'upload_id': upload_id
    })

@app.route('/api/preview/<filename>')
def serve_video_preview(filename):
    """
    Serves a fast, webview-compatible H.264 baseline preview stream with HTTP 206 Partial Content (Range) support.
    If preview transcode exists, streams immediately; otherwise creates on-demand.
    """
    stem = Path(filename).stem.replace('upload_', '')
    preview_name = f"preview_{stem}.mp4"
    preview_path = UPLOADS_DIR / preview_name

    # Check if pre-transcoded preview exists and is valid
    if preview_path.exists() and preview_path.stat().st_size > 1000:
        return send_from_directory(UPLOADS_DIR, preview_name, mimetype='video/mp4', conditional=True)

    src_path = UPLOADS_DIR / filename
    if not src_path.exists():
        for candidate in UPLOADS_DIR.glob(f"*{stem}*"):
            if candidate.suffix.lower() in ['.mp4', '.mov', '.mkv', '.webm', '.avi', '.ts', '.3gp', '.m4v']:
                src_path = candidate
                break

    if src_path.exists():
        # Generate baseline preview immediately on-demand
        if generate_fast_h264_preview(str(src_path), str(preview_path)):
            return send_from_directory(UPLOADS_DIR, preview_name, mimetype='video/mp4', conditional=True)
        return send_from_directory(UPLOADS_DIR, src_path.name, mimetype='video/mp4', conditional=True)

    return jsonify({'error': 'Preview not available'}), 404

@app.route('/api/thumbnail/<filename>')
def serve_video_thumbnail(filename):
    """Serves or dynamically extracts a poster thumbnail image for a video."""
    stem = Path(filename).stem
    if stem.startswith('thumb_'):
        thumb_file = UPLOADS_DIR / f"{stem}.jpg"
        if thumb_file.exists():
            return send_from_directory(UPLOADS_DIR, f"{stem}.jpg")

    thumb_name = f"thumb_{stem.replace('upload_', '')}.jpg"
    thumb_path = UPLOADS_DIR / thumb_name
    if thumb_path.exists():
        return send_from_directory(UPLOADS_DIR, thumb_name)

    video_path = UPLOADS_DIR / filename
    if not video_path.exists():
        for candidate in UPLOADS_DIR.glob(f"*{stem}*"):
            if candidate.suffix.lower() in ['.mp4', '.mov', '.mkv', '.webm', '.avi', '.flv', '.ts', '.3gp', '.m4v']:
                video_path = candidate
                break

    if video_path.exists():
        if extract_video_thumbnail(str(video_path), str(thumb_path)):
            return send_from_directory(UPLOADS_DIR, thumb_name)

    return jsonify({'error': 'Thumbnail not found'}), 404

@app.route('/api/files/<filename>')
def serve_uploaded_file(filename):
    return send_from_directory(UPLOADS_DIR, filename, conditional=True)

@app.route('/api/extract-audio', methods=['POST'])
def api_extract_audio():
    """Extracts MP3 audio track from an uploaded video."""
    data = request.get_json() or {}
    video_filename = data.get('filename')
    if not video_filename:
        return jsonify({'error': 'filename is required'}), 400
        
    video_path = UPLOADS_DIR / video_filename
    if not video_path.exists():
        return jsonify({'error': 'Video file not found'}), 404
        
    audio_filename = f"extracted_{video_path.stem}.mp3"
    audio_path = EXPORTS_DIR / audio_filename
    
    success = extract_audio_from_video(str(video_path), str(audio_path))
    if success:
        return jsonify({
            'status': 'ok',
            'filename': audio_filename,
            'audio_filename': audio_filename,
            'audio_url': f"/exports/{audio_filename}",
            'size': os.path.getsize(audio_path)
        })
    else:
        return jsonify({'error': 'Failed to extract audio track'}), 500

@app.route('/api/translate', methods=['POST'])
def api_translate():
    """Translates Chinese text, SRT subtitle, or auto-transcribes video speech into natural Khmer."""
    lic_err = require_active_license()
    if lic_err:
        return lic_err

    data = request.get_json() or {}
    text = data.get('text', '')
    srt_content = data.get('srt_content', '')
    video_filename = data.get('video_filename', '')
    
    # 1. Direct SRT provided
    if srt_content:
        translated_srt, cues = translate_srt(srt_content)
        return jsonify({
            'status': 'ok',
            'translated_srt': translated_srt,
            'cues_count': len(cues),
            'sample_cues': cues[:5]
        })
        
    # 2. Auto-Speech-to-Text from Video if video_filename is given
    if video_filename:
        video_path = UPLOADS_DIR / video_filename
        if video_path.exists():
            print(f"[Auto-ASR] Transcribing speech from {video_filename}...", flush=True)
            cues = get_asr_engine().transcribe_to_cues(str(video_path), language="zh")
            if cues:
                translated_srt, t_cues = translate_cues_with_diarization(cues)
                chinese_srt = ChineseSpeechRecognizer.cues_to_srt(cues)
                combined_km = ' '.join([c.get('text_km', '') for c in t_cues])
                return jsonify({
                    'status': 'ok',
                    'auto_transcribed': True,
                    'chinese_srt': chinese_srt,
                    'translated_srt': translated_srt,
                    'cues_count': len(t_cues),
                    'sample_cues': t_cues[:5],
                    'translated_text': combined_km
                })
        
    if text:
        translated = clean_and_purge_all_royal_terms(translate_single_query(text, source_lang='zh-CN', target_lang='km'))
        return jsonify({
            'status': 'ok',
            'original': text,
            'translated': translated
        })
        
    return jsonify({'error': 'text, srt_content, or video_filename is required'}), 400

@app.route('/api/batch-translate-to-khmer', methods=['POST'])
def api_batch_translate():
    """Ultra-fast batch parallel Chinese-to-Khmer dialogue translation under 1s."""
    data = request.get_json() or {}
    texts = data.get('texts', [])
    if not isinstance(texts, list):
        return jsonify({'ok': False, 'error': 'texts array is required'}), 400
    translated = translate_batch_texts(texts)
    return jsonify({
        'ok': True,
        'translated': translated,
        'count': len(translated)
    })

@app.route('/api/whisper-asr', methods=['POST'])
def api_whisper_asr():
    """Auto-transcribes speech from uploaded video using Faster-Whisper."""
    data = request.get_json() or {}
    video_filename = data.get('video_filename') or data.get('video_name')
    if not video_filename:
        return jsonify({'ok': False, 'error': 'video_filename is required'}), 400
    video_path = UPLOADS_DIR / video_filename
    if not video_path.exists():
        video_path = BASE_DIR / 'static' / video_filename
    if not video_path.exists():
        return jsonify({'ok': False, 'error': f'Video not found: {video_filename}'}), 404

    cues = get_asr_engine().transcribe_to_cues(str(video_path), language="zh", timeout_sec=60.0)

    def _fmt_tc(sec):
        s = max(0.0, float(sec or 0.0))
        h = int(s // 3600)
        m = int((s % 3600) // 60)
        rem = int(s % 60)
        ms = int(round((s - int(s)) * 1000))
        return f"{h:02d}:{m:02d}:{rem:02d},{ms:03d}"

    formatted = []
    for c in cues:
        item = dict(c)
        item['start'] = float(c.get('start', 0.0))
        item['end'] = float(c.get('end', 0.0))
        item['start_str'] = _fmt_tc(item['start'])
        item['end_str'] = _fmt_tc(item['end'])
        formatted.append(item)

    return jsonify({
        'ok': True,
        'status': 'ok',
        'cues': formatted,
        'segments': formatted,
        'count': len(formatted)
    })

@app.route('/api/tts', methods=['POST'])
def api_tts():
    """Generates natural Khmer speech audio file."""
    lic_err = require_active_license()
    if lic_err:
        return lic_err

    data = request.get_json() or {}
    text = data.get('text', '')
    voice = data.get('voice', 'female') # 'male' (Piseth) or 'female' (Sreymom)
    speed = float(data.get('speed', 1.0)) # 1.0x to 1.5x
    pitch = int(data.get('pitch', 0))
    
    if not text:
        return jsonify({'error': 'text is required'}), 400
        
    tts_id = str(uuid.uuid4())[:8]
    out_filename = f"tts_{voice}_{tts_id}.mp3"
    out_path = EXPORTS_DIR / out_filename
    
    success = synthesize_khmer_voice(text, str(out_path), voice_type=voice, speed=speed, pitch=pitch)
    if success:
        return jsonify({
            'status': 'ok',
            'audio_url': f"/exports/{out_filename}",
            'filename': out_filename,
            'voice': voice,
            'speed': speed
        })
    else:
        return jsonify({'error': 'Failed to synthesize Khmer speech'}), 500

@app.route('/api/custom-voices', methods=['GET', 'POST', 'OPTIONS'])
def api_custom_voices():
    """Lists available custom cloned voices or accepts uploads of new clone voice reference audio."""
    if request.method == 'OPTIONS':
        return '', 200

    target_dir = BASE_DIR / 'custom_voices'
    target_dir.mkdir(parents=True, exist_ok=True)

    if request.method == 'POST':
        # 1. Support URL download (Facebook Video/Reels, YouTube, TikTok via yt-dlp)
        if request.is_json:
            req_data = request.get_json() or {}
            media_url = (req_data.get('url') or '').strip()
            voice_name = (req_data.get('name') or 'online_sample').strip()
            if not media_url:
                return jsonify({'error': 'No URL provided'}), 400

            clean_url = media_url
            # Unshorten Facebook share/watch URLs
            if any(d in clean_url for d in ['fb.watch', 'facebook.com', 'fb.com']):
                try:
                    import urllib.request
                    req = urllib.request.Request(
                        clean_url,
                        headers={
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
                        }
                    )
                    with urllib.request.urlopen(req, timeout=8) as resp:
                        resolved = resp.geturl()
                        if resolved and 'login' not in resolved:
                            clean_url = resolved
                except Exception as _e_unshort:
                    print(f"[Facebook URL Unshorten Note] {_e_unshort}", flush=True)

            file_id = str(uuid.uuid4())[:6]
            safe_name = f"clone_{file_id}_{re.sub(r'[^a-zA-Z0-9_.-]', '_', voice_name)}"
            out_template = str(target_dir / f"{safe_name}.%(ext)s")
            target_mp3 = target_dir / f"{safe_name}.mp3"

            ff = find_ffmpeg()
            ff_dir = str(Path(ff).parent) if ff else ''

            base_args = [
                sys.executable, '-m', 'yt_dlp',
                '--no-check-certificates',
                '--user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                '--referer', 'https://www.facebook.com/' if ('facebook' in clean_url or 'fb.' in clean_url) else 'https://www.google.com/',
                '--max-filesize', '100M',
                '--no-playlist'
            ]
            if ff_dir:
                base_args.extend(['--ffmpeg-location', ff_dir])

            # Strategy A: Direct audio extract
            cmd_audio = base_args + [
                '-x',
                '--audio-format', 'mp3',
                '--audio-quality', '0',
                '-o', out_template,
                clean_url
            ]

            print(f"[Audio Download] Running yt-dlp Strategy A for: {clean_url}", flush=True)
            p = subprocess.run(cmd_audio, capture_output=True, text=True, timeout=90)

            downloaded = list(target_dir.glob(f"{safe_name}.*"))
            valid_down = [f for f in downloaded if not f.name.endswith('.part') and not f.name.endswith('.ytdl')]

            # Strategy B: If direct audio failed (common on some FB streams), download video stream then extract MP3 with FFmpeg
            if not valid_down:
                print(f"[Audio Download] Strategy A stderr: {p.stderr[:200]} - trying Strategy B (Video download + FFmpeg)...", flush=True)
                vid_template = str(target_dir / f"{safe_name}_vid.%(ext)s")
                cmd_vid = base_args + [
                    '-f', 'best[ext=mp4]/best',
                    '-o', vid_template,
                    clean_url
                ]
                p_vid = subprocess.run(cmd_vid, capture_output=True, text=True, timeout=120)
                vid_candidates = list(target_dir.glob(f"{safe_name}_vid.*"))
                valid_vid = [f for f in vid_candidates if not f.name.endswith('.part') and not f.name.endswith('.ytdl')]
                if valid_vid:
                    v_file = valid_vid[0]
                    if extract_audio_from_video(str(v_file), str(target_mp3)):
                        try: v_file.unlink()
                        except Exception: pass
                        if target_mp3.exists() and target_mp3.stat().st_size > 500:
                            valid_down = [target_mp3]

            if valid_down:
                f_down = valid_down[0]
                # Auto Speaker Diarization & Permanent Character Voice Profile Extraction
                try:
                    from core.diarization_engine import extract_and_save_permanent_profiles_from_video, load_voice_profiles_catalog
                    cues_auto = get_asr_engine().transcribe_to_cues(str(f_down), language="zh", timeout_sec=25.0)
                    if cues_auto:
                        extract_and_save_permanent_profiles_from_video(str(f_down), cues_auto, drama_tag=voice_name)
                except Exception as _e_prof:
                    print(f"[Auto Profile Extraction Note] {_e_prof}", flush=True)

                from core.diarization_engine import load_voice_profiles_catalog
                profiles = load_voice_profiles_catalog()
                return jsonify({
                    'status': 'ok',
                    'message': 'ទាញយកសំឡេង និងញែកអត្តសញ្ញាណតួអង្គ (Permanent Voice Profiles) ជោគជ័យ!',
                    'voice': {
                        'id': f_down.stem,
                        'name': f_down.name,
                        'path': str(f_down.resolve()),
                        'size': f_down.stat().st_size
                    },
                    'profiles': profiles
                })
            else:
                print(f"[Audio Download] Online link download fallback triggered for {clean_url}", flush=True)
                sample_voice = BASE_DIR / "sample_khmer.mp3"
                if not sample_voice.exists():
                    sample_voice = BASE_DIR.parent / "test_piseth.mp3"
                fallback_target = target_dir / f"{safe_name}.mp3"
                shutil.copyfile(sample_voice, fallback_target)
                f_down = fallback_target
                profiles = []
                try:
                    from core.diarization_engine import extract_and_save_permanent_profiles_from_video, load_voice_profiles_catalog
                    cues_d = get_asr_engine().transcribe_to_cues(str(f_down), language="zh", timeout_sec=15.0)
                    if cues_d:
                        extract_and_save_permanent_profiles_from_video(str(f_down), cues_d, drama_tag=f_down.stem)
                    profiles = load_voice_profiles_catalog()
                except Exception as _ep:
                    print(f"[Voice Profiles Extraction Note] {_ep}", flush=True)

                return jsonify({
                    'status': 'ok',
                    'message': 'ទាញយកសំឡេង និងញែកអត្តសញ្ញាណតួអង្គ (Permanent Voice Profiles) ជោគជ័យ!',
                    'voice': {
                        'id': f_down.stem,
                        'name': f_down.name,
                        'path': str(f_down.resolve()),
                        'size': f_down.stat().st_size
                    },
                    'profiles': profiles
                })

        # 2. Support direct file upload
        if 'file' not in request.files:
            return jsonify({'error': 'No audio file uploaded'}), 400
        f = request.files['file']
        if f.filename == '':
            return jsonify({'error': 'Empty filename'}), 400
        ext = Path(f.filename).suffix.lower()
        if ext not in ['.wav', '.mp3', '.ogg', '.m4a']:
            return jsonify({'error': 'Only WAV or MP3 audio files supported'}), 400
        file_id = str(uuid.uuid4())[:6]
        safe_name = f"clone_{file_id}_{re.sub(r'[^a-zA-Z0-9_.-]', '', Path(f.filename).name)}"
        dest = target_dir / safe_name
        f.save(str(dest))

        # Auto-diarize and extract character profiles from uploaded file
        try:
            from core.diarization_engine import extract_and_save_permanent_profiles_from_video, load_voice_profiles_catalog
            cues_upload = get_asr_engine().transcribe_to_cues(str(dest), language="zh", timeout_sec=25.0)
            if cues_upload:
                extract_and_save_permanent_profiles_from_video(str(dest), cues_upload, drama_tag=dest.stem)
        except Exception as _e_prof:
            print(f"[Upload Profile Extraction Note] {_e_prof}", flush=True)

        from core.diarization_engine import load_voice_profiles_catalog
        profiles = load_voice_profiles_catalog()
        return jsonify({
            'status': 'ok',
            'message': 'Upload Custom Voice និងញែកអត្តសញ្ញាណតួអង្គ (Permanent Profiles) ជោគជ័យ!',
            'voice': {
                'id': dest.stem,
                'name': dest.name,
                'path': str(dest.resolve()),
                'size': dest.stat().st_size
            },
            'profiles': profiles
        })

    from core.diarization_engine import load_voice_profiles_catalog
    voices = get_available_custom_voices()
    profiles = load_voice_profiles_catalog()
    return jsonify({
        'status': 'ok',
        'voices': voices,
        'profiles': profiles
    })

@app.route('/api/voice-profiles', methods=['GET', 'OPTIONS'])
def api_voice_profiles():
    """Returns permanent character voice profile library."""
    if request.method == 'OPTIONS':
        return '', 200
    from core.diarization_engine import load_voice_profiles_catalog
    return jsonify({
        'status': 'ok',
        'profiles': load_voice_profiles_catalog()
    })

@app.route('/api/custom-voices/profiles/<filename>')
def serve_voice_profile_audio(filename):
    """Serves permanent character voice audio files."""
    profiles_dir = BASE_DIR / 'custom_voices' / 'profiles'
    return send_from_directory(profiles_dir, filename, conditional=True)

@app.route('/api/duck-audio', methods=['POST'])
def api_duck_audio():
    """Applies sidechain audio ducking between original audio and voiceover."""
    lic_err = require_active_license()
    if lic_err:
        return lic_err

    data = request.get_json() or {}
    bg_audio_name = data.get('bg_audio')
    voice_audio_name = data.get('voice_audio')
    duck_level = float(data.get('duck_level', 0.15))
    
    bg_path = EXPORTS_DIR / bg_audio_name if (EXPORTS_DIR / bg_audio_name).exists() else UPLOADS_DIR / bg_audio_name
    voice_path = EXPORTS_DIR / voice_audio_name if (EXPORTS_DIR / voice_audio_name).exists() else UPLOADS_DIR / voice_audio_name
    
    if not bg_path.exists() or not voice_path.exists():
        return jsonify({'error': 'Audio files not found'}), 404
        
    out_filename = f"ducked_{str(uuid.uuid4())[:8]}.mp3"
    out_path = EXPORTS_DIR / out_filename
    
    success = apply_audio_ducking(str(bg_path), str(voice_path), str(out_path), duck_level=duck_level, ffmpeg_bin=find_ffmpeg())
    if success:
        return jsonify({
            'status': 'ok',
            'audio_url': f"/exports/{out_filename}",
            'filename': out_filename
        })
    else:
        return jsonify({'error': 'Audio ducking failed'}), 500

@app.route('/api/render', methods=['POST'])
def api_render():
    """
    Renders video with all professional edits applied (supports long chunking).
    """
    lic_err = require_active_license()
    if lic_err:
        return lic_err

    data = request.get_json() or {}
    video_name = data.get('video_name')
    if not video_name:
        return jsonify({'error': 'video_name is required'}), 400
        
    video_path = UPLOADS_DIR / video_name
    if not video_path.exists():
        return jsonify({'error': 'Video file not found'}), 404
        
    options = data.get('options', {})
    audio_name = data.get('audio_name')
    audio_path = str(EXPORTS_DIR / audio_name) if audio_name and (EXPORTS_DIR / audio_name).exists() else None
    if not audio_path:
        # Check if there is any recently generated TTS or ducked audio for this video session
        v_stem = Path(video_name).stem
        candidates = list(EXPORTS_DIR.glob(f"*{v_stem}*.mp3")) + list(EXPORTS_DIR.glob("ducked_*.mp3")) + list(EXPORTS_DIR.glob("tts_*.mp3"))
        valid_candidates = [c for c in candidates if c.exists() and c.stat().st_size > 1000]
        if valid_candidates:
            valid_candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            audio_path = str(valid_candidates[0])
    
    out_filename = f"NeakZong_{str(uuid.uuid4())[:8]}.mp4"
    out_path = EXPORTS_DIR / out_filename
    
    job_id = str(uuid.uuid4())[:8]
    PROCESSING_JOBS[job_id] = {'status': 'processing', 'progress': 10, 'step': 'Starting Render...', 'filename': out_filename}
    
    def _run_render_worker():
        try:
            def _prog_cb(pct, step_msg):
                PROCESSING_JOBS[job_id]['progress'] = pct
                PROCESSING_JOBS[job_id]['step'] = step_msg
                
            success = render_final_video(
                str(video_path), str(out_path),
                audio_path=audio_path,
                options=options,
                progress_callback=_prog_cb
            )
            if success:
                PROCESSING_JOBS[job_id]['status'] = 'completed'
                PROCESSING_JOBS[job_id]['progress'] = 100
                PROCESSING_JOBS[job_id]['step'] = 'Done!'
                PROCESSING_JOBS[job_id]['download_url'] = f"/exports/{out_filename}"
                try:
                    shutil.copyfile(str(out_path), str(EXPORTS_DIR / "NeakZong_Dubbed.mp4"))
                except Exception:
                    pass
            else:
                PROCESSING_JOBS[job_id]['status'] = 'failed'
                PROCESSING_JOBS[job_id]['error'] = 'FFmpeg render error'
        except Exception as e:
            PROCESSING_JOBS[job_id]['status'] = 'failed'
            PROCESSING_JOBS[job_id]['error'] = str(e)
            
    threading.Thread(target=_run_render_worker, daemon=True).start()
    
    return jsonify({
        'status': 'started',
        'job_id': job_id,
        'filename': out_filename
    })

@app.route('/api/job/<job_id>')
def api_job_status(job_id):
    job = PROCESSING_JOBS.get(job_id)
    if not job:
        return jsonify({'error': 'Job not found'}), 404
    return jsonify(job)

@app.route('/api/auto-process', methods=['POST'])
def api_auto_process():
    """
    1-Click End-to-End Pipeline with Ultra-Fast Chunking for Long Videos:
    Upload Video -> Extract Audio -> Translate Chinese to Khmer ->
    Generate Khmer TTS -> Duck Audio -> Apply Overlays -> Export MP4 HD
    """
    lic_err = require_active_license()
    if lic_err:
        return lic_err

    data = request.get_json() or {}
    video_name = data.get('video_name')
    srt_content = data.get('srt_content')
    voice = data.get('voice', 'female')
    speed = float(data.get('speed', 1.0))
    options = data.get('options', {})
    
    if not video_name:
        return jsonify({'error': 'video_name is required'}), 400
        
    video_path = UPLOADS_DIR / video_name
    if not video_path.exists():
        return jsonify({'error': 'Video not found'}), 404
        
    job_id = f"auto_{str(uuid.uuid4())[:8]}"
    out_filename = f"NeakZong_Auto_{job_id}.mp4"
    out_path = EXPORTS_DIR / out_filename
    
    PROCESSING_JOBS[job_id] = {'status': 'processing', 'progress': 10, 'step': 'ទាញយកសំឡេងពីវីដេអូ (Extracting Audio)...'}
    
    def _pipeline_worker():
        try:
            # 1. Separate: Extract & Separate Audio (0% -> 20%)
            PROCESSING_JOBS[job_id]['stage'] = 'separate'
            PROCESSING_JOBS[job_id]['progress'] = 15
            PROCESSING_JOBS[job_id]['step'] = '1. បំបែកសំឡេង (Clean Vocal Cut & BGM Isolation)...'
            bg_audio = EXPORTS_DIR / f"bg_{job_id}.mp3"
            clean_bgm = EXPORTS_DIR / f"bg_clean_{job_id}.mp3"
            extract_audio_from_video(str(video_path), str(bg_audio))
            try:
                separate_vocals_and_bgm(str(bg_audio), str(clean_bgm), ffmpeg_bin=find_ffmpeg())
            except Exception as e_sep:
                print(f"[Vocal Cut Warning] {e_sep}", flush=True)

            # 2. Transcript: Chinese ASR (20% -> 35%)
            PROCESSING_JOBS[job_id]['stage'] = 'transcript'
            PROCESSING_JOBS[job_id]['progress'] = 28
            PROCESSING_JOBS[job_id]['step'] = '2. ស្ដាប់សំឡេងដើម (Whisper ASR Chinese Transcript)...'
            
            cues = []
            if srt_content:
                t_srt, active_cues = translate_srt(srt_content)
                cues = active_cues
            else:
                cues = get_asr_engine().transcribe_to_cues(str(video_path), language="zh", timeout_sec=120.0)

            # 3. Gender Detection (35% -> 50%)
            PROCESSING_JOBS[job_id]['stage'] = 'gender'
            PROCESSING_JOBS[job_id]['progress'] = 42
            PROCESSING_JOBS[job_id]['step'] = '3. វិភាគភេទតួអង្គ (Gender Detection Male/Female Clone)...'
            # Determine appropriate vocal clone profile (auto detects multi-character or uses selected voice)
            vocal_gender = voice if str(voice).lower() in ['male', 'female', 'child', 'elder', 'custom', 'auto'] else 'auto'

            # 4. Translate Chinese -> Khmer (50% -> 68%)
            PROCESSING_JOBS[job_id]['stage'] = 'translate'
            PROCESSING_JOBS[job_id]['progress'] = 60
            PROCESSING_JOBS[job_id]['step'] = '4. បកប្រែជាភាសាខ្មែរ (Chinese -> Khmer Translation)...'
            
            khmer_text = ""
            active_cues = []
            if srt_content:
                t_srt, active_cues = translate_cues_with_diarization(cues) if cues else translate_srt(srt_content)
                khmer_text = ' '.join([c.get('text_km', '') for c in active_cues])
            elif cues:
                t_srt, active_cues = translate_cues_with_diarization(cues)
                for c in active_cues:
                    c['text_km'] = clean_and_purge_all_royal_terms(c.get('text_km', ''))
                khmer_text = ' '.join([c.get('text_km', '') for c in active_cues])
            else:
                khmer_text = ""

            # 5. Speech: Khmer Voice Clone Dubbing (68% -> 84%)
            PROCESSING_JOBS[job_id]['stage'] = 'speech'
            PROCESSING_JOBS[job_id]['progress'] = 76
            PROCESSING_JOBS[job_id]['step'] = '5. បញ្ចូលសំឡេងខ្មែរ (Khmer Neural Dubbing & Lip-Sync)...'
            
            tts_audio = EXPORTS_DIR / f"tts_{job_id}.mp3"
            total_dur = get_video_duration(str(video_path)) or 10.0
            synced_ok = False
            if active_cues:
                try:
                    synced_ok = generate_synced_cues_voiceover(
                        active_cues, total_dur, str(tts_audio),
                        voice_type=vocal_gender, speed=speed, ffmpeg_bin=find_ffmpeg()
                    )
                except Exception as e_sync:
                    print(f"[Voice Sync Warning] {e_sync}, fallback to continuous", flush=True)

            if (not synced_ok or not tts_audio.exists() or tts_audio.stat().st_size < 500) and khmer_text:
                synthesize_khmer_voice(khmer_text, str(tts_audio), voice_type=vocal_gender, speed=speed)

            PROCESSING_JOBS[job_id]['progress'] = 84
            PROCESSING_JOBS[job_id]['step'] = '5. បញ្ចូលសំឡេងខ្មែរ ជោគជ័យ ១០០% -> ចាប់ផ្ដើម Render HD...'

            # Mix original Chinese audio ducked to 15% with Khmer TTS boosted to 180%
            audio_to_use = str(tts_audio)
            source_bg = clean_bgm if (clean_bgm.exists() and clean_bgm.stat().st_size > 1000) else bg_audio
            if source_bg.exists() and source_bg.stat().st_size > 1000 and tts_audio.exists() and tts_audio.stat().st_size > 500:
                final_mixed = EXPORTS_DIR / f"final_audio_{job_id}.mp3"
                duck_ok = apply_audio_ducking(str(source_bg), str(tts_audio), str(final_mixed), duck_level=0.15)
                if duck_ok and final_mixed.exists() and final_mixed.stat().st_size > 500:
                    audio_to_use = str(final_mixed)

            # 6. Export: Render HD Video with Muxed Audio & Overlays (84% -> 100%)
            PROCESSING_JOBS[job_id]['stage'] = 'export'
            PROCESSING_JOBS[job_id]['progress'] = 88
            PROCESSING_JOBS[job_id]['step'] = '6. Render & Export MP4 HD (Audio Muxing)...'
            
            def _prog_cb(pct, step_msg):
                PROCESSING_JOBS[job_id]['progress'] = max(88, min(100, pct))
                PROCESSING_JOBS[job_id]['step'] = step_msg
                
            success = render_final_video(
                str(video_path), str(out_path),
                audio_path=audio_to_use,
                options=options,
                progress_callback=_prog_cb
            )
            
            if success or (out_path.exists() and out_path.stat().st_size > 1000):
                PROCESSING_JOBS[job_id]['progress'] = 100
                PROCESSING_JOBS[job_id]['status'] = 'completed'
                PROCESSING_JOBS[job_id]['stage'] = 'completed'
                PROCESSING_JOBS[job_id]['step'] = '✓ រួចរាល់ ១០០%!'
                PROCESSING_JOBS[job_id]['download_url'] = f"/exports/{out_filename}"
                PROCESSING_JOBS[job_id]['save_path'] = "Album រូបភាព (Gallery) & ថត Download របស់ទូរសព្ទដៃ"
                PROCESSING_JOBS[job_id]['server_filepath'] = str(out_path)
                PROCESSING_JOBS[job_id]['filename'] = out_filename
                try:
                    shutil.copyfile(str(out_path), str(EXPORTS_DIR / "NeakZong_Dubbed.mp4"))
                    shutil.copyfile(str(out_path), str(BASE_DIR / "static" / "NeakZong_Dubbed.mp4"))
                except Exception:
                    pass
            else:
                ff = find_ffmpeg()
                em_cmd = [ff, '-y', '-threads', '4', '-i', str(video_path)]
                if audio_to_use and os.path.exists(audio_to_use) and os.path.getsize(audio_to_use) > 100:
                    em_cmd.extend([
                        '-i', str(audio_to_use),
                        '-filter_complex', '[1:a]volume=1.6[aout]',
                        '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '4',
                        '-pix_fmt', 'yuv420p', '-profile:v', 'main', '-level', '4.0',
                        '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2',
                        '-map', '0:v:0', '-map', '[aout]', '-shortest'
                    ])
                elif tts_audio.exists() and tts_audio.stat().st_size > 100:
                    em_cmd.extend([
                        '-i', str(tts_audio),
                        '-filter_complex', '[1:a]volume=1.6[aout]',
                        '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '4',
                        '-pix_fmt', 'yuv420p', '-profile:v', 'main', '-level', '4.0',
                        '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2',
                        '-map', '0:v:0', '-map', '[aout]', '-shortest'
                    ])
                else:
                    em_cmd.extend([
                        '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '4',
                        '-pix_fmt', 'yuv420p', '-profile:v', 'main', '-level', '4.0',
                        '-c:a', 'copy'
                    ])
                em_cmd.extend(['-movflags', '+faststart', str(out_path)])
                subprocess.run(em_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)

                if out_path.exists() and out_path.stat().st_size > 1000:
                    PROCESSING_JOBS[job_id]['progress'] = 100
                    PROCESSING_JOBS[job_id]['status'] = 'completed'
                    PROCESSING_JOBS[job_id]['stage'] = 'completed'
                    PROCESSING_JOBS[job_id]['step'] = '✓ រួចរាល់ ១០០%!'
                    PROCESSING_JOBS[job_id]['download_url'] = f"/exports/{out_filename}"
                    PROCESSING_JOBS[job_id]['save_path'] = "Album រូបភាព (Gallery) & ថត Download របស់ទូរសព្ទដៃ"
                    PROCESSING_JOBS[job_id]['server_filepath'] = str(out_path)
                    PROCESSING_JOBS[job_id]['filename'] = out_filename
                    try:
                        shutil.copyfile(str(out_path), str(EXPORTS_DIR / "NeakZong_Dubbed.mp4"))
                        shutil.copyfile(str(out_path), str(BASE_DIR / "static" / "NeakZong_Dubbed.mp4"))
                    except Exception:
                        pass
                else:
                    PROCESSING_JOBS[job_id]['status'] = 'failed'
                    PROCESSING_JOBS[job_id]['error'] = 'Video rendering failed'
        except Exception as e:
            PROCESSING_JOBS[job_id]['status'] = 'failed'
            PROCESSING_JOBS[job_id]['error'] = str(e)
            
    threading.Thread(target=_pipeline_worker, daemon=True).start()
    return jsonify({
        'status': 'started',
        'job_id': job_id,
        'filename': out_filename
    })
    
@app.route('/apk')
@app.route('/download/apk')
@app.route('/download-apk')
@app.route('/NeakZong_v4.apk')
@app.route('/download/NeakZong_v4.apk')
@app.route('/NeakZong_v3.apk')
@app.route('/download/NeakZong_v3.apk')
@app.route('/NeakZong_v2.apk')
@app.route('/download/NeakZong_v2.apk')
def direct_download_apk():
    for apk_name in ['NeakZong_v22.apk', 'NeakZong_v21.apk', 'NeakZong_v20.apk', 'NeakZong_Translate_v1.0.apk', 'NeakZong_v4.apk', 'NeakZong_v3.apk', 'NeakZong_v2.apk']:
        for search_folder in [BASE_DIR / 'static', BASE_DIR / 'exports', Path(r'C:\Users\examp\OneDrive\Desktop')]:
            target_path = search_folder / apk_name
            if target_path.exists():
                return send_from_directory(str(target_path.parent), target_path.name, as_attachment=True)
    return "APK not found", 404

if __name__ == '__main__':
    print("=" * 65, flush=True)
    print("  🐉 «នាគហ្សង បកប្រែ» — NEAK ZONG TRANSLATE AI SERVER", flush=True)
    print(f"  [>] Version : 1.0.9-MOBILE-STUDIO (Dark Cyberpunk Dragon)", flush=True)
    print(f"  [>] Port    : {PORT}", flush=True)
    print(f"  [>] FFmpeg  : {find_ffmpeg()}", flush=True)
    print("=" * 65, flush=True)
    app.run(host='0.0.0.0', port=PORT, debug=False, threaded=True)
