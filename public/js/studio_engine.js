// ⚡ DYNAMIC API BASE URL (Fix for Android APK, Web & Local Server)
const isCapacitorNative = (typeof window.Capacitor !== 'undefined' && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform()) ||
  (typeof window.AndroidNative !== 'undefined') ||
  window.location.protocol === 'file:' ||
  window.location.protocol === 'capacitor:' ||
  (window.location.hostname === 'localhost' && window.location.port === '') ||
  (window.location.hostname === '127.0.0.1' && window.location.port === '');

const DEFAULT_CLOUD_API = 'https://neak-zong-translate.onrender.com';
const storedApiServer = (typeof localStorage !== 'undefined') ? (localStorage.getItem('neak_zong_api_server') || localStorage.getItem('cloud_server_url')) : null;

let API_BASE = isCapacitorNative
  ? (storedApiServer || DEFAULT_CLOUD_API)
  : (window.location.port !== '' ? '' : (storedApiServer || DEFAULT_CLOUD_API));

if (API_BASE && API_BASE.endsWith('/')) {
  API_BASE = API_BASE.slice(0, -1);
}

/**
 * «នាគហ្សង បកប្រែ» (Neak Zong Translate AI)
 * Mobile Studio Engine v2.1.0 — Dual-Tone Text, Blur/Logo Sliders, Marquee 4-Dir, Khmer Effects
 */

// ── Global State ──────────────────────────────────────────
const state = {
  videoFile: null,
  videoFilename: null,
  videoUploaded: false,
  videoUrl: null,
  localVideoUrl: null,
  srtContent: null,
  translatedSrt: null,
  activeTab: 'blur',
  auto_activate: true,
  licenseValid: true,
  adminUnlocked: true,
  licenseInfo: { key: 'ADMIN-VIP-MASTER', type: 'lifetime', remaining_text: 'Admin VIP មួយជីវិត' },
  adminAuthenticated: true,
  selectedLicType: 'days',
  
  // Anti-Copyright Settings
  flipHorizontal: false,
  cropPercent: 0,
  brightness: 0,
  contrast: 1.0,
  
  // Blur Mask (Horizontal Rectangle for Watermark/Logo)
  blurMask: {
    enabled: false,
    x: 15,
    y: 15,
    w: 140,
    h: 45,
    intensity: 25,
    tintOpacity: 0.40
  },

  // Logo Overlay (controlled by drag + sliders)
  logoOverlay: {
    enabled: false,
    x: 15,
    y: 15,
    scale: 0.25,
    opacity: 0.9,
    path: null
  },

  // Dual-Tone Text Overlay - Default: OFF (Item 1)
  textOverlay: {
    enabled: false,
    font: "'Moul', serif",
    size: 26,
    x: 15,
    y: 30,
    transparentMode: false,
    motion: 'up', // Continuous upward marquee motion when turned on
    speedSec: 8.0
  },
  textPart1: {
    enabled: true,
    text: 'នាគហ្សង',
    color: '#f59e0b',
    effect: 'glow',
    outlineColor: '#000000',
    outlineW: 2
  },
  textPart2: {
    enabled: true,
    text: 'បកប្រែ',
    color: '#22d3ee',
    effect: 'shadow',
    outlineColor: '#000000',
    outlineW: 2
  },

  // Marquee
  marquee: {
    enabled: false,
    text: 'សូមចុច Subscribe & Follow «នាគហ្សង បកប្រែ AI»',
    direction: 'up',
    speedSec: 8,
    color: '#f59e0b',
    fontSize: 22,
    font: "'Kantumruy Pro', sans-serif",
    effect: 'none',    // 'none' | 'shadow' | 'glow' | 'outline'
    glowColor: '#c084fc'
  },

  // Sponsor Overlay (Gold Ribbon & Badge) - Default: OFF (Item 2)
  sponsor: {
    enabled: false,
    topLine: '✨ ទទួលផ្សាយពាណិជ្ជកម្ម / Sponsor',
    bottomLine: '📞 088 9 111 400 | Telegram',
    position: 'bottom',
    xPercent: 50,
    yPercent: 88,
    color: '#f59e0b',
    fontSize: 11,
    duration: 15,
    bgColor: 'rgba(8, 6, 18, 0.90)'
  },

  // Khmer Voice & Audio
  voice: 'female', // 'male' (Piseth) or 'female' (Sreymom)
  voiceSpeed: 1.0,
  pitch: 0,
  duckLevel: 0.15,
  monologueEchoEnabled: true,
  isProcessing: false
};

// ── DOM References ────────────────────────────────────────
const previewVideo = document.getElementById('previewVideo') || document.getElementById('preview-video');
if (previewVideo) {
  window.previewVideo = previewVideo;
}
const videoViewport = document.getElementById('video-viewport');
const videoOverlayLayer = document.getElementById('video-overlay-layer');

const blurBox = document.getElementById('blur-box-element') || document.getElementById('blur-overlay-box');
const logoElement = document.getElementById('logo-overlay-element');
const textElement = document.getElementById('text-overlay-element');
const marqueeElement = document.getElementById('marquee-overlay-element');
const marqueeTrack = document.getElementById('marquee-track');

const sponsorElement = document.getElementById('sponsor-overlay-element');
const sponsorTopTag = document.getElementById('sponsor-top-tag') || document.getElementById('sponsor-brand-tag');
const sponsorBottomTag = document.getElementById('sponsor-bottom-tag') || document.getElementById('sponsor-contact-tag');

// Tab Navigation Switching (100% Reliable Tab Switcher on Mobile Phones)
// Tab Navigation Switching (100% Reliable Tab Switcher on Android WebView & Mobile)
function switchStudioTab(tabId) {
  if (!tabId) return;
  if (typeof tabId === 'object' && tabId.target) {
    const btn = tabId.target.closest('.tab-btn, .tab-nav-btn');
    tabId = btn ? btn.getAttribute('data-tab') : '';
  }
  if (!tabId || typeof tabId !== 'string') return;

  tabId = String(tabId).toLowerCase().replace('tab-panel-', '').replace('-container', '').trim();
  state.activeTab = tabId;

  // 1. Highlight target tab button and unhighlight others (.tab-btn & .tab-nav-btn)
  const allBtns = document.querySelectorAll('.tab-btn, .tab-nav-btn');
  for (let i = 0; i < allBtns.length; i++) {
    const btn = allBtns[i];
    const bTab = (btn.getAttribute('data-tab') || '').toLowerCase().trim();
    if (bTab === tabId) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  }

  // 2. Hide all tab panels cleanly
  const allPanels = document.querySelectorAll('.tab-panel-card, [id^="tab-panel-"]');
  for (let i = 0; i < allPanels.length; i++) {
    const panel = allPanels[i];
    panel.classList.remove('active');
    panel.style.setProperty('display', 'none', 'important');
  }

  // 3. Reveal target panel immediately (matching tab-panel-xxx, xxx-container, or class)
  let targetPanel = document.getElementById(`tab-panel-${tabId}`);
  if (!targetPanel && tabId === 'blur') {
    targetPanel = document.getElementById('tab-panel-blur') || document.querySelector('.tab-panel-card.blur-container');
  }
  if (!targetPanel && tabId === 'sponsor') {
    targetPanel = document.getElementById('tab-panel-sponsor') || document.querySelector('.tab-panel-card.sponsor-container');
  }
  if (!targetPanel && tabId === 'marquee') {
    targetPanel = document.getElementById('tab-panel-marquee') || document.querySelector('.tab-panel-card.marquee-container');
  }
  if (!targetPanel) {
    targetPanel = document.querySelector(`.tab-panel-card.${tabId}-container`)
               || document.getElementById(`${tabId}-container`);
  }

  if (targetPanel) {
    targetPanel.classList.add('active');
    targetPanel.style.setProperty('display', 'flex', 'important');
    const scrollContainer = document.getElementById('tools-scroll-container') || document.querySelector('.studio-controls-col');
    if (scrollContainer) scrollContainer.scrollTop = 0;
  }

  // 4. Update overlay visibility safely without ReferenceErrors
  try {
    if (tabId === 'blur') {
      const b = document.getElementById('blur-overlay-box');
      if (b && state.blurMask && state.blurMask.enabled) {
        b.classList.add('active-visible');
        b.style.display = 'block';
      }
      if (typeof updateBlurBoxLimits === 'function') updateBlurBoxLimits();
    } else if (tabId === 'sponsor') {
      const s = document.getElementById('sponsor-overlay-element');
      if (s && state.sponsor && state.sponsor.enabled) {
        s.classList.add('active-visible');
        s.style.display = 'flex';
      }
      if (typeof updateSponsorContent === 'function') updateSponsorContent();
    } else if (tabId === 'text') {
      const t = document.getElementById('text-overlay-element');
      if (t && state.textOverlay && state.textOverlay.enabled) {
        t.classList.add('active-visible');
        t.style.display = 'flex';
      }
      if (typeof updateDualTonePreview === 'function') updateDualTonePreview();
    }
  } catch(e) {
    console.warn("Tab switch overlay error:", e);
  }

  if (typeof initTouchFriendlySliders === 'function') {
    setTimeout(initTouchFriendlySliders, 50);
  }
}

function switchTab(tabId) {
  switchStudioTab(tabId);
}
window.switchTab = switchStudioTab;
window.switchStudioTab = switchStudioTab;

function initStudioTabs() {
  const nav = document.getElementById('studio-tabs-nav');
  if (nav && !nav._tabsBound) {
    nav._tabsBound = true;
    nav.addEventListener('click', function(e) {
      const btn = e.target.closest('.tab-btn, .tab-nav-btn');
      if (!btn) return;
      const tabId = btn.getAttribute('data-tab');
      if (tabId) {
        switchStudioTab(tabId);
      }
    });
  }

  // Bind directly to each button for instantaneous response on mobile touch & click
  document.querySelectorAll('.tab-btn, .tab-nav-btn').forEach(btn => {
    if (btn._tabBtnBound) return;
    btn._tabBtnBound = true;
    const tabId = btn.getAttribute('data-tab');
    if (!tabId) return;

    let touchStartTime = 0;
    btn.addEventListener('touchstart', function(e) {
      touchStartTime = Date.now();
      switchStudioTab(tabId);
    }, { passive: true });

    btn.addEventListener('click', function(e) {
      if (Date.now() - touchStartTime < 400) return;
      switchStudioTab(tabId);
    });
  });
}
// Run tab initialization immediately
initStudioTabs();

// Toast Notification
function showToast(text, duration = 3000) {
  const t = document.getElementById('toast-notification');
  if (!t) return;
  t.innerText = text;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), duration);
}

// ══════════════════════════════════════════════════════════
// 🔑 1. LICENSE SYSTEM & ACTIVATION (MOBILE & ADMIN)
// ══════════════════════════════════════════════════════════

async function checkLicenseStatus() {
  try {
    const res = await fetch(API_BASE + '/api/license/status');
    const data = await res.json();
    const pill = document.getElementById('header-license-pill');
    const txt = document.getElementById('header-license-text');
    const modalBadge = document.getElementById('modal-lic-status-badge');

    // Always unlock 100% for Admin
    state.licenseValid = true;
    state.adminUnlocked = true;
    state.licenseInfo = data.info || { remaining_text: 'Admin VIP មួយជីវិត' };
    const rem = data.info?.remaining_text || 'Admin VIP មួយជីវិត';
    if (txt) txt.innerText = '👑 Admin VIP';
    if (pill) {
      pill.classList.remove('locked');
      pill.title = `Admin VIP Master: ${rem}`;
    }
    if (modalBadge) {
      modalBadge.innerHTML = `🟢 <b>Admin VIP:</b> ${rem}`;
      modalBadge.style.color = '#34d399';
    }
  } catch (err) {
    state.licenseValid = true;
    state.adminUnlocked = true;
    const txt = document.getElementById('header-license-text');
    if (txt) txt.innerText = '👑 Admin VIP';
  }
}

function openLicenseModal() {
  return false;
}

function closeLicenseModal(e) {
  return false;
}

async function submitActivateLicense() {
  const keyInput = document.getElementById('license-key-input');
  const keyVal = (keyInput.value || '').trim();
  if (!keyVal) {
    showToast('⚠️ សូមបញ្ចូល License Key');
    keyInput.focus();
    return;
  }

  showToast('🔄 កំពុងផ្ទៀងផ្ទាត់ Key...');
  try {
    const res = await fetch(API_BASE + '/api/license/activate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ key: keyVal })
    });
    const data = await res.json();
    if (data.status === 'ok') {
      showToast('✓ ' + data.message);
      await checkLicenseStatus();
      setTimeout(() => closeLicenseModal(), 800);
    } else {
      showToast('⚠️ ' + (data.message || 'Key មិនត្រឹមត្រូវ'));
    }
  } catch (err) {
    showToast('⚠️ មិនអាចភ្ជាប់ទៅកាន់ Server បានទេ');
  }
}

// Admin Modal Functions
function openAdminModal() {
  const modal = document.getElementById('admin-license-modal');
  if (modal) {
    modal.classList.add('show');
    modal.style.display = 'flex';
  }
  state.adminAuthenticated = true;
  const authSec = document.getElementById('admin-auth-section');
  const genSec = document.getElementById('admin-generator-section');
  if (authSec) authSec.style.display = 'none';
  if (genSec) genSec.style.display = 'flex';
  loadAdminLicenseList();
}

function closeAdminModal(e) {
  if (e && e.target !== e.currentTarget && !e.target.classList.contains('modal-close-btn')) return;
  const modal = document.getElementById('admin-license-modal');
  if (modal) {
    modal.classList.remove('show');
    modal.style.display = 'none';
  }
}

async function verifyAdminPassword() {
  const pwd = document.getElementById('admin-password-input').value.trim();
  try {
    const res = await fetch(API_BASE + `/api/admin/license/list?password=${encodeURIComponent(pwd)}`);
    const data = await res.json();
    if (data.status === 'ok') {
      state.adminAuthenticated = true;
      document.getElementById('admin-auth-section').style.display = 'none';
      document.getElementById('admin-generator-section').style.display = 'flex';
      showToast('✓ ស្វាគមន៍ Admin!');
      renderAdminLicenseList(data.licenses);
    } else {
      showToast('⚠️ Admin Password មិនត្រឹមត្រូវឡើយ');
    }
  } catch (e) {
    showToast('⚠️ មិនអាចផ្ទៀងផ្ទាត់ Password បានទេ');
  }
}

function selectLicType(type) {
  state.selectedLicType = type;
  document.querySelectorAll('.lic-type-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.type === type);
  });

  const valRow = document.getElementById('admin-val-row');
  const valLabel = document.getElementById('admin-val-label');
  const valInput = document.getElementById('admin-val-input');

  if (type === 'lifetime') {
    valRow.style.display = 'none';
  } else {
    valRow.style.display = 'flex';
    if (type === 'seconds') { valLabel.innerText = 'ចំនួនវិនាទី (Seconds)'; valInput.value = 60; }
    else if (type === 'minutes') { valLabel.innerText = 'ចំនួននាទី (Minutes)'; valInput.value = 30; }
    else if (type === 'hours') { valLabel.innerText = 'ចំនួនម៉ោង (Hours)'; valInput.value = 24; }
    else if (type === 'days') { valLabel.innerText = 'ចំនួនថ្ងៃ (Days)'; valInput.value = 30; }
    else if (type === 'weeks') { valLabel.innerText = 'ចំនួនអាទិត្យ (Weeks)'; valInput.value = 1; }
    else if (type === 'months') { valLabel.innerText = 'ចំនួនខែ (Months)'; valInput.value = 1; }
    else if (type === 'years') { valLabel.innerText = 'ចំនួនឆ្នាំ (Years)'; valInput.value = 1; }
  }
}

async function submitAdminGenerateKey() {
  const pwd = document.getElementById('admin-password-input').value.trim();
  const val = parseInt(document.getElementById('admin-val-input').value) || 30;
  const note = document.getElementById('admin-note-input').value.trim();

  try {
    const res = await fetch(API_BASE + '/api/admin/license/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        password: pwd,
        type: state.selectedLicType,
        value: val,
        note: note
      })
    });
    const data = await res.json();
    if (data.status === 'ok') {
      const createdKey = data.license.key;
      document.getElementById('admin-result-box').style.display = 'block';
      document.getElementById('admin-created-key-val').value = createdKey;
      showToast('✓ ' + data.message);
      loadAdminLicenseList();
    } else {
      showToast('⚠️ ' + (data.message || 'បរាជ័យក្នុងការបង្កើត Key'));
    }
  } catch (err) {
    showToast('⚠️ កំហុស Server');
  }
}

function copyCreatedKey() {
  const keyVal = document.getElementById('admin-created-key-val').value;
  if (navigator.clipboard) {
    navigator.clipboard.writeText(keyVal).then(() => {
      showToast(`📋 បានចម្លង Key: ${keyVal}`);
    });
  } else {
    showToast(`📋 Key: ${keyVal}`);
  }
}

async function loadAdminLicenseList() {
  const pwd = document.getElementById('admin-password-input').value.trim();
  try {
    const res = await fetch(API_BASE + `/api/admin/license/list?password=${encodeURIComponent(pwd)}`);
    const data = await res.json();
    if (data.status === 'ok') {
      renderAdminLicenseList(data.licenses);
    }
  } catch (err) {}
}

function renderAdminLicenseList(licenses) {
  const container = document.getElementById('admin-keys-list');
  if (!container) return;
  container.innerHTML = '';
  const keys = Object.keys(licenses || {});
  if (keys.length === 0) {
    container.innerHTML = '<div style="color: var(--text-muted); text-align: center;">មិនទាន់មាន Key ទេ</div>';
    return;
  }

  keys.reverse().forEach(k => {
    const item = licenses[k];
    const row = document.createElement('div');
    row.style.cssText = 'display: flex; justify-content: space-between; align-items: center; padding: 4px 6px; background: rgba(255,255,255,0.02); border-radius: 4px; border-bottom: 1px solid rgba(255,255,255,0.05);';
    
    const isAct = item.status === 'active';
    const typeTxt = item.lifetime ? 'មួយជីវិត' : `${item.duration_val} ${item.type}`;
    
    row.innerHTML = `
      <div style="display: flex; flex-direction: column;">
        <span style="font-weight: 800; color: #ffffff; letter-spacing: 0.5px;">${item.key}</span>
        <span style="font-size: 0.65rem; color: var(--text-muted);">${typeTxt} • ${item.note || 'No note'}</span>
      </div>
      <div style="display: flex; gap: 4px; align-items: center;">
        <span style="font-size: 0.62rem; color: ${isAct ? '#34d399' : '#f87171'}; font-weight: 700;">${item.status}</span>
        <button type="button" class="btn-ctrl" onclick="revokeAdminKey('${item.key}')" style="font-size: 0.6rem; padding: 2px 5px; color: #f87171;">Revoke</button>
      </div>
    `;
    container.appendChild(row);
  });
}

async function revokeAdminKey(key) {
  if (!confirm(`តើអ្នកពិតជាចង់ Revoke Key ${key} នេះមែនទេ?`)) return;
  const pwd = document.getElementById('admin-password-input').value.trim();
  try {
    const res = await fetch(API_BASE + '/api/admin/license/revoke', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password: pwd, key: key })
    });
    const data = await res.json();
    if (data.status === 'ok') {
      showToast(`✓ Key ${key} ត្រូវបាន Revoke!`);
      loadAdminLicenseList();
      checkLicenseStatus();
    }
  } catch (err) {}
}

// ══════════════════════════════════════════════════════════
// ⚡ 2. MEDIA UPLOAD & HANDLING
// ══════════════════════════════════════════════════════════
window.onNativeVideoReady = function(streamUrl) {
  console.log("⚡ [NATIVE VIDEO STREAM RECEIVED]", streamUrl);
  const video = document.getElementById('previewVideo') || document.getElementById('preview-video') || document.querySelector('video');
  if (!video) return;

  // ⚡ CRITICAL FIX: If video is already actively playing, DO NOT reload video.src or reset to 0:00!
  if (video.src && (video.currentTime > 0.3 || !video.paused)) {
    console.log("Native video already active and playing smoothly at " + video.currentTime + "s — preventing 0:00 reload loop!");
    return;
  }

  const placeholder = document.getElementById('video-placeholder');
  if (placeholder) placeholder.style.display = 'none';

  video.removeAttribute('poster');
  video.style.display = 'block';
  video.style.width = '100%';
  video.style.height = '100%';
  video.style.objectFit = 'contain';
  video.style.background = '#000';
  window.previewVideo = video;

  const urlWithTime = streamUrl + (streamUrl.includes('?') ? '&' : '?') + 't=' + Date.now();
  video.src = urlWithTime;
  state.localVideoUrl = urlWithTime;
  video.playsInline = true;
  video.setAttribute('playsinline', '');
  video.setAttribute('webkit-playsinline', '');
  video.muted = false;
  video.load();
  video.play().then(() => {
    console.log("Native video stream playing smoothly!");
  }).catch(() => {
    video.muted = true;
    video.play().catch(e => console.warn("Deferred play:", e));
  });

  video.onloadedmetadata = function() {
    const isLandscape = (video.videoWidth || 9) > (video.videoHeight || 16);
    const vp = document.getElementById('video-viewport');
    if (vp) {
      vp.style.aspectRatio = isLandscape ? '16 / 9' : '9 / 16';
    }
    updateVideoTime();
  };
  video.ontimeupdate = updateVideoTime;
  video.onplay = () => {
    if (state.sponsor && state.sponsor.enabled) startSponsorCycle();
  };
};

if (window._pendingNativeStreamUrl) {
  const pendingUrl = window._pendingNativeStreamUrl;
  window._pendingNativeStreamUrl = null;
  window.onNativeVideoReady(pendingUrl);
}

// ── Dedicated Video Controls (Play / Pause / Stop / Reset) ──
function playVideo() {
  const v = document.getElementById('previewVideo') || window.previewVideo;
  if (!v) return;
  const placeholder = document.getElementById('video-placeholder');
  if (placeholder) placeholder.style.display = 'none';
  v.style.display = 'block';

  if (!v.src || v.src === '' || v.src.endsWith('/') || v.src.includes('about:blank')) {
    if (state.lastExportUrl) {
      playExportedVideo();
      return;
    }
  }

  v.muted = false;
  v.play().catch(() => {
    v.muted = true;
    v.play().catch(e => console.warn("Deferred play:", e));
  });
}

function pauseVideo() {
  const v = document.getElementById('previewVideo') || window.previewVideo;
  if (v) v.pause();
}

function stopVideo() {
  const v = document.getElementById('previewVideo') || window.previewVideo;
  if (v) {
    v.pause();
    v.currentTime = 0;
    updateVideoTime();
  }
}

function resetVideo() {
  const v = document.getElementById('previewVideo') || window.previewVideo;
  if (v) {
    v.currentTime = 0;
    updateVideoTime();
    v.play().catch(() => {});
  }
}

function loadVideoPreview(file) {
  const video = document.getElementById('previewVideo') || document.getElementById('preview-video') || document.querySelector('video');
  if (!video || !file) return;

  // Clear poster and show video element
  video.removeAttribute('poster');
  video.style.display = 'block';
  video.style.width = '100%';
  video.style.height = '100%';
  video.style.objectFit = 'contain';
  video.style.background = '#000';
  window.previewVideo = video;

  const placeholder = document.getElementById('video-placeholder');
  if (placeholder) placeholder.style.display = 'none';

  // Keep Text Overlay strictly hidden upon video upload (Default: OFF)
  if (!state.textOverlay.enabled) {
    const txtEl = document.getElementById('text-overlay-element');
    if (txtEl) {
      txtEl.style.setProperty('display', 'none', 'important');
      txtEl.classList.remove('active-visible', 'text-scroll-up', 'text-scroll-down');
      txtEl.style.animation = 'none';
    }
    const tToggle = document.getElementById('toggle-text');
    if (tToggle) tToggle.checked = false;
  }

  // Pointer down: tap on video to toggle play/pause immediately
  video.onpointerdown = function(e) {
    if (e.target === video || e.target.id === 'video-viewport') {
      video.muted = false;
      if (video.paused) {
        video.play().catch(() => {});
      } else {
        video.pause();
      }
    }
  };

  // ⚡ Zero-copy instant preview via URL.createObjectURL directly
  let blobSuccess = false;
  try {
    if (state.localVideoUrl && state.localVideoUrl.startsWith('blob:')) {
      URL.revokeObjectURL(state.localVideoUrl);
    }
    const blobUrl = URL.createObjectURL(file);
    video.src = blobUrl;
    state.localVideoUrl = blobUrl;
    video.playsInline = true;
    video.setAttribute('playsinline', '');
    video.setAttribute('webkit-playsinline', '');
    video.muted = false;
    video.load();
    video.play().then(() => {
      console.log("Local preview playing smoothly");
    }).catch(() => {
      video.muted = true;
      video.play().catch(e => console.warn("Deferred play:", e));
    });
    blobSuccess = true;
  } catch (err) {
    console.warn("Direct blob preview error, falling back:", err);
  }

  const isNativeApp = (typeof window.AndroidNative !== 'undefined') ||
                      (typeof window.Capacitor !== 'undefined' && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform());

  if (isNativeApp) {
    // ⚡ Android Native APK with LocalVideoServer (background sync only)
    const streamBaseUrl = (window.AndroidNative && window.AndroidNative.getVideoUrl) ?
      window.AndroidNative.getVideoUrl() : 'http://127.0.0.1:8080/local_video.mp4';

    fetch('http://127.0.0.1:8080/upload_preview', {
      method: 'POST',
      body: file
    }).then(r => r.json()).then(data => {
      if (!blobSuccess && data && data.url) {
        window.onNativeVideoReady(data.url);
      }
    }).catch(() => {
      if (!blobSuccess) {
        window.onNativeVideoReady(streamBaseUrl);
      }
    });
  }

  video.onloadedmetadata = function() {
    const isLandscape = (video.videoWidth || 9) > (video.videoHeight || 16);
    const vp = document.getElementById('video-viewport');
    if (vp) {
      vp.style.aspectRatio = isLandscape ? '16 / 9' : '9 / 16';
    }
    updateVideoTime();
    updateBlurBoxLimits();
    updateBlurBoxFromSliders();
  };
  video.ontimeupdate = updateVideoTime;
  video.onplay = () => {
    updateBlurBoxLimits();
    if (state.sponsor && state.sponsor.enabled) startSponsorCycle();
  };
}

let _isUploadingVideo = false;
function handleVideoUpload(inputOrFile) {
  let file = inputOrFile;
  if (inputOrFile && inputOrFile.files && inputOrFile.files.length > 0) {
    file = inputOrFile.files[0];
  } else if (inputOrFile && inputOrFile.target && inputOrFile.target.files && inputOrFile.target.files.length > 0) {
    file = inputOrFile.target.files[0];
  }
  if (!file) return;

  state.videoFile = file;
  state.videoFilename = file.name;
  state.videoUploaded = false;

  const placeholder = document.getElementById('video-placeholder');
  if (placeholder) placeholder.style.display = 'none';

  // ⚡ 1. Load Local Video Preview via Hardware-Accelerated Stream
  loadVideoPreview(file);

  // ⚡ 2. Auto-Upload to Server in Background for AI Processing
  const uploadFormData = new FormData();
  uploadFormData.append('file', file);
  state.isUploading = true;
  fetch(API_BASE + '/api/upload', { method: 'POST', body: uploadFormData })
    .then(async r => {
      const ct = r.headers.get('content-type') || '';
      if (!r.ok || !ct.includes('application/json')) {
        throw new Error(`HTTP ${r.status}`);
      }
      return r.json();
    })
    .then(data => {
      state.isUploading = false;
      if (data.status === 'ok') {
        state.videoFilename = data.filename;
        state.videoUploaded = true;
        console.log('Background upload completed:', data.filename);
      }
    })
    .catch(err => {
      state.isUploading = false;
      console.warn('Background upload status:', err);
    });
}

async function handleSrtUpload(input) {
  if (!input.files || input.files.length === 0) return;
  const file = input.files[0];
  const reader = new FileReader();
  reader.onload = (e) => {
    state.srtContent = e.target.result;
    document.getElementById('subtitles-preview-area').value = state.srtContent.substring(0, 500) + '...';
    showToast('✓ បានបញ្ចូលឯកសារ Subtitle SRT');
  };
  reader.readAsText(file);
}

let isUserScrubbing = false;
function updateVideoTime() {
  const video = document.getElementById('previewVideo') || document.getElementById('preview-video') || window.previewVideo;
  if (!video) return;
  const cur = Math.floor(video.currentTime || 0);
  const dur = Math.floor(video.duration || 0);
  const format = (s) => `${Math.floor(s/60).toString().padStart(2, '0')}:${(s%60).toString().padStart(2, '0')}`;
  const el = document.getElementById('video-time-display');
  if (el) el.innerText = `${format(cur)} / ${format(dur)}`;
  const scrubber = document.getElementById('video-scrubber');
  if (scrubber && dur > 0 && !isUserScrubbing) {
    scrubber.value = ((video.currentTime || 0) / dur) * 100;
  }
}

function onScrubVideo(val) {
  const video = document.getElementById('previewVideo') || document.getElementById('preview-video') || window.previewVideo;
  if (video && video.duration) {
    isUserScrubbing = true;
    video.currentTime = (val / 100) * video.duration;
    updateVideoTime();
    setTimeout(() => { isUserScrubbing = false; }, 180);
  }
}

function toggleCornerMute() {
  const video = document.getElementById('previewVideo') || document.getElementById('preview-video') || previewVideo;
  const btn = document.getElementById('btn-corner-mute');
  if (!video) return;
  video.muted = !video.muted;
  if (btn) {
    btn.innerText = video.muted ? 'Unmute' : 'Mute';
    btn.style.background = video.muted ? '#64748b' : '#ef4444';
  }
}



// ══════════════════════════════════════════════════════════
// ⚡ 4. CHINESE-TO-KHMER TRANSLATION & TTS
// ══════════════════════════════════════════════════════════
async function triggerAiTranslation() {
  const customText = document.getElementById('translate-input-text').value.trim();
  showToast('⚡ AI កំពុងស្ដាប់សំឡេងចិន និងបកប្រែជាភាសាខ្មែរ...');

  try {
    const payload = {};
    if (state.srtContent) {
      payload.srt_content = state.srtContent;
    } else if (state.videoFilename) {
      payload.video_filename = state.videoFilename;
    } else if (customText) {
      payload.text = customText;
    } else {
      payload.text = '董事长，这是本季度的项目策划，请您过目。';
    }

    const res = await fetch(API_BASE + '/api/translate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();

    if (data.status === 'ok') {
      if (data.translated_srt) {
        state.translatedSrt = data.translated_srt;
        document.getElementById('subtitles-preview-area').value = data.translated_srt;
        if (data.translated_text) {
          document.getElementById('translate-result-text').innerText = data.translated_text;
        }
        showToast(`✓ AI បកប្រែបាន ${data.cues_count || ''} ឃ្លាជោគជ័យ!`);
      } else {
        document.getElementById('translate-result-text').innerText = data.translated;
        showToast('✓ បកប្រែជោគជ័យ!');
      }
    } else {
      showToast(data.error ? ('⚠️ ' + data.error) : '⚠️ ការបកប្រែមានបញ្ហា');
    }
  } catch (e) {
    showToast('⚠️ មិនអាចភ្ជាប់ទៅកាន់ប្រព័ន្ធបកប្រែបានទេ');
  }
}

async function triggerKhmerTts() {
  const text = document.getElementById('tts-input-text').value.trim() || 
               document.getElementById('translate-result-text').innerText || 
               'សូមស្វាគមន៍មកកាន់ការទស្សនារឿងភាគចិន នាគហ្សង បកប្រែ AI';

  showToast('🎙️ កំពុងបង្កើតសំឡេងអានខ្មែរ AI...');
  try {
    const res = await fetch(API_BASE + '/api/tts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: text,
        voice: state.voice,
        speed: state.voiceSpeed,
        pitch: state.pitch
      })
    });
    const data = await res.json();
    if (data.status === 'ok') {
      const audio = new Audio(data.audio_url);
      audio.play();
      showToast(`✓ សំឡេងខ្មែរ (${state.voice === 'male' ? 'ពិសិដ្ឋ' : 'ស្រីមុំ'}) បង្កើតជោគជ័យ!`);
    } else {
      showToast(data.error ? ('⚠️ ' + data.error) : '⚠️ បរាជ័យក្នុងការបង្កើតសំឡេង');
    }
  } catch (e) {
    showToast('⚠️ មិនអាចភ្ជាប់ទៅកាន់ម៉ាស៊ីនសំឡេងបានទេ');
  }
}

// ══════════════════════════════════════════════════════════
// ⚡ 5. OVERLAYS CONTROLS (Live reflected on left 9:16 preview)
// ══════════════════════════════════════════════════════════
function toggleBlurOverlay(enabled) {
  state.blurMask.enabled = enabled;
  const blur = document.getElementById('blur-box-element') || document.getElementById('blur-overlay-box') || blurBox;
  if (blur) {
    blur.classList.toggle('active-visible', enabled);
    blur.style.display = enabled ? 'block' : 'none';
    if (enabled) {
      blur.style.visibility = 'visible';
      blur.style.opacity = '1';
    }
  }
  const toggle = document.getElementById('toggle-blur');
  if (toggle && toggle.checked !== enabled) toggle.checked = enabled;

  if (enabled) {
    centerBlurBox();
    updateBlurBox();
  }
  showToast(enabled ? '✓ បានបើកផ្ទាំងព្រិលចំកណ្តាលវីដេអូ (Center Blur Mask)' : 'បានបិទផ្ទាំងព្រិល');
}

function toggleLogoOverlay(enabled) {
  state.logoOverlay.enabled = enabled;
  logoElement.classList.toggle('active-visible', enabled);
  showToast(enabled ? '✓ បានបើក Logo' : 'បានបិទ Logo');
}

function toggleTextOverlay(enabled) {
  state.textOverlay.enabled = !!enabled;
  const txtEl = document.getElementById('text-overlay-element') || textElement;
  const toggle = document.getElementById('toggle-text');
  if (toggle) toggle.checked = !!enabled;

  if (enabled) {
    // ⚡ Item 1 Fix: Continuous Smooth Upward Marquee Motion when turned on
    state.textOverlay.motion = 'up';
    if (txtEl) {
      txtEl.style.removeProperty('top');
      txtEl.style.removeProperty('left');
      txtEl.style.removeProperty('bottom');
      txtEl.style.removeProperty('right');
      txtEl.style.setProperty('display', 'flex', 'important');
      txtEl.classList.add('active-visible', 'text-scroll-up');
      txtEl.classList.remove('text-scroll-down');
      txtEl.style.setProperty('animation', `textScrollUp ${state.textOverlay.speedSec || 8.0}s linear infinite`, 'important');
    }
    ['none', 'up', 'down'].forEach(m => {
      const btn = document.getElementById(`text-motion-${m}`);
      if (btn) btn.classList.toggle('active', m === 'up');
    });
    applyTextMotionStyles();
    showToast('✓ បានបើកអក្សរ Dual-Tone (រត់ឡើងលើ Live Motion)');
  } else {
    if (txtEl) {
      txtEl.style.setProperty('display', 'none', 'important');
      txtEl.classList.remove('active-visible', 'text-scroll-up', 'text-scroll-down');
      txtEl.style.animation = 'none';
    }
    showToast('បានបិទអក្សរ');
  }
  updateDualTonePreview();
}

function setQuickTextColor(colorHex) {
  const p1Col = document.getElementById('text-part1-color');
  const p2Col = document.getElementById('text-part2-color');
  if (p1Col) p1Col.value = colorHex;
  if (p2Col) p2Col.value = colorHex;
  state.textPart1.color = colorHex;
  state.textPart2.color = colorHex;
  updateDualTonePreview();
  showToast(`✓ បានប្ដូរពណ៌អក្សរ: ${colorHex}`);
}

function setTextPartColor(partNum, colorHex) {
  if (partNum === 1) {
    const p1Col = document.getElementById('text-part1-color');
    if (p1Col) p1Col.value = colorHex;
    state.textPart1.color = colorHex;
  } else {
    const p2Col = document.getElementById('text-part2-color');
    if (p2Col) p2Col.value = colorHex;
    state.textPart2.color = colorHex;
  }
  updateDualTonePreview();
  showToast(`✓ ពណ៌ពាក្យ ${partNum}: ${colorHex}`);
}

function toggleTextTransparentMode(enabled) {
  state.textOverlay.transparentMode = enabled;
  const rendered = document.getElementById('rendered-text-val');
  const txtEl = document.getElementById('text-overlay-element');
  if (rendered) {
    rendered.classList.toggle('transparent-mode', enabled);
  }
  if (txtEl) {
    txtEl.classList.toggle('transparent-mode', enabled);
  }
  const p1Span = document.getElementById('text-part1-preview');
  const p2Span = document.getElementById('text-part2-preview');
  if (enabled) {
    if (p1Span) { p1Span.style.textShadow = 'none'; p1Span.style.webkitTextStroke = 'none'; }
    if (p2Span) { p2Span.style.textShadow = 'none'; p2Span.style.webkitTextStroke = 'none'; }
  } else {
    updateDualTonePreview();
  }
  showToast(enabled ? '✓ បានដោះផ្ទៃខាងក្រោយ (Transparent Mode)' : 'បានបិទ Transparent Mode');
}

function updateTextPosition() {
  const x = parseInt(document.getElementById('text-x-slider')?.value || 15);
  const y = parseInt(document.getElementById('text-y-slider')?.value || 30);
  state.textOverlay.x = x;
  state.textOverlay.y = y;
  if (textElement) {
    textElement.style.left = `${x}px`;
    textElement.style.top = `${y}px`;
  }
}

// ── TEXT MOTION CONTROLS (UP / DOWN / NONE + 60FPS SPEED) ──
function setTextMotion(mode) {
  state.textOverlay.motion = mode;
  ['none', 'up', 'down'].forEach(m => {
    const btn = document.getElementById(`text-motion-${m}`);
    if (btn) btn.classList.toggle('active', m === mode);
  });
  applyTextMotionStyles();
  showToast(mode === 'none' ? 'អក្សរនៅមួយកន្លែង (Static)' : (mode === 'up' ? '⬆️ អក្សររត់ពីក្រោមឡើងលើ' : '⬇️ អក្សររត់ពីលើចុះក្រោម'));
}

function applyTextMotionStyles() {
  const textEl = document.getElementById('text-overlay-element') || textElement;
  if (!textEl) return;
  const motion = state.textOverlay.motion || 'none';
  const speed = state.textOverlay.speedSec || 8.0;

  textEl.style.removeProperty('top');
  textEl.style.removeProperty('left');
  textEl.style.removeProperty('bottom');
  textEl.style.removeProperty('right');
  textEl.style.setProperty('--text-speed', `${speed}s`);

  if (motion === 'up') {
    textEl.style.left = '0px';
    textEl.style.right = '0px';
    textEl.style.width = '100%';
    textEl.style.textAlign = 'center';
    textEl.style.setProperty('display', 'flex', 'important');
    textEl.style.justifyContent = 'center';
    textEl.style.alignItems = 'center';
    textEl.classList.remove('text-scroll-down');
    textEl.classList.add('text-scroll-up', 'active-visible');
    textEl.style.setProperty('animation', `textScrollUp ${speed}s linear infinite`, 'important');
  } else if (motion === 'down') {
    textEl.style.left = '0px';
    textEl.style.right = '0px';
    textEl.style.width = '100%';
    textEl.style.textAlign = 'center';
    textEl.style.setProperty('display', 'flex', 'important');
    textEl.style.justifyContent = 'center';
    textEl.style.alignItems = 'center';
    textEl.classList.remove('text-scroll-up');
    textEl.classList.add('text-scroll-down', 'active-visible');
    textEl.style.setProperty('animation', `textScrollDown ${speed}s linear infinite`, 'important');
  } else {
    textEl.classList.remove('text-scroll-up', 'text-scroll-down');
    textEl.style.animation = 'none';
    textEl.style.setProperty('display', state.textOverlay.enabled ? 'block' : 'none', 'important');
    updateTextPosition();
  }
}

// ── DUAL-TONE TEXT PREVIEW ─────────────────────────────────
function updateDualTonePreview() {
  // Read Part 1
  state.textPart1.text = document.getElementById('text-part1-input')?.value || 'នាគហ្សង';
  state.textPart1.color = document.getElementById('text-part1-color')?.value || '#f59e0b';
  state.textPart1.effect = document.getElementById('text-part1-effect')?.value || 'glow';
  state.textPart1.outlineColor = document.getElementById('text-part1-outline-color')?.value || '#000000';

  // Read Part 2
  state.textPart2.text = document.getElementById('text-part2-input')?.value || 'បកប្រែ';
  state.textPart2.color = document.getElementById('text-part2-color')?.value || '#22d3ee';
  state.textPart2.effect = document.getElementById('text-part2-effect')?.value || 'shadow';
  state.textPart2.outlineColor = document.getElementById('text-part2-outline-color')?.value || '#000000';

  // Read font & size
  state.textOverlay.font = document.getElementById('text-font-select')?.value || "'Moul', serif";
  const sizeVal = parseInt(document.getElementById('text-size-slider')?.value || '26', 10);
  if (sizeVal) state.textOverlay.size = sizeVal;

  // Ensure text overlay element is visible if enabled
  const txtEl = document.getElementById('text-overlay-element') || textElement;
  if (txtEl) {
    if (!state.textOverlay.enabled) {
      txtEl.style.setProperty('display', 'none', 'important');
      txtEl.classList.remove('active-visible', 'text-scroll-up', 'text-scroll-down');
      txtEl.style.animation = 'none';
    } else {
      txtEl.classList.add('active-visible');
      const motion = state.textOverlay.motion || 'up';
      txtEl.style.setProperty('display', 'flex', 'important');
      if (!txtEl.classList.contains('text-scroll-' + motion)) {
        applyTextMotionStyles();
      }
    }
  }

  // Show/hide outline rows
  const p1eff = state.textPart1.effect;
  const p1outRow = document.getElementById('part1-outline-row');
  if (p1outRow) p1outRow.style.display = p1eff === 'outline' ? 'flex' : 'none';

  const p2eff = state.textPart2.effect;
  const p2outRow = document.getElementById('part2-outline-row');
  if (p2outRow) p2outRow.style.display = p2eff === 'outline' ? 'flex' : 'none';

  // Update preview spans
  const p1Span = document.getElementById('text-part1-preview');
  const p2Span = document.getElementById('text-part2-preview');
  if (p1Span) {
    p1Span.innerText = state.textPart1.text;
    p1Span.style.color = state.textPart1.color;
    p1Span.style.fontFamily = state.textOverlay.font;
    p1Span.style.fontSize = (state.textOverlay.size || 26) + 'px';
    _applyEffectToSpan(p1Span, state.textPart1.effect, state.textPart1.color, state.textPart1.outlineColor);
  }
  if (p2Span) {
    p2Span.innerText = ' ' + state.textPart2.text;
    p2Span.style.color = state.textPart2.color;
    p2Span.style.fontFamily = state.textOverlay.font;
    p2Span.style.fontSize = (state.textOverlay.size || 26) + 'px';
    _applyEffectToSpan(p2Span, state.textPart2.effect, state.textPart2.color, state.textPart2.outlineColor);
  }
}

function _applyEffectToSpan(span, effect, color, outlineColor) {
  span.style.textShadow = '';
  span.style.webkitTextStroke = '';

  if (state.textOverlay.transparentMode) {
    return;
  }

  switch (effect) {
    case 'shadow':
      span.style.textShadow = '2px 2px 4px rgba(0,0,0,0.85)';
      break;
    case 'glow':
      span.style.textShadow = `0 0 8px ${color}, 0 0 20px ${color}88, 0 0 40px ${color}44`;
      break;
    case 'outline':
      span.style.webkitTextStroke = `2px ${outlineColor || '#000'}`;
      break;
    default:
      break;
  }
}


function getVideoDimensions() {
  const v = document.getElementById('previewVideo') || previewVideo;
  const vp = document.getElementById('video-viewport') || videoViewport;
  let w = 280;
  let h = 320;
  if (v && v.style.display !== 'none' && v.clientWidth > 0 && v.clientHeight > 0) {
    w = v.clientWidth;
    h = v.clientHeight;
  } else if (vp && vp.clientWidth > 0 && vp.clientHeight > 0) {
    w = vp.clientWidth;
    h = vp.clientHeight;
  }
  return { w: Math.max(100, Math.floor(w)), h: Math.max(80, Math.floor(h)) };
}

// ── CENTER BLUR BOX IN VIDEO FRAME ──────
function centerBlurBox() {
  const video = document.getElementById('previewVideo') || previewVideo;
  const { w: vidW, h: vidH } = getVideoDimensions();
  const maxW = (video && video.clientWidth > 0) ? video.clientWidth : (vidW || 320);
  const maxH = (video && video.clientHeight > 0) ? video.clientHeight : (vidH || 450);

  const wSlider = document.getElementById('blurWidthSlider') || document.getElementById('blur-w-slider');
  const hSlider = document.getElementById('blurHeightSlider') || document.getElementById('blur-h-slider');
  const xSlider = document.getElementById('blurXSlider') || document.getElementById('blur-x-slider');
  const ySlider = document.getElementById('blurYSlider') || document.getElementById('blur-y-slider');

  const w = Math.min(maxW, parseInt(wSlider?.value || state.blurMask.w || 140));
  const h = Math.min(maxH, parseInt(hSlider?.value || state.blurMask.h || 45));

  const centerX = Math.max(0, Math.floor((maxW - w) / 2));
  const centerY = Math.max(0, Math.floor((maxH - h) / 2));

  state.blurMask.w = w;
  state.blurMask.h = h;
  state.blurMask.x = centerX;
  state.blurMask.y = centerY;

  if (wSlider) {
    wSlider.max = maxW;
    wSlider.value = w;
  }
  if (hSlider) {
    hSlider.max = maxH;
    hSlider.value = h;
  }
  if (xSlider) {
    xSlider.max = Math.max(0, maxW - w);
    xSlider.value = centerX;
  }
  if (ySlider) {
    ySlider.max = Math.max(0, maxH - h);
    ySlider.value = centerY;
  }

  const wVal = document.getElementById('blur-w-val') || document.getElementById('blurWidthVal');
  const hVal = document.getElementById('blur-h-val') || document.getElementById('blurHeightVal');
  const xVal = document.getElementById('blur-x-val') || document.getElementById('blurXVal');
  const yVal = document.getElementById('blur-y-val') || document.getElementById('blurYVal');
  if (wVal) wVal.innerText = `${w}px`;
  if (hVal) hVal.innerText = `${h}px`;
  if (xVal) xVal.innerText = `${centerX}px`;
  if (yVal) yVal.innerText = `${centerY}px`;

  const blurOverlayBox = document.getElementById('blur-box-element') || document.getElementById('blur-overlay-box') || blurBox;
  if (blurOverlayBox) {
    blurOverlayBox.style.left = `${centerX}px`;
    blurOverlayBox.style.top = `${centerY}px`;
    blurOverlayBox.style.width = `${w}px`;
    blurOverlayBox.style.height = `${h}px`;
    blurOverlayBox.style.maxWidth = `${maxW}px`;
    blurOverlayBox.style.maxHeight = `${maxH}px`;
  }
}

// ── BLUR BOX SLIDERS (STRICT BOUNDS TO EXACT VIDEO FRAME) ──────
function updateBlurBox() {
  const vp = document.getElementById('video-preview-wrapper') || document.getElementById('video-viewport');
  const video = document.getElementById('video-player') || document.getElementById('previewVideo');
  const blurBox = document.getElementById('blur-box-element') || document.getElementById('blur-overlay-box');
  if (!blurBox) return;

  let vidW = (video && video.clientWidth > 0) ? video.clientWidth : (vp && vp.clientWidth > 0 ? vp.clientWidth : 240);
  let vidH = (video && video.clientHeight > 0) ? video.clientHeight : (vp && vp.clientHeight > 0 ? vp.clientHeight : 400);

  // Ensure parent container strictly clips any potential overflow
  if (vp) {
    vp.style.overflow = 'hidden';
    vp.style.position = 'relative';
  }
  if (blurBox.parentElement) {
    blurBox.parentElement.style.overflow = 'hidden';
    blurBox.parentElement.style.position = 'relative';
  }

  const wSlider = document.getElementById('blurWidthSlider') || document.getElementById('blur-w-slider');
  const hSlider = document.getElementById('blurHeightSlider') || document.getElementById('blur-h-slider');
  const xSlider = document.getElementById('blurXSlider') || document.getElementById('blur-x-slider');
  const ySlider = document.getElementById('blurYSlider') || document.getElementById('blur-y-slider');

  let x = parseInt(xSlider?.value || (state.blurMask && state.blurMask.x) || 10);
  let y = parseInt(ySlider?.value || (state.blurMask && state.blurMask.y) || 10);
  x = Math.max(0, Math.min(x, vidW - 20));
  y = Math.max(0, Math.min(y, vidH - 15));

  const maxAllowedW = Math.max(20, vidW - x);
  const maxAllowedH = Math.max(15, vidH - y);

  if (wSlider) {
    wSlider.max = vidW;
  }
  if (hSlider) {
    hSlider.max = vidH;
  }

  let w = parseInt(wSlider?.value || (state.blurMask && state.blurMask.w) || 130);
  let h = parseInt(hSlider?.value || (state.blurMask && state.blurMask.h) || 45);

  // Hard Clamp: w can NEVER exceed (vidW - x), ensuring 0px leak beyond video edge
  w = Math.max(20, Math.min(w, maxAllowedW));
  h = Math.max(15, Math.min(h, maxAllowedH));

  if (xSlider) xSlider.max = Math.max(0, vidW - w);
  if (ySlider) ySlider.max = Math.max(0, vidH - h);

  // Apply strictly bounded dimensions:
  blurBox.style.width = w + 'px';
  blurBox.style.height = h + 'px';
  blurBox.style.maxWidth = `${maxAllowedW}px`;
  blurBox.style.maxHeight = `${maxAllowedH}px`;
  blurBox.style.left = x + 'px';
  blurBox.style.top = y + 'px';
  blurBox.style.boxSizing = 'border-box';
  blurBox.style.overflow = 'hidden';

  state.blurMask.w = w;
  state.blurMask.h = h;
  state.blurMask.x = x;
  state.blurMask.y = y;

  const wVal = document.getElementById('blur-w-val') || document.getElementById('blurWidthVal');
  const hVal = document.getElementById('blur-h-val') || document.getElementById('blurHeightVal');
  const xVal = document.getElementById('blur-x-val') || document.getElementById('blurXVal');
  const yVal = document.getElementById('blur-y-val') || document.getElementById('blurYVal');
  if (wVal) wVal.innerText = w + 'px';
  if (hVal) hVal.innerText = h + 'px';
  if (xVal) xVal.innerText = x + 'px';
  if (yVal) yVal.innerText = y + 'px';
}

function updateBlurBoxFromSliders() {
  updateBlurBox();
}

function updateBlurBoxLimits() {
  updateBlurBox();
}

function updateBlurIntensity(val) {
  if (!state.blurMask.enabled) {
    state.blurMask.enabled = true;
    const toggle = document.getElementById('toggle-blur');
    if (toggle) toggle.checked = true;
    if (blurBox) {
      blurBox.classList.add('active-visible');
      blurBox.style.display = 'block';
    }
  }
  const intVal = parseInt(val) || 25;
  state.blurMask.intensity = intVal;
  let label = `${intVal}`;
  if (intVal <= 15) label += ' (ស្រាល)';
  else if (intVal <= 35) label += ' (មធ្យម)';
  else label += ' (ខ្លាំង)';
  const labelEl = document.getElementById('blur-intensity-val');
  if (labelEl) labelEl.innerText = label;
  if (blurBox) {
    const px = Math.max(3, Math.round(intVal / 1.5));
    blurBox.style.backdropFilter = `blur(${px}px)`;
    blurBox.style.webkitBackdropFilter = `blur(${px}px)`;
  }
}

function setBlurPreset(level) {
  let val = 25;
  if (level === 'light') val = 10;
  else if (level === 'strong') val = 45;
  const slider = document.getElementById('blur-intensity-slider');
  if (slider) slider.value = val;
  ['btn-blur-light', 'btn-blur-med', 'btn-blur-strong'].forEach(id => {
    document.getElementById(id)?.classList.remove('active');
  });
  if (level === 'light') document.getElementById('btn-blur-light')?.classList.add('active');
  else if (level === 'medium') document.getElementById('btn-blur-med')?.classList.add('active');
  else if (level === 'strong') document.getElementById('btn-blur-strong')?.classList.add('active');
  updateBlurIntensity(val);
}

function updateBlurTint(val) {
  if (!state.blurMask.enabled) {
    state.blurMask.enabled = true;
    const toggle = document.getElementById('toggle-blur');
    if (toggle) toggle.checked = true;
    if (blurBox) {
      blurBox.classList.add('active-visible');
      blurBox.style.display = 'block';
    }
  }
  const pct = parseInt(val) || 0;
  state.blurMask.tintOpacity = pct / 100.0;
  const tintValEl = document.getElementById('blur-tint-val');
  if (tintValEl) tintValEl.innerText = `${pct}%`;
  if (blurBox) {
    blurBox.style.backgroundColor = `rgba(0, 0, 0, ${state.blurMask.tintOpacity})`;
  }
}

function setBlurCorner(corner) {
  const { w: vidW, h: vidH } = getVideoDimensions();
  const w = Math.min(vidW, state.blurMask.w || 140);
  const h = Math.min(vidH, state.blurMask.h || 45);
  let x = 10, y = 10;
  if (corner === 'top-left') { x = 10; y = 10; }
  else if (corner === 'top-right') { x = Math.max(0, vidW - w - 10); y = 10; }
  else if (corner === 'bottom-left') { x = 10; y = Math.max(0, vidH - h - 10); }
  else if (corner === 'bottom-right') { x = Math.max(0, vidW - w - 10); y = Math.max(0, vidH - h - 10); }

  const xSlider = document.getElementById('blur-x-slider');
  const ySlider = document.getElementById('blur-y-slider');
  if (xSlider) xSlider.value = x;
  if (ySlider) ySlider.value = y;
  updateBlurBoxFromSliders();
}

// ── SPONSOR CONTROLS (2-LINE CONCISE SPONSOR) ────
// ── SPONSOR CONTROLS (DYNAMIC POP-UP ANIMATED & TIMER) ────
let sponsorCycleTimer = null;
let sponsorExitTimer = null;

function setSponsorDuration(sec) {
  const val = parseInt(sec) || 15;
  state.sponsor.duration = val;
  const valEl = document.getElementById('sponsor-duration-val');
  if (valEl) valEl.innerText = `${val}s`;
  const slider = document.getElementById('sponsor-duration-slider');
  if (slider && parseInt(slider.value) !== val) slider.value = val;

  [10, 15, 20].forEach(d => {
    const btn = document.getElementById(`sponsor-dur-${d}`);
    if (btn) btn.classList.toggle('active', d === val);
  });

  restartSponsorCycle();
}

function startSponsorCycle() {
  stopSponsorCycle();
  if (!state.sponsor || !state.sponsor.enabled) return;

  const bar = document.getElementById('sponsor-banner-bar') || document.getElementById('sponsor-box');
  const sponsorEl = document.getElementById('sponsor-overlay-element') || sponsorElement;
  if (!bar || !sponsorEl) return;

  sponsorEl.style.display = 'flex';
  sponsorEl.classList.add('active-visible');
  sponsorEl.style.visibility = 'visible';
  sponsorEl.style.opacity = '1';
  initSponsorRotator();

  // Trigger Dynamic Unroll Open animation (Scale-X Expand & Glow)
  bar.classList.remove('sponsor-exiting');
  bar.classList.add('sponsor-entering');

  const durationMs = (state.sponsor.duration || 15) * 1000;

  // After duration ends -> Trigger Roll-Up Close animation
  sponsorExitTimer = setTimeout(() => {
    bar.classList.remove('sponsor-entering');
    bar.classList.add('sponsor-exiting');

    setTimeout(() => {
      if (bar.classList.contains('sponsor-exiting')) {
        if (sponsorEl) {
          sponsorEl.style.display = 'none';
          sponsorEl.classList.remove('active-visible');
        }
        bar.classList.remove('sponsor-exiting');
      }
    }, 550);

    // Pause 3.5s before next unroll cycle
    sponsorCycleTimer = setTimeout(() => {
      if (state.sponsor && state.sponsor.enabled) {
        startSponsorCycle();
      }
    }, 3500);
  }, durationMs);
}

function stopSponsorCycle() {
  if (sponsorExitTimer) clearTimeout(sponsorExitTimer);
  if (sponsorCycleTimer) clearTimeout(sponsorCycleTimer);
  sponsorExitTimer = null;
  sponsorCycleTimer = null;
}

function restartSponsorCycle() {
  stopSponsorCycle();
  if (state.sponsor && state.sponsor.enabled) {
    startSponsorCycle();
  }
}

function toggleSponsorOverlay(enabled) {
  state.sponsor.enabled = enabled;
  const toggle = document.getElementById('toggle-sponsor');
  if (toggle && toggle.checked !== enabled) toggle.checked = enabled;
  const sponsorEl = document.getElementById('sponsor-overlay-element') || sponsorElement;
  if (sponsorEl) {
    sponsorEl.classList.toggle('active-visible', enabled);
    sponsorEl.style.display = enabled ? 'flex' : 'none';
    if (enabled) {
      sponsorEl.style.visibility = 'visible';
      sponsorEl.style.opacity = '1';
    }
  }
  updateSponsorContent();
  if (enabled) {
    startSponsorCycle();
  } else {
    stopSponsorCycle();
    const bar = document.getElementById('sponsor-banner-bar') || document.getElementById('sponsor-box');
    if (bar) bar.classList.remove('sponsor-entering', 'sponsor-exiting');
  }
  showToast(enabled ? `✓ បានបើកដំណើរការ Sponsor (${state.sponsor.duration || 15}s Pop-up)` : 'បានបិទ Sponsor');
}

function updateSponsorContent() {
  const topText = (document.getElementById('sponsor-top-input')?.value || document.getElementById('sponsor-brand-input')?.value || '✨ ទទួលផ្សាយពាណិជ្ជកម្ម / Sponsor').trim();
  const bottomText = (document.getElementById('sponsor-bottom-input')?.value || document.getElementById('sponsor-contact-input')?.value || '📞 088 9 111 400 | Telegram').trim();
  const color = document.getElementById('sponsor-color-picker')?.value || '#f59e0b';
  const size = parseInt(document.getElementById('sponsor-size-slider')?.value || '11', 10);
  const xPercent = parseInt(document.getElementById('sponsor-x-slider')?.value || (state.sponsor.xPercent || 50), 10);
  const yPercent = parseInt(document.getElementById('sponsor-y-slider')?.value || (state.sponsor.yPercent || 88), 10);
  const bg = document.getElementById('sponsor-bg-select')?.value || 'rgba(8, 6, 18, 0.90)';

  state.sponsor.topLine = topText;
  state.sponsor.bottomLine = bottomText;
  state.sponsor.color = color;
  state.sponsor.fontSize = size;
  state.sponsor.xPercent = xPercent;
  state.sponsor.yPercent = yPercent;
  state.sponsor.bgColor = bg;

  const topEl = document.getElementById('sponsor-top-tag') || document.getElementById('sponsor-brand-tag');
  const bottomEl = document.getElementById('sponsor-bottom-tag') || document.getElementById('sponsor-contact-tag');

  if (topEl) {
    topEl.innerText = topText;
    topEl.style.fontSize = `${size}px`;
  }
  if (bottomEl) {
    bottomEl.innerText = bottomText;
    bottomEl.style.fontSize = `${size}px`;
  }
  const bannerBar = document.getElementById('sponsor-banner-bar') || document.getElementById('sponsor-box');
  if (bannerBar) {
    bannerBar.style.maxWidth = '100%';
    bannerBar.style.width = '100%';
    bannerBar.style.boxSizing = 'border-box';
    bannerBar.style.fontSize = `${size}px`;
  }
  const sponsorEl = document.getElementById('sponsor-overlay-element') || sponsorElement;
  if (sponsorEl) {
    sponsorEl.style.display = state.sponsor.enabled ? 'flex' : 'none';
    sponsorEl.style.maxWidth = '90%';
    sponsorEl.style.width = '90%';
    sponsorEl.style.minWidth = '90%';
    sponsorEl.style.boxSizing = 'border-box';
    sponsorEl.style.left = `${xPercent}%`;
    sponsorEl.style.top = `${yPercent}%`;
    sponsorEl.style.bottom = 'auto';
    sponsorEl.style.right = 'auto';
    sponsorEl.style.transform = 'translate(-50%, -50%)';
  }
}

// ── Dynamic 3-second Sponsor Text Rotator Loop ────
let sponsorRotatorInterval = null;
let currentSponsorPhraseIndex = 0;

function initSponsorRotator() {
  if (sponsorRotatorInterval) clearInterval(sponsorRotatorInterval);
  const phrases = [
    document.getElementById('sponsor-phrase-1'),
    document.getElementById('sponsor-phrase-2'),
    document.getElementById('sponsor-phrase-3')
  ].filter(Boolean);

  if (phrases.length <= 1) return;

  const animClasses = ['pop-in', 'slide-in', 'zoom-in'];

  sponsorRotatorInterval = setInterval(() => {
    const sponsorEl = document.getElementById('sponsor-overlay-element') || sponsorElement;
    if (!sponsorEl || sponsorEl.style.display === 'none' || !sponsorEl.classList.contains('active-visible')) {
      return;
    }
    phrases.forEach((p) => {
      p.classList.remove('active', 'pop-in', 'slide-in', 'zoom-in');
    });
    currentSponsorPhraseIndex = (currentSponsorPhraseIndex + 1) % phrases.length;
    const nextPhrase = phrases[currentSponsorPhraseIndex];
    if (nextPhrase) {
      const anim = animClasses[currentSponsorPhraseIndex % animClasses.length];
      nextPhrase.classList.add('active', anim);
    }
  }, 3000);
}
window.initSponsorRotator = initSponsorRotator;

function setSponsorPosition(pos) {
  state.sponsor.position = pos;
  document.getElementById('sponsor-pos-bottom')?.classList.toggle('active', pos === 'bottom');
  document.getElementById('sponsor-pos-top')?.classList.toggle('active', pos === 'top');
  document.getElementById('sponsor-pos-center')?.classList.toggle('active', pos === 'center');
  document.getElementById('sponsor-pos-left')?.classList.toggle('active', pos === 'left');
  document.getElementById('sponsor-pos-right')?.classList.toggle('active', pos === 'right');
  const ySlider = document.getElementById('sponsor-y-slider');
  const yVal = document.getElementById('sponsor-y-val');
  const xSlider = document.getElementById('sponsor-x-slider');
  const xVal = document.getElementById('sponsor-x-val');

  if (pos === 'top') {
    state.sponsor.yPercent = 8;
    state.sponsor.xPercent = 50;
  } else if (pos === 'center') {
    state.sponsor.yPercent = 50;
    state.sponsor.xPercent = 50;
  } else if (pos === 'left') {
    state.sponsor.xPercent = 25;
  } else if (pos === 'right') {
    state.sponsor.xPercent = 75;
  } else { // bottom
    state.sponsor.yPercent = 88;
    state.sponsor.xPercent = 50;
  }

  if (ySlider) ySlider.value = state.sponsor.yPercent;
  if (yVal) yVal.innerText = state.sponsor.yPercent + '%';
  if (xSlider) xSlider.value = state.sponsor.xPercent;
  if (xVal) xVal.innerText = state.sponsor.xPercent + '%';

  updateSponsorContent();
}

// ── LOGO POSITION SLIDERS ──────────────────────────────────
function updateLogoPosition() {
  const x = parseInt(document.getElementById('logo-x-slider')?.value || 15);
  const y = parseInt(document.getElementById('logo-y-slider')?.value || 15);

  state.logoOverlay.x = x;
  state.logoOverlay.y = y;

  logoElement.style.left = `${x}px`;
  logoElement.style.top = `${y}px`;
}

// ── MARQUEE ────────────────────────────────────────────────
function toggleMarqueeOverlay(enabled) {
  state.marquee.enabled = enabled;
  if (marqueeElement) {
    marqueeElement.classList.toggle('active-visible', enabled);
    marqueeElement.style.display = enabled ? 'block' : 'none';
  }
  updateMarqueeAnimation();
  showToast(enabled ? '✓ បានបើកអក្សររត់ (Marquee)' : 'បានបិទអក្សររត់');
}

function updateMarqueeText(val) {
  state.marquee.text = val;
  if (marqueeTrack) marqueeTrack.innerText = val;
}

function setMarqueeDirection(dir) {
  state.marquee.direction = dir;
  // Update active button states
  ['up', 'down', 'left', 'right'].forEach(d => {
    const btn = document.getElementById(`marquee-dir-${d}`);
    if (btn) btn.classList.toggle('active', d === dir);
  });
  updateMarqueeAnimation();
}



function setMarqueeEffect(effect) {
  state.marquee.effect = effect;
  ['none', 'shadow', 'glow', 'outline'].forEach(e => {
    const btn = document.getElementById(`effect-btn-${e}`);
    if (btn) btn.classList.toggle('active', e === effect);
  });

  // Show glow color picker only for glow
  const glowRow = document.getElementById('glow-color-row');
  if (glowRow) glowRow.style.display = effect === 'glow' ? 'flex' : 'none';

  applyMarqueeStyles();
}

function applyMarqueeStyles() {
  if (!marqueeTrack) return;
  const font = document.getElementById('marquee-font-select')?.value || "'Kantumruy Pro', sans-serif";
  const color = document.getElementById('marquee-color-picker')?.value || '#f59e0b';
  const glowColor = document.getElementById('marquee-glow-color')?.value || '#c084fc';
  const fontSize = parseInt(document.getElementById('marquee-size-slider')?.value || 22);

  state.marquee.font = font;
  state.marquee.color = color;
  state.marquee.glowColor = glowColor;
  state.marquee.fontSize = fontSize;

  // Apply CSS to preview marquee
  marqueeTrack.style.fontFamily = font;
  marqueeTrack.style.color = color;
  marqueeTrack.style.fontSize = fontSize + 'px';
  marqueeTrack.style.textShadow = '';
  marqueeTrack.style.webkitTextStroke = '';

  switch (state.marquee.effect) {
    case 'shadow':
      marqueeTrack.style.textShadow = '2px 2px 6px rgba(0,0,0,0.9)';
      break;
    case 'glow':
      marqueeTrack.style.textShadow = `0 0 10px ${glowColor}, 0 0 25px ${glowColor}88`;
      break;
    case 'outline':
      marqueeTrack.style.webkitTextStroke = `2px rgba(0,0,0,0.9)`;
      break;
  }
}

function updateMarqueeAnimation() {
  if (!marqueeElement || !marqueeTrack) return;

  const dir = state.marquee.direction || 'up';
  const speedSec = parseFloat(state.marquee.speedSec) || 8.0;

  if (!state.marquee.enabled) {
    marqueeElement.classList.remove('active-visible');
    marqueeElement.style.display = 'none';
    marqueeTrack.style.animation = 'none';
    return;
  }

  marqueeElement.classList.add('active-visible');
  marqueeElement.style.display = 'block';

  // Toggle directional classes
  if (dir === 'left' || dir === 'right') {
    marqueeTrack.classList.add('dir-horizontal');
    marqueeTrack.classList.remove('dir-vertical');
  } else {
    marqueeTrack.classList.add('dir-vertical');
    marqueeTrack.classList.remove('dir-horizontal');
  }

  let animName = 'scrollUp';
  switch (dir) {
    case 'down':   animName = 'scrollDown';  break;
    case 'left':   animName = 'scrollLeft';  break;
    case 'right':  animName = 'scrollRight'; break;
    default:       animName = 'scrollUp';    break;
  }

  // Force reflow to immediately restart animation seamlessly
  marqueeTrack.style.animation = 'none';
  void marqueeTrack.offsetHeight;
  marqueeTrack.style.animation = `${animName} ${speedSec}s linear infinite`;

  applyMarqueeStyles();
}

// ══════════════════════════════════════════════════════════
// ⚡ 6. ANTI-COPYRIGHT & VIDEO CONTROLS
// ══════════════════════════════════════════════════════════
function toggleFlipHorizontal(flipped) {
  state.flipHorizontal = flipped;
  updateVideoCssFilters();
  showToast(flipped ? '✓ ត្រឡប់ Flip 180° Mirror' : 'បានបិទ Flip');
}

function updateBrightness(val) {
  state.brightness = parseFloat(val);
  const valEl = document.getElementById('brightness-val');
  if (valEl) valEl.innerText = val;
  updateVideoCssFilters();
}

function updateContrast(val) {
  state.contrast = parseFloat(val);
  const valEl = document.getElementById('contrast-val');
  if (valEl) valEl.innerText = `${val}x`;
  updateVideoCssFilters();
}

function updateCrop(val) {
  state.cropPercent = parseInt(val);
  const valEl = document.getElementById('crop-val');
  if (valEl) valEl.innerText = `${val}%`;
  updateVideoCssFilters();
}

function updateVideoCssFilters() {
  const scaleX = state.flipHorizontal ? -1 : 1;
  const zoom = 1 + (state.cropPercent / 100);
  previewVideo.style.transform = `scaleX(${scaleX}) scale(${zoom})`;
  
  const b = 1 + state.brightness;
  const c = state.contrast;
  previewVideo.style.filter = `brightness(${b}) contrast(${c})`;
}

// ══════════════════════════════════════════════════════════
// ⚡ 7. TOUCH & DRAG SYSTEM (Optimized for Mobile Viewport)
// ══════════════════════════════════════════════════════════
function makeDraggable(element) {
  let isDragging = false;
  let startX = 0, startY = 0, initialLeft = 0, initialTop = 0;

  element.addEventListener('pointerdown', (e) => {
    if (e.target.classList.contains('resizer-handle')) return;
    isDragging = true;
    startX = e.clientX;
    startY = e.clientY;
    initialLeft = element.offsetLeft;
    initialTop = element.offsetTop;

    try {
      element.setPointerCapture(e.pointerId);
    } catch (err) {}
    e.preventDefault();
  });

  element.addEventListener('pointermove', (e) => {
    if (!isDragging) return;
    const dx = e.clientX - startX;
    const dy = e.clientY - startY;

    const vp = document.getElementById('video-viewport');
    const video = document.getElementById('previewVideo');
    const parent = element.parentElement;
    const boundsW = (video && video.clientWidth > 0) ? video.clientWidth : (vp && vp.clientWidth > 0 ? vp.clientWidth : (parent ? parent.clientWidth : 240));
    const boundsH = (video && video.clientHeight > 0) ? video.clientHeight : (vp && vp.clientHeight > 0 ? vp.clientHeight : (parent ? parent.clientHeight : 400));
    const maxLeft = Math.max(0, boundsW - element.offsetWidth);
    const maxTop = Math.max(0, boundsH - element.offsetHeight);

    const newLeft = Math.max(0, Math.min(maxLeft, initialLeft + dx));
    const newTop = Math.max(0, Math.min(maxTop, initialTop + dy));

    element.style.left = `${newLeft}px`;
    element.style.top = `${newTop}px`;

    // Sync back to state & sliders
    if (element === blurBox || element.id === 'blur-overlay-box') {
      state.blurMask.x = newLeft;
      state.blurMask.y = newTop;
      _syncSlider('blurXSlider', newLeft);
      _syncSlider('blur-x-slider', newLeft);
      _syncSlider('blurYSlider', newTop);
      _syncSlider('blur-y-slider', newTop);
      const xVal = document.getElementById('blur-x-val') || document.getElementById('blurXVal');
      const yVal = document.getElementById('blur-y-val') || document.getElementById('blurYVal');
      if (xVal) xVal.innerText = Math.round(newLeft) + 'px';
      if (yVal) yVal.innerText = Math.round(newTop) + 'px';
    } else if (element === logoElement) {
      state.logoOverlay.x = newLeft;
      state.logoOverlay.y = newTop;
      _syncSlider('logo-x-slider', newLeft);
      _syncSlider('logo-y-slider', newTop);
      document.getElementById('logo-x-val').innerText = Math.round(newLeft) + 'px';
      document.getElementById('logo-y-val').innerText = Math.round(newTop) + 'px';
    }
  });

  const onPointerEnd = (e) => {
    if (!isDragging) return;
    isDragging = false;
    try {
      if (element.hasPointerCapture(e.pointerId)) {
        element.releasePointerCapture(e.pointerId);
      }
    } catch (err) {}
  };

  element.addEventListener('pointerup', onPointerEnd);
  element.addEventListener('pointercancel', onPointerEnd);
}

function _syncSlider(sliderId, value) {
  const slider = document.getElementById(sliderId);
  if (slider) slider.value = Math.round(value);
}

function makeResizable(element) {
  const handle = element.querySelector('.resizer-handle.se');
  if (!handle) return;

  let isResizing = false;
  let startX = 0, startY = 0, startW = 0, startH = 0;

  handle.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    e.preventDefault();
    isResizing = true;
    startX = e.clientX;
    startY = e.clientY;
    startW = element.offsetWidth;
    startH = element.offsetHeight;

    try {
      handle.setPointerCapture(e.pointerId);
    } catch (err) {}
  });

  handle.addEventListener('pointermove', (e) => {
    if (!isResizing) return;
    const dw = e.clientX - startX;
    const dh = e.clientY - startY;

    const vp = document.getElementById('video-viewport');
    const video = document.getElementById('previewVideo');
    const parent = element.parentElement;
    const maxW = (video && video.clientWidth > 0) ? video.clientWidth : (vp && vp.clientWidth > 0 ? vp.clientWidth : (parent ? parent.clientWidth : 240));
    const maxH = (video && video.clientHeight > 0) ? video.clientHeight : (vp && vp.clientHeight > 0 ? vp.clientHeight : (parent ? parent.clientHeight : 400));

    const maxAvailW = Math.max(30, maxW - element.offsetLeft);
    const maxAvailH = Math.max(15, maxH - element.offsetTop);
    const newW = Math.max(30, Math.min(maxAvailW, startW + dw));
    const newH = Math.max(15, Math.min(maxAvailH, startH + dh));
    element.style.width = `${newW}px`;
    element.style.height = `${newH}px`;

    // Sync back to blur sliders
    if (element === blurBox || element.id === 'blur-overlay-box') {
      state.blurMask.w = newW;
      state.blurMask.h = newH;
      _syncSlider('blurWidthSlider', newW);
      _syncSlider('blur-w-slider', newW);
      _syncSlider('blurHeightSlider', newH);
      _syncSlider('blur-h-slider', newH);
      const wVal = document.getElementById('blur-w-val') || document.getElementById('blurWidthVal');
      const hVal = document.getElementById('blur-h-val') || document.getElementById('blurHeightVal');
      if (wVal) wVal.innerText = Math.round(newW) + 'px';
      if (hVal) hVal.innerText = Math.round(newH) + 'px';
    }
  });

  const onResizeEnd = (e) => {
    if (!isResizing) return;
    isResizing = false;
    try {
      if (handle.hasPointerCapture(e.pointerId)) {
        handle.releasePointerCapture(e.pointerId);
      }
    } catch (err) {}
  };

  handle.addEventListener('pointerup', onResizeEnd);
  handle.addEventListener('pointercancel', onResizeEnd);
}

// ══════════════════════════════════════════════════════════
// ⚡ 8. BUILD OPTIONS PAYLOAD (shared by auto-process & render)
// ══════════════════════════════════════════════════════════
function _buildRenderOptions() {
  return {
    monologue_echo: state.monologueEchoEnabled !== false,
    flip_horizontal: state.flipHorizontal,
    crop_percent: state.cropPercent,
    brightness: state.brightness,
    contrast: state.contrast,
    blur_mask: {
      enabled: state.blurMask.enabled,
      x: blurBox.offsetLeft,
      y: blurBox.offsetTop,
      w: blurBox.offsetWidth,
      h: blurBox.offsetHeight,
      intensity: state.blurMask.intensity || 25,
      tint_opacity: state.blurMask.tintOpacity !== undefined ? state.blurMask.tintOpacity : 0.40
    },
    marquee: {
      enabled: state.marquee.enabled,
      text: state.marquee.text,
      direction: state.marquee.direction || 'up',
      speed_sec: state.marquee.speedSec || 8,
      speed: Math.round(300 / (state.marquee.speedSec || 8)),
      color: _hexToFFmpegColor(state.marquee.color),
      font_size: state.marquee.fontSize || 24,
      font: 'kantumruy'
    },
    // Dual-tone text
    text_overlay: {
      enabled: state.textOverlay.enabled,
      text: state.textPart1.text + ' ' + state.textPart2.text,
      x: textElement.offsetLeft,
      y: textElement.offsetTop,
      size: state.textOverlay.size,
      transparent_mode: state.textOverlay.transparentMode || false,
      motion: state.textOverlay.motion || 'none',
      speed_sec: state.textOverlay.speedSec || 8.0
    },
    text_part1: {
      enabled: state.textOverlay.enabled && state.textPart1.text.length > 0,
      text: state.textPart1.text,
      color: _hexToFFmpegColor(state.textPart1.color),
      effect: state.textOverlay.transparentMode ? 'none' : state.textPart1.effect,
      outline_color: _hexToFFmpegColor(state.textPart1.outlineColor),
      outline_w: state.textPart1.outlineW,
      x: textElement.offsetLeft,
      y: textElement.offsetTop,
      size: state.textOverlay.size,
      motion: state.textOverlay.motion || 'none',
      speed_sec: state.textOverlay.speedSec || 8.0
    },
    text_part2: {
      enabled: state.textOverlay.enabled && state.textPart2.text.length > 0,
      text: state.textPart2.text,
      color: _hexToFFmpegColor(state.textPart2.color),
      effect: state.textOverlay.transparentMode ? 'none' : state.textPart2.effect,
      outline_color: _hexToFFmpegColor(state.textPart2.outlineColor),
      outline_w: state.textPart2.outlineW,
      x: textElement.offsetLeft,
      y: textElement.offsetTop,
      size: state.textOverlay.size,
      motion: state.textOverlay.motion || 'none',
      speed_sec: state.textOverlay.speedSec || 8.0
    },
    // Custom sponsor branding (2 concise lines + position + duration)
    sponsor: {
      enabled: state.sponsor.enabled,
      top_line: state.sponsor.topLine,
      bottom_line: state.sponsor.bottomLine,
      position: state.sponsor.position,
      y_percent: state.sponsor.yPercent,
      color: _hexToFFmpegColor(state.sponsor.color),
      font_size: state.sponsor.fontSize,
      bg_color: state.sponsor.bgColor,
      duration: state.sponsor.duration || 15,
      font: 'kantumruy'
    }
  };
}

function _hexToFFmpegColor(hex) {
  // Converts #rrggbb to 0xRRGGBB for FFmpeg drawtext color
  if (!hex || !hex.startsWith('#')) return hex || 'white';
  return '0x' + hex.slice(1).toUpperCase();
}

// ══════════════════════════════════════════════════════════
// ⚡ 9. 1-CLICK AUTO PIPELINE & ULTRA-FAST RESILIENT CHUNKED UPLOAD
// ══════════════════════════════════════════════════════════
async function uploadVideoWithResilience(file, onProgress) {
  if (!file) throw new Error("No file selected");
  // ⚡ Optimized 4.5MB chunk size: 1-min video uploads in only 2-4 chunks instead of 15!
  const CHUNK_SIZE = 4.5 * 1024 * 1024;
  const totalChunks = Math.ceil(file.size / CHUNK_SIZE);
  // Pure alphanumeric ID (letters & digits ONLY) to prevent backend regex or isalnum rejection
  const uploadId = 'up' + Date.now().toString(36) + Math.random().toString(36).replace(/[^a-z0-9]/g, '').slice(0, 8);

  if (totalChunks <= 1) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', API_BASE + '/api/upload');
      xhr.timeout = 180000;
      xhr.upload.onprogress = (evt) => {
        if (evt.lengthComputable && onProgress) {
          onProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            const data = JSON.parse(xhr.responseText);
            if (data.status === 'ok') resolve(data);
            else reject(new Error(data.error || 'Upload error'));
          } catch(e) { reject(new Error('Invalid response')); }
        } else {
          reject(new Error(`Server HTTP ${xhr.status}`));
        }
      };
      xhr.onerror = () => reject(new Error('Network error during upload'));
      xhr.ontimeout = () => reject(new Error('Upload timed out'));
      const fd = new FormData();
      fd.append('file', file);
      xhr.send(fd);
    });
  }

  // Multi-chunk sequential upload with automatic retry
  for (let idx = 0; idx < totalChunks; idx++) {
    const start = idx * CHUNK_SIZE;
    const end = Math.min(file.size, start + CHUNK_SIZE);
    const chunkBlob = file.slice(start, end);

    let success = false;
    let lastErr = null;
    for (let attempt = 0; attempt < 4; attempt++) {
      try {
        const chunkRes = await new Promise((resolve, reject) => {
          const xhr = new XMLHttpRequest();
          xhr.open('POST', API_BASE + '/api/upload-chunk');
          xhr.timeout = 90000; // 90s timeout per chunk
          xhr.onload = () => {
            if (xhr.status >= 200 && xhr.status < 300) {
              try {
                const res = JSON.parse(xhr.responseText);
                if (res.status === 'ok') resolve(res);
                else reject(new Error(res.error || 'Chunk error'));
              } catch(e) { reject(new Error('Invalid JSON')); }
            } else {
              reject(new Error(`HTTP ${xhr.status}`));
            }
          };
          xhr.onerror = () => reject(new Error('Network connection dropped'));
          xhr.ontimeout = () => reject(new Error('Chunk timeout'));

          const fd = new FormData();
          fd.append('file', chunkBlob, file.name);
          fd.append('upload_id', uploadId);
          fd.append('chunk_index', idx.toString());
          fd.append('total_chunks', totalChunks.toString());
          fd.append('filename', file.name);
          xhr.send(fd);
        });

        success = true;
        const currentPct = Math.round(((idx + 1) / totalChunks) * 100);
        if (onProgress) onProgress(currentPct);

        if (idx === totalChunks - 1) {
          return chunkRes;
        }
        break;
      } catch (err) {
        lastErr = err;
        const delay = Math.min(3000, 1000 * Math.pow(1.5, attempt));
        await new Promise(r => setTimeout(r, delay));
      }
    }
    if (!success) {
      throw new Error(`Chunk ${idx + 1}/${totalChunks} failed: ${lastErr ? lastErr.message : 'Timeout'}`);
    }
  }
}

async function triggerAutoProcessPipeline() {
  if (!state.videoFile && !state.videoFilename) {
    showToast('⚠️ សូមរើសវីដេអូចិនជាមុនសិន (Pick Video)');
    const vInp = document.getElementById('videoInput') || document.getElementById('video-file-input');
    if (vInp) vInp.click();
    return;
  }

  const progressWrap = document.getElementById('render-progress-wrap');
  const progressBar = document.getElementById('render-progress-bar');
  const progressStatus = document.getElementById('render-progress-status');
  const progressPct = document.getElementById('render-progress-pct');
  const successRow = document.getElementById('success-action-row');
  const downloadBtn = document.getElementById('btn-download-result');
  const savePathInfo = document.getElementById('export-save-path-info');

  if (progressWrap) progressWrap.style.display = 'flex';
  if (successRow) successRow.style.display = 'none';
  if (savePathInfo) savePathInfo.style.display = 'none';
  if (progressBar) progressBar.style.width = '10%';
  if (progressPct) progressPct.innerText = '10%';
  if (progressStatus) progressStatus.innerText = '1. កំពុង Upload វីដេអូទៅ Server (0%)...';
  _updateStepperStage(10, 'upload');

  if ((!state.videoUploaded || !state.videoFilename) && state.videoFile) {
    try {
      const uploadResult = await uploadVideoWithResilience(state.videoFile, (pct) => {
        const displayPct = Math.min(19, Math.round(10 + (pct * 0.09)));
        if (progressBar) progressBar.style.width = `${displayPct}%`;
        if (progressPct) progressPct.innerText = `${displayPct}%`;
        if (progressStatus) progressStatus.innerText = `1. កំពុង Upload វីដេអូទៅ Server (${pct}%)...`;
      });
      if (uploadResult && uploadResult.status === 'ok') {
        state.videoFilename = uploadResult.filename;
        state.videoUploaded = true;
      } else {
        throw new Error(uploadResult?.error || 'Upload error');
      }
    } catch (e) {
      showToast('⚠️ បរាជ័យក្នុងការ Upload វីដេអូទៅ Server: ' + e.message);
      if (progressWrap) progressWrap.style.display = 'none';
      return;
    }
  }

  if (progressBar) progressBar.style.width = '20%';
  if (progressPct) progressPct.innerText = '20%';
  if (progressStatus) progressStatus.innerText = '2. AI Faster-Whisper កំពុងដំណើរការស្ដាប់សំឡេងដើម...';
  _updateStepperStage(20, 'transcript');

  try {
    const res = await fetch(API_BASE + '/api/auto-process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        video_name: state.videoFilename,
        srt_content: state.srtContent || '',
        voice: state.voice,
        speed: state.voiceSpeed,
        options: _buildRenderOptions()
      })
    });
    const data = await res.json();
    if (data.status === 'started') {
      pollJobStatus(data.job_id);
    } else {
      showToast(data.error ? ('⚠️ ' + data.error) : '⚠️ បរាជ័យក្នុងការចាប់ផ្ដើម Auto Pipeline');
      if (progressWrap) progressWrap.style.display = 'none';
    }
  } catch (err) {
    showToast('⚠️ មិនអាចភ្ជាប់ទៅកាន់ប្រព័ន្ធបានទេ');
    if (progressWrap) progressWrap.style.display = 'none';
  }
}

function playExportedVideo() {
  const video = document.getElementById('previewVideo');
  if (video) {
    const placeholder = document.getElementById('video-placeholder');
    if (placeholder) placeholder.style.display = 'none';

    video.style.display = 'block';
    video.style.zIndex = '15';
    video.style.position = 'relative';
    video.controls = true;
    video.playsInline = true;
    video.setAttribute('playsinline', '');
    video.setAttribute('webkit-playsinline', '');
    video.setAttribute('controls', '');
    video.removeAttribute('poster');
    // ⚡ CRITICAL FIX: NEVER set crossOrigin on mobile video tag to avoid Android WebView CORS decoding freezes
    video.removeAttribute('crossorigin');

    const basePrefix = (API_BASE ? API_BASE : window.location.origin);
    let playUrl = (state.lastExportUrl && state.lastExportUrl.startsWith('http'))
      ? state.lastExportUrl
      : (state.lastExportUrl ? (basePrefix + state.lastExportUrl) : `${basePrefix}/exports/NeakZong_Dubbed.mp4`);

    // Add cache buster to prevent cached black frames
    const cacheBuster = (playUrl.includes('?') ? '&' : '?') + 't=' + Date.now();
    playUrl = playUrl + cacheBuster;

    video.src = playUrl;
    video.muted = false;
    video.volume = 1.0;
    video.load();

    const playPromise = video.play();
    if (playPromise !== undefined) {
      playPromise.then(() => {
        showToast('✓ កំពុងចាក់វីដេអូដែលបកប្រែរួច (Dubbed Video Playing)!');
      }).catch(err => {
        console.warn('Autoplay with sound deferred:', err);
        // Try muted autoplay if browser autoplay policy blocks sound
        video.muted = true;
        video.play().then(() => {
          showToast('▶️ វីដេអូចាប់ផ្តើមចាក់ (សូមចុច Unmute ឬ Volume)');
        }).catch(e2 => {
          video.muted = false;
          showToast('▶️ សូមចុចប៊ូតុង Play លើកញ្ចក់វីដេអូ ដើម្បីទស្សនា');
        });
      });
    } else {
      showToast('✓ កំពុងចាក់វីដេអូដែលបកប្រែរួច (Dubbed Video Playing)!');
    }

    video.onerror = function(e) {
      console.warn("Video load error for:", playUrl, e);
      showToast('⚠️ កំពុងរៀបចំវីដេអូ... សូមរង់ចាំបន្តិច');
      setTimeout(() => {
        if (video) {
          video.removeAttribute('crossorigin');
          video.src = `${basePrefix}/exports/NeakZong_Dubbed.mp4?t=` + Date.now();
          video.load();
          video.play().catch(() => {});
        }
      }, 1500);
    };
  } else {
    showToast('⚠️ រកមិនឃើញកញ្ចក់វីដេអូ Preview ឡើយ');
  }
}

function handleSaveAllVideos() {
  if (state.lastExportUrl) {
    const a = document.createElement('a');
    a.href = state.lastExportUrl;
    a.download = state.lastExportFilename || 'NeakZong_Dubbed.mp4';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    showToast(`✓ រក្សាទុកវីដេអូទៅកាន់ Folder /exports (${state.lastExportFilename || 'NeakZong_Dubbed.mp4'})`);
  } else {
    showToast('💡 វីដេអូដែលបកប្រែរួចទាំងអស់ ត្រូវបានរក្សាទុកក្នុង Folder: /exports');
  }
}

function _updateStepperStage(pct, stage) {
  const stages = [
    { id: 'step-separate', threshold: 12 },
    { id: 'step-transcript', threshold: 25 },
    { id: 'step-gender', threshold: 40 },
    { id: 'step-translate', threshold: 55 },
    { id: 'step-speech', threshold: 70 },
    { id: 'step-export', threshold: 85 }
  ];

  stages.forEach(st => {
    const el = document.getElementById(st.id);
    if (!el) return;
    if (pct >= 100 || (stage && stage === 'completed')) {
      el.style.background = 'rgba(16, 185, 129, 0.35)';
      el.style.color = '#34d399';
      el.style.borderColor = '#10b981';
      el.style.fontWeight = 'bold';
    } else if (pct >= st.threshold) {
      el.style.background = 'rgba(0, 242, 254, 0.25)';
      el.style.color = '#38bdf8';
      el.style.borderColor = '#00f2fe';
      el.style.fontWeight = 'bold';
    } else {
      el.style.background = 'rgba(255, 255, 255, 0.06)';
      el.style.color = '#94a3b8';
      el.style.borderColor = 'transparent';
      el.style.fontWeight = 'normal';
    }
  });
}

function pollJobStatus(jobId) {
  const progressBar = document.getElementById('render-progress-bar');
  const progressStatus = document.getElementById('render-progress-status');
  const progressPct = document.getElementById('render-progress-pct');
  const successRow = document.getElementById('success-action-row');
  const downloadBtn = document.getElementById('btn-download-result');
  const savePathInfo = document.getElementById('export-save-path-info');

  const interval = setInterval(async () => {
    try {
      const res = await fetch(API_BASE + `/api/job/${jobId}`);
      const job = await res.json();

      const pct = job.progress || 30;
      if (progressBar) progressBar.style.width = `${pct}%`;
      if (progressPct) progressPct.innerText = `${pct}%`;
      if (job.step && progressStatus) progressStatus.innerText = job.step;

      _updateStepperStage(pct, job.stage);

      if (pct >= 98 && job.status !== 'completed') {
        if (progressStatus) progressStatus.innerText = '⚡ កំពុង Render & Mux សំឡេងខ្មែរ (Finalizing MP4)...';
      }

      if (job.status === 'completed' || (pct >= 100 && job.status !== 'processing')) {
        clearInterval(interval);
        if (progressBar) progressBar.style.width = '100%';
        if (progressPct) progressPct.innerText = '100%';
        if (progressStatus) {
          progressStatus.innerText = '✓ រួចរាល់ ១០០%!';
          progressStatus.style.color = '#34d399';
        }

        state.lastExportUrl = job.download_url || `/exports/${job.filename || 'NeakZong_Dubbed.mp4'}`;
        state.lastExportFilename = job.filename || 'NeakZong_Dubbed.mp4';

        const syncUrl = state.lastExportUrl.startsWith('http') ? state.lastExportUrl : (API_BASE + state.lastExportUrl);
        fetch('http://127.0.0.1:8080/sync_dubbed?url=' + encodeURIComponent(syncUrl)).catch(() => {});

        if (successRow) successRow.style.display = 'flex';
        if (downloadBtn) {
          downloadBtn.href = syncUrl;
          downloadBtn.setAttribute('download', state.lastExportFilename);
        }
        if (savePathInfo) {
          savePathInfo.style.display = 'block';
          savePathInfo.innerHTML = `📁 <b>ទីតាំងរក្សាទុក:</b> ${job.save_path || ('/exports/' + state.lastExportFilename)}`;
        }

        // ⚡ 100% Automatic Video Playback (Fix Item 4 Black Screen)
        playExportedVideo();

        showToast('🎉 បកប្រែ និង Dubbing សំឡេងខ្មែរចប់សព្វគ្រប់ ១០០%!');
      } else if (job.status === 'failed') {
        clearInterval(interval);
        if (progressStatus) {
          progressStatus.innerText = `⚠️ បរាជ័យ: ${job.error || 'Unknown'}`;
          progressStatus.style.color = '#f87171';
        }
      }
    } catch (e) {
      // Do not clear immediately on single network jitter
      console.warn("Poll status check:", e);
    }
  }, 1200);
}

// ══════════════════════════════════════════════════════════
// ⚡ 10. INITIALIZATION
// ══════════════════════════════════════════════════════════
// ── Touch-Friendly Sliders (Smooth Mobile Touch Gestures) ──
function initTouchFriendlySliders() {
  const sliders = document.querySelectorAll('input[type="range"].cyber-slider');
  sliders.forEach(slider => {
    if (slider._touchBound) return;
    slider._touchBound = true;

    function handleTouch(e) {
      if (!e.touches || e.touches.length === 0) return;
      const touch = e.touches[0];
      const rect = slider.getBoundingClientRect();
      if (rect.width <= 0) return;

      const min = parseFloat(slider.min) || 0;
      const max = parseFloat(slider.max) || 100;
      const step = parseFloat(slider.step) || 1;

      let ratio = (touch.clientX - rect.left) / rect.width;
      ratio = Math.max(0, Math.min(1, ratio));

      let val = min + ratio * (max - min);
      if (step > 0) {
        val = Math.round((val - min) / step) * step + min;
      }
      val = Math.max(min, Math.min(max, val));

      slider.value = val;
      slider.dispatchEvent(new Event('input', { bubbles: true }));
      slider.dispatchEvent(new Event('change', { bubbles: true }));
      e.preventDefault();
    }

    slider.addEventListener('touchstart', handleTouch, { passive: false });
    slider.addEventListener('touchmove', handleTouch, { passive: false });
  });
}

// ══════════════════════════════════════════════════════════
// ⚡ 10. INITIALIZATION
// ══════════════════════════════════════════════════════════
window.addEventListener('DOMContentLoaded', () => {
  // Check License on startup
  checkLicenseStatus();

  // Initialize draggable elements
  makeDraggable(blurBox);
  makeResizable(blurBox);
  makeDraggable(logoElement);
  makeDraggable(textElement);
  const sponsorElNode = document.getElementById('sponsor-overlay-element');
  if (sponsorElNode) makeDraggable(sponsorElNode);

  // Initialize tabs and listeners cleanly
  initStudioTabs();

  // Initialize dual-tone preview & sponsor
  updateDualTonePreview();
  updateSponsorContent();

  // Initialize smooth touch sliders
  initTouchFriendlySliders();

  // Initialize and clamp blur box limits
  centerBlurBox();
  updateBlurBoxLimits();
  window.addEventListener('resize', () => {
    updateBlurBoxLimits();
  });

  // Set default marquee animation
  try { updateMarqueeAnimation(); } catch(e) {}

  // Video Time Update listener
  const vEl = document.getElementById('previewVideo') || document.getElementById('preview-video') || window.previewVideo;
  if (vEl) {
    vEl.addEventListener('timeupdate', updateVideoTime);
    window.previewVideo = vEl;
  }

  // Effect button watcher
  document.getElementById('text-part1-effect')?.addEventListener('change', updateDualTonePreview);
  document.getElementById('text-part2-effect')?.addEventListener('change', updateDualTonePreview);

  // Video Input Listener
  const vInput = document.getElementById('videoInput');
  if (vInput) {
    vInput.addEventListener('change', function() {
      handleVideoUpload(this);
    });
  }
});

// ⚡ Export all functions to window for 100% reliable HTML onclick/onchange triggers
window.switchStudioTab = switchStudioTab;
window.switchTab = switchStudioTab;
window.playVideo = playVideo;
window.pauseVideo = pauseVideo;
window.stopVideo = stopVideo;
window.resetVideo = resetVideo;
window.onScrubVideo = onScrubVideo;
window.initTouchFriendlySliders = initTouchFriendlySliders;
window.handleVideoUpload = handleVideoUpload;
window.handleSrtUpload = handleSrtUpload;
window.setQuickTextColor = setQuickTextColor;
window.setTextPartColor = setTextPartColor;
window.updateDualTonePreview = updateDualTonePreview;
window.updateTextPosition = updateTextPosition;
window.setTextMotion = setTextMotion;
window.setTextSpeedSeconds = setTextSpeedSeconds;
window.applyTextMotionStyles = applyTextMotionStyles;
window.toggleTextOverlay = toggleTextOverlay;
window.toggleTextTransparentMode = toggleTextTransparentMode;
window.centerBlurBox = centerBlurBox;
window.toggleBlurOverlay = toggleBlurOverlay;
window.setBlurPreset = setBlurPreset;
window.updateBlurIntensity = updateBlurIntensity;
window.updateBlurTint = updateBlurTint;
window.setBlurCorner = setBlurCorner;
window.toggleLogoOverlay = toggleLogoOverlay;
window.toggleMarqueeOverlay = toggleMarqueeOverlay;
window.setMarqueeDirection = setMarqueeDirection;
window.setMarqueeSpeed = setMarqueeSpeed;
window.setMarqueeSpeedSeconds = setMarqueeSpeedSeconds;
window.setMarqueeEffect = setMarqueeEffect;
window.applyMarqueeStyles = applyMarqueeStyles;
window.toggleSponsorOverlay = toggleSponsorOverlay;
window.setSponsorDuration = setSponsorDuration;
window.setSponsorPosition = setSponsorPosition;
window.updateSponsorContent = updateSponsorContent;
window.triggerAutoProcessPipeline = triggerAutoProcessPipeline;
window.playExportedVideo = playExportedVideo;
window.openAdminModal = openAdminModal;
window.closeAdminModal = closeAdminModal;
window.verifyAdminPassword = verifyAdminPassword;
window.selectLicType = selectLicType;
window.submitAdminGenerateKey = submitAdminGenerateKey;
window.copyCreatedKey = copyCreatedKey;
window.loadAdminLicenseList = loadAdminLicenseList;
window.revokeAdminKey = revokeAdminKey;
window.loadVideoPreview = loadVideoPreview;
const SPEED_LEVEL_SECONDS = [22, 20, 18, 15, 12, 10, 8, 6, 4, 3]; // Lv 1 (22s slow) -> Lv 10 (3s fast)

function handleTextSpeedSlider(levelVal) {
  const level = Math.max(1, Math.min(10, parseInt(levelVal) || 7));
  const duration = SPEED_LEVEL_SECONDS[level - 1];
  setTextSpeedLevel(level, duration);
}

function setTextSpeedLevel(level, duration) {
  state.textOverlay.speedLevel = level;
  state.textOverlay.speedSec = duration;
  const valEl = document.getElementById('text-speed-val');
  if (valEl) valEl.innerText = `Lv ${level} (${duration}s)`;
  const slider = document.getElementById('text-speed-slider');
  if (slider && parseInt(slider.value) !== level) slider.value = level;
  applyTextMotionStyles();
}

function setTextSpeedSeconds(sec) {
  // Find closest level
  let closestLv = 7;
  let minDiff = 999;
  SPEED_LEVEL_SECONDS.forEach((s, idx) => {
    if (Math.abs(s - sec) < minDiff) {
      minDiff = Math.abs(s - sec);
      closestLv = idx + 1;
    }
  });
  setTextSpeedLevel(closestLv, sec);
}

function handleMarqueeSpeedSlider(levelVal) {
  const level = Math.max(1, Math.min(10, parseInt(levelVal) || 7));
  const duration = SPEED_LEVEL_SECONDS[level - 1];
  setMarqueeSpeedLevel(level, duration);
}

function setMarqueeSpeedLevel(level, duration) {
  state.marquee.speedLevel = level;
  state.marquee.speedSec = duration;
  const valEl = document.getElementById('marquee-speed-val');
  if (valEl) valEl.innerText = `Lv ${level} (${duration}s)`;
  const slider = document.getElementById('marquee-speed-slider');
  if (slider && parseInt(slider.value) !== level) slider.value = level;

  ['slow', 'normal', 'fast'].forEach(p => {
    const btn = document.getElementById(`btn-speed-${p}`);
    if (btn) btn.classList.remove('active');
  });
  if (level <= 3) document.getElementById('btn-speed-slow')?.classList.add('active');
  else if (level >= 8) document.getElementById('btn-speed-fast')?.classList.add('active');
  else document.getElementById('btn-speed-normal')?.classList.add('active');

  updateMarqueeAnimation();
}

function setMarqueeSpeedSeconds(sec) {
  let closestLv = 7;
  let minDiff = 999;
  SPEED_LEVEL_SECONDS.forEach((s, idx) => {
    if (Math.abs(s - sec) < minDiff) {
      minDiff = Math.abs(s - sec);
      closestLv = idx + 1;
    }
  });
  setMarqueeSpeedLevel(closestLv, sec);
}

function setMarqueeSpeed(preset) {
  if (preset === 'slow') handleMarqueeSpeedSlider(2);
  else if (preset === 'fast') handleMarqueeSpeedSlider(9);
  else handleMarqueeSpeedSlider(7);
}

window.handleTextSpeedSlider = handleTextSpeedSlider;
window.updateBlurBox = updateBlurBox;
window.setTextSpeedLevel = setTextSpeedLevel;
window.setMarqueeSpeedLevel = setMarqueeSpeedLevel;
window.handleMarqueeSpeedSlider = handleMarqueeSpeedSlider;

function promptServerUrl() {
  const current = (typeof localStorage !== 'undefined' ? localStorage.getItem('neak_zong_api_server') : null) || API_BASE;
  const newUrl = prompt('បញ្ចូល Server Cloud API URL (ឧទាហរណ៍: https://neak-zong-translate.onrender.com):', current);
  if (newUrl !== null && newUrl.trim() !== '') {
    window.setApiServer(newUrl.trim());
  }
}
window.promptServerUrl = promptServerUrl;
window.setApiServer = function(url) {
  if (!url) return;
  url = url.trim();
  if (url.endsWith('/')) url = url.slice(0, -1);
  if (typeof localStorage !== 'undefined') localStorage.setItem('neak_zong_api_server', url);
  API_BASE = url;
  showToast('✓ បានកំណត់ Server API: ' + url);
};
window.getApiServer = function() {
  return API_BASE;
};

// ── CUSTOM CLONED VOICES & MULTI-CHARACTER CASTING ──────────────
function onVoiceSelectChange(val) {
  state.voice = val;
  const customSection = document.getElementById('custom-voice-section');
  if (customSection) {
    customSection.style.display = (val === 'custom') ? 'block' : 'block';
  }
  const roleNames = {
    'auto': '🎭 ស្វ័យប្រវត្តិតាមតួអង្គ (ប្រុស/ស្រី/ក្មេង/ចាស់)',
    'female': '👩 កញ្ញា ស្រីមុំ (Female Lead)',
    'male': '👨 លោក ពិសិដ្ឋ (Male Lead)',
    'child': '👶 សំឡេងកុមារ (Child)',
    'elder': '👴 សំឡេងមនុស្សចាស់ (Elder)',
    'custom': '🎙️ សំឡេងក្លូន Custom Cloned Voice'
  };
  showToast(`✓ បានជ្រើសរើសសំឡេង: ${roleNames[val] || val}`);
}

async function loadCustomVoices() {
  try {
    const res = await fetch(API_BASE + '/api/custom-voices');
    const data = await res.json();
    if (data.status === 'ok') {
      const select = document.getElementById('custom-voice-file-select');
      if (select) {
        select.innerHTML = '';
        // 1. Permanent Character Profiles
        if (data.profiles && data.profiles.length > 0) {
          const groupProf = document.createElement('optgroup');
          groupProf.label = '🎭 សំឡេងតួអង្គអចិន្ត្រៃយ៍ (Permanent Profiles)';
          data.profiles.forEach(p => {
            const opt = document.createElement('option');
            opt.value = p.id;
            opt.innerText = `🎭 ${p.name}`;
            groupProf.appendChild(opt);
          });
          select.appendChild(groupProf);
        }
        // 2. Custom Uploaded Voices
        if (data.voices && data.voices.length > 0) {
          const groupFiles = document.createElement('optgroup');
          groupFiles.label = '🎙️ File សំឡេងក្លូន (Cloned Audio Files)';
          data.voices.forEach(v => {
            const opt = document.createElement('option');
            opt.value = v.id || v.name;
            opt.innerText = `🎙️ ${v.name} (${Math.round(v.size / 1024)} KB)`;
            groupFiles.appendChild(opt);
          });
          select.appendChild(groupFiles);
        }
        if (select.options.length > 0) {
          state.customVoiceId = select.value;
        }
      }
    }
  } catch (err) {
    console.warn('Could not load custom voices:', err);
  }
}

async function handleCustomVoiceUpload(input) {
  if (!input.files || input.files.length === 0) return;
  const file = input.files[0];
  showToast(`⏳ កំពុងបញ្ចូល File សំឡេងក្លូន: ${file.name}...`);
  const formData = new FormData();
  formData.append('file', file);
  try {
    const res = await fetch(API_BASE + '/api/custom-voices', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    if (data.status === 'ok') {
      showToast('✓ បានបញ្ចូល File សំឡេងក្លូនជោគជ័យ!');
      await loadCustomVoices();
      state.voice = 'custom';
      const voiceSelect = document.getElementById('voice-select');
      if (voiceSelect) voiceSelect.value = 'custom';
    } else {
      showToast('⚠️ បរាជ័យ: ' + (data.error || 'Upload failed'));
    }
  } catch (e) {
    showToast('⚠️ មិនអាច Upload សំឡេងក្លូនបានទេ: ' + e.message);
  }
}

async function downloadVoiceFromUrl() {
  const urlInput = document.getElementById('custom-voice-url-input');
  const url = (urlInput?.value || '').trim();
  if (!url) {
    showToast('⚠️ សូមបញ្ចូល Link Facebook, YouTube ឬ TikTok');
    return;
  }
  showToast('⏳ កំពុងទាញយកសំឡេងពី Link (Facebook/YouTube/TikTok)...');
  try {
    const res = await fetch(API_BASE + '/api/custom-voices', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: url, name: 'online_sample' })
    });
    const data = await res.json();
    if (data.status === 'ok') {
      showToast('✓ ' + (data.message || 'ទាញយកសំឡេងជោគជ័យ!'));
      if (urlInput) urlInput.value = '';
      await loadCustomVoices();
      state.voice = 'custom';
      const voiceSelect = document.getElementById('voice-select');
      if (voiceSelect) voiceSelect.value = 'custom';
    } else {
      showToast('⚠️ ' + (data.error || 'ទាញយកបរាជ័យ'));
    }
  } catch (e) {
    showToast('⚠️ បរាជ័យក្នុងការទាញយក: ' + (e.message || 'Failed to fetch'));
  }
}

window.onVoiceSelectChange = onVoiceSelectChange;
window.loadCustomVoices = loadCustomVoices;
window.handleCustomVoiceUpload = handleCustomVoiceUpload;
window.downloadVoiceFromUrl = downloadVoiceFromUrl;

// Ensure studio tabs and rotator respond instantly
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => {
    initStudioTabs();
    loadCustomVoices();
    initSponsorRotator();
  });
} else {
  initStudioTabs();
  loadCustomVoices();
  initSponsorRotator();
}
