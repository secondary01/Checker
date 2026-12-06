/**
 * NexChecker — Multi-Brand Adaptive Application Engine
 * Dark Mode · 8 Brand Themes · Full Micro-Interactions
 * 
 * CDN: Fluent Animated Emoji (bignutty/fluent-emoji)
 * URL: https://raw.githubusercontent.com/bignutty/fluent-emoji/main/animated/{unicode}.png
 */

(function () {
  'use strict';

  // ── Telegram WebApp Init ─────────────────────────────────────────────────────
  const tg = window.Telegram?.WebApp;
  if (tg) {
    try {
      tg.ready();
      tg.expand();
      if (tg.isVersionAtLeast && tg.isVersionAtLeast('6.2') && tg.enableClosingConfirmation) {
        tg.enableClosingConfirmation();
      }
    } catch (e) { /* non-blocking */ }
  }

  // ── Cryptographic Security & Auth Headers ────────────────────────────────────
  function getGuestId() {
    let gid = localStorage.getItem('nex_guest_id');
    if (!gid) {
      gid = 'g_' + Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
      localStorage.setItem('nex_guest_id', gid);
    }
    return gid;
  }

  function getAuthHeaders() {
    const headers = {
      'Content-Type': 'application/json',
      'X-Guest-ID': getGuestId(),
    };
    if (window.Telegram?.WebApp?.initData) {
      headers['X-Telegram-Init-Data'] = window.Telegram.WebApp.initData;
    }
    return headers;
  }

  async function apiFetch(url, options = {}) {
    const defaultHeaders = getAuthHeaders();
    const mergedHeaders = { ...defaultHeaders, ...(options.headers || {}) };
    const res = await fetch(url, { ...options, headers: mergedHeaders });
    if (res.status === 401) {
      if (window.Telegram?.WebApp?.initData) {
        enforceTelegramSecurity();
      } else {
        // Guest access is disabled server-side (ALLOW_GUEST_ACCESS=false)
        const gate = document.getElementById('securityGate');
        const app = document.getElementById('app');
        const gateDesc = document.getElementById('gateDesc');
        if (gate) gate.style.display = 'flex';
        if (app) app.style.display = 'none';
        if (gateDesc) {
          gateDesc.textContent = 'Session check failed. Tap Continue below to use the checker as a guest.';
        }
      }
    }
    return res;
  }

  // ── Access Gate: Telegram session OR standalone website mode ────────────────
  async function enforceTelegramSecurity() {
    const gate = document.getElementById('securityGate');
    const app = document.getElementById('app');
    const gateDesc = document.getElementById('gateDesc');

    function unlock(displayName) {
      if (gate) gate.style.display = 'none';
      if (app) app.style.display = 'block';
      const locSub = document.querySelector('.loc-subtitle');
      if (locSub) locSub.textContent = `0-OTP Verified • ${displayName}`;
    }

    function lock(message) {
      if (gate) gate.style.display = 'flex';
      if (app) app.style.display = 'none';
      if (message && gateDesc) gateDesc.textContent = message;
    }

    const initData = window.Telegram?.WebApp?.initData || '';

    // Standalone website use (no Telegram context): anonymous guest session.
    // The API accepts guests unless ALLOW_GUEST_ACCESS=false is configured.
    if (!initData) {
      unlock('Guest mode');
      return true;
    }

    // Launched inside Telegram: validate the signed WebApp payload.
    try {
      const resp = await fetch('/api/auth/verify', {
        headers: { 'X-Telegram-Init-Data': initData }
      });
      const data = await resp.json();

      if (data.authenticated && data.user) {
        const user = data.user;
        unlock(user.username ? `@${user.username}` : (user.first_name || 'Verified User'));
        return true;
      }

      // Signature expired or failed HMAC check — fall through to guest use.
      lock(data.status === 'EXPIRED'
        ? 'Telegram session expired. Tap Continue below to keep using the checker.'
        : (data.message || 'Tap Continue below to keep using the checker.'));
      return false;
    } catch (err) {
      lock('Could not verify your Telegram session. Tap Continue below to keep using the checker.');
      return false;
    }
  }

  // ── CDN & Fluent Emoji Utilities ─────────────────────────────────────────────
  const FLUENT_CDN = 'https://cdn.jsdelivr.net/gh/bignutty/fluent-emoji@main/animated-static';

  const EMOJI_MAP = {
    '✅': '2705.png',
    '✨': '2728.png',
    '🍽': '1f37d-fe0f.png',
    '🍽️': '1f37d-fe0f.png',
    '📦': '1f4e6.png',
    '🥬': '1f96c.png',
    '👗': '1f457.png',
    '🛵': '1f6f5.png',
    '🛍': '1f6cd-fe0f.png',
    '🛍️': '1f6cd-fe0f.png',
    '⚡': '26a1.png',
    '🌱': '1f331.png',
    '🔍': '1f50d.png',
    '🎉': '1f389.png',
    '🔥': '1f525.png',
    '🛒': '1f6d2.png',
    '👜': '1f45c.png',
    '🚀': '1f680.png',
  };

  function fluentUrl(emoji) {
    if (!emoji) return null;
    if (typeof emoji === 'string') {
      if (emoji.endsWith('.png')) return `${FLUENT_CDN}/${emoji}`;
      if (/^[0-9a-fA-F\-]+$/.test(emoji)) return `${FLUENT_CDN}/${emoji.toLowerCase()}.png`;
    }
    if (EMOJI_MAP[emoji]) {
      return `${FLUENT_CDN}/${EMOJI_MAP[emoji]}`;
    }
    try {
      const cp = emoji.codePointAt(0);
      return cp ? `${FLUENT_CDN}/${cp.toString(16).toLowerCase()}.png` : null;
    } catch {
      return null;
    }
  }

  // ── Brand Configuration ──────────────────────────────────────────────────────
  const BRANDS = {
    zomato: {
      name: 'Zomato',
      logo: '/static/src/logos/zomato.png',
      primary: '#E23744',
      emoji: '🍽',
      scanEmoji: '🍽',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Zomato Account Checker',
      bannerSubtitle: 'Food & dining platform lookup',
      demoRegistered: '7631328516',
      demoFresh: '7005999888',
      ctaLabel: 'Check on Zomato',
      scanSteps: [
        'Connecting to Zomato Sushi API...',
        'Authenticating OTP session...',
        'Probing account registry...',
        'Resolving registration status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Zomato',
        fresh: 'No account found — fresh number',
      }
    },
    flipkart: {
      name: 'Flipkart',
      logo: '/static/src/logos/flipkart.png',
      primary: '#2874F0',
      emoji: '🛍',
      scanEmoji: '🛍',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Flipkart Account Checker',
      bannerSubtitle: 'Direct platform registry lookup',
      demoRegistered: '9999999999',
      demoFresh: '8888888888',
      ctaLabel: 'Check on Flipkart',
      scanSteps: [
        'Connecting to Flipkart registry...',
        'Querying customer database...',
        'Checking account existence...',
        'Verifying user registration...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Flipkart',
        fresh: 'No account found — fresh number',
      }
    },
    meesho: {
      name: 'Meesho',
      logo: '/static/src/logos/meesho.png',
      primary: '#9b3af7',
      emoji: '🛒',
      scanEmoji: '🛒',
      registeredEmoji: '✅',
      freshEmoji: '🌱',
      bannerTitle: 'Meesho Account Checker',
      bannerSubtitle: 'Jamuni-powered silent verification',
      demoRegistered: '9876543210',
      demoFresh: '7005999888',
      ctaLabel: 'Check on Meesho',
      scanSteps: [
        'Connecting to Meesho API...',
        'Initializing Jamuni protocol...',
        'Probing reseller registry...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Meesho',
        fresh: 'No account — fresh for reseller signup',
      }
    },
    bigbasket: {
      name: 'BigBasket',
      logo: '/static/src/logos/bigbasket.png',
      primary: '#84c225',
      emoji: '🥬',
      scanEmoji: '🥬',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'BigBasket Account Checker',
      bannerSubtitle: 'Grocery platform account lookup',
      demoRegistered: '9999999996',
      demoFresh: '8888888886',
      ctaLabel: 'Check on BigBasket',
      scanSteps: [
        'Connecting to BigBasket...',
        'Reusing saved grocery session...',
        'Probing member registry...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on BigBasket',
        fresh: 'No account — fresh grocery number',
      }
    },
    myntra: {
      name: 'Myntra',
      logo: '/static/src/logos/myntra.png',
      primary: '#FF3F6C',
      emoji: '👜',
      scanEmoji: '👜',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Myntra Account Checker',
      bannerSubtitle: 'Fashion platform account lookup',
      demoRegistered: '9999999992',
      demoFresh: '8888888882',
      ctaLabel: 'Check on Myntra',
      scanSteps: [
        'Connecting to Myntra registry...',
        'Querying fashion account DB...',
        'Checking shopper profile...',
        'Verifying account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Myntra',
        fresh: 'No account — fresh fashion number',
      }
    },
    swiggy: {
      name: 'Swiggy',
      logo: '/static/src/logos/swiggy.png',
      primary: '#FC8019',
      emoji: '🛵',
      scanEmoji: '🛵',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Swiggy Account Checker',
      bannerSubtitle: 'Super-fast delivery account lookup',
      demoRegistered: '9999999993',
      demoFresh: '8888888883',
      ctaLabel: 'Check on Swiggy',
      scanSteps: [
        'Connecting to Swiggy platform...',
        'Initializing delivery API...',
        'Probing customer registry...',
        'Verifying account existence...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Swiggy',
        fresh: 'No account — fresh delivery number',
      }
    },
    zepto: {
      name: 'Zepto',
      logo: '/static/src/logos/zepto.png',
      primary: '#6B21A8',
      emoji: '⚡',
      scanEmoji: '⚡',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Zepto Account Checker',
      bannerSubtitle: '10-minute delivery account lookup',
      demoRegistered: '9999999997',
      demoFresh: '8888888887',
      ctaLabel: 'Check on Zepto',
      scanSteps: [
        'Connecting to Zepto...',
        'Clearing security challenge...',
        'Probing quick-commerce registry...',
        'Verifying account existence...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Zepto',
        fresh: 'No account — fresh Zepto number',
      }
    },
    amazon: {
      name: 'Amazon',
      logo: '/static/src/logos/amazon.png',
      primary: '#FF9900',
      emoji: '📦',
      scanEmoji: '📦',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Amazon Account Checker',
      bannerSubtitle: 'World\'s largest e-commerce lookup',
      demoRegistered: '9999999995',
      demoFresh: '8888888885',
      ctaLabel: 'Check on Amazon',
      scanSteps: [
        'Connecting to Amazon registry...',
        'Querying customer database...',
        'Checking Prime membership...',
        'Verifying account existence...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Amazon India',
        fresh: 'No account — fresh Amazon number',
      }
    },
    ajio: {
      name: 'AJIO',
      logo: '/static/src/logos/ajio.png',
      primary: '#1B1B1B',
      emoji: '👕',
      scanEmoji: '👕',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'AJIO Account Checker',
      bannerSubtitle: 'Reliance fashion platform lookup',
      demoRegistered: '9999999991',
      demoFresh: '8888888881',
      ctaLabel: 'Check on AJIO',
      scanSteps: [
        'Connecting to AJIO...',
        'Opening the AJIO sign-in page...',
        'Reading the customer response...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on AJIO',
        fresh: 'No account — fresh AJIO number',
      }
    },
    nykaa: {
      name: 'Nykaa',
      logo: '/static/src/logos/nykaa.png',
      primary: '#FC2779',
      emoji: '💄',
      scanEmoji: '💄',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Nykaa Account Checker',
      bannerSubtitle: 'Beauty platform account lookup',
      demoRegistered: '9999999994',
      demoFresh: '8888888884',
      ctaLabel: 'Check on Nykaa',
      scanSteps: [
        'Connecting to Nykaa...',
        'Opening the Nykaa sign-in page...',
        'Reading the shopper response...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Nykaa',
        fresh: 'No account — fresh beauty number',
      }
    },
    blinkit: {
      name: 'Blinkit',
      logo: '/static/src/logos/blinkit.png',
      primary: '#0C831F',
      emoji: '🟢',
      scanEmoji: '🟢',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Blinkit Account Checker',
      bannerSubtitle: '10-minute delivery account lookup',
      demoRegistered: '9999999990',
      demoFresh: '8888888880',
      ctaLabel: 'Check on Blinkit',
      scanSteps: [
        'Connecting to Blinkit...',
        'Opening the login sheet...',
        'Reading the customer response...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Blinkit',
        fresh: 'No account — fresh Blinkit number',
      }
    },
    jiomart: {
      name: 'JioMart',
      logo: '/static/src/logos/jiomart.png',
      primary: '#0A5EBB',
      emoji: '🧺',
      scanEmoji: '🧺',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'JioMart Account Checker',
      bannerSubtitle: 'Reliance grocery account lookup',
      demoRegistered: '9999999989',
      demoFresh: '8888888879',
      ctaLabel: 'Check on JioMart',
      scanSteps: [
        'Connecting to JioMart...',
        'Opening the JioMart sign-in page...',
        'Reading the customer response...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on JioMart',
        fresh: 'No account — fresh grocery number',
      }
    },
    dominos: {
      name: "Domino's",
      logo: '/static/src/logos/dominos.png',
      primary: '#006491',
      emoji: '🍕',
      scanEmoji: '🍕',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: "Domino's Account Checker",
      bannerSubtitle: 'Pizza delivery account lookup',
      demoRegistered: '9999999988',
      demoFresh: '8888888878',
      ctaLabel: "Check on Domino's",
      scanSteps: [
        "Connecting to Domino's...",
        'Opening the sign-in page...',
        'Reading the customer response...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: "Account exists on Domino's",
        fresh: "No account — fresh Domino's number",
      }
    },
    toing: {
      name: 'Toing',
      logo: '/static/src/logos/toing.png',
      primary: '#00C853',
      emoji: '🥡',
      scanEmoji: '🥡',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Toing Account Checker',
      bannerSubtitle: 'Swiggy Toing affordable food delivery',
      demoRegistered: '9999999987',
      demoFresh: '8888888877',
      ctaLabel: 'Check on Toing',
      scanSteps: [
        'Connecting to Toing...',
        'Opening the sign-in flow...',
        'Reading the account response...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Toing',
        fresh: 'No account — fresh Toing number',
      }
    },
    rapido: {
      name: 'Rapido',
      logo: '/static/src/logos/rapido.png',
      primary: '#FFC107',
      emoji: '🏍️',
      scanEmoji: '🏍️',
      registeredEmoji: '✅',
      freshEmoji: '✨',
      bannerTitle: 'Rapido Account Checker',
      bannerSubtitle: 'Bike taxi & auto account lookup',
      demoRegistered: '9999999986',
      demoFresh: '8888888876',
      ctaLabel: 'Check on Rapido',
      scanSteps: [
        'Connecting to Rapido...',
        'Opening the sign-in flow...',
        'Reading the customer response...',
        'Resolving account status...',
      ],
      resultDescriptions: {
        registered: 'Account exists on Rapido',
        fresh: 'No account — fresh Rapido number',
      }
    },
  };

  // ── App State ────────────────────────────────────────────────────────────────
  const state = {
    activeBrand: 'zomato',
    currentTab: 'single',
    history: JSON.parse(localStorage.getItem('nex_checker_history') || '[]'),
    batchResults: [],
    batchRunning: false,
    checkStartTime: 0,
    platforms: [],
    avgLatency: null,
    stats: {
      total_checks: 0,
      registered_checks: 0,
      fresh_checks: 0,
      platform_checks: {},
    },
  };

  // ── DOM Cache ────────────────────────────────────────────────────────────────
  const el = {
    app:               document.getElementById('app'),
    htmlRoot:          document.documentElement,
    brandFlash:        document.getElementById('brandFlash'),
    headerLogo:        document.getElementById('headerLogo'),
    heroBrandCard:     document.getElementById('heroBrandCard'),
    bannerEmoji:       document.getElementById('bannerEmoji'),
    bannerEmojiImg:    document.getElementById('bannerEmojiImg'),
    bannerEmojiFallback: document.getElementById('bannerEmojiFallback'),
    bannerTitle:       document.getElementById('bannerTitle'),
    bannerSubtitle:    document.getElementById('bannerSubtitle'),
    locAddressText:    document.getElementById('locAddressText'),

    modeTabs:          document.querySelectorAll('.mode-tab'),
    tabContents:       document.querySelectorAll('.tab-content'),
    bottomNavItems:    document.querySelectorAll('.b-nav-item'),

    mobileInput:       document.getElementById('mobileInput'),
    btnCheck:          document.getElementById('btnCheck'),
    ctaLabel:          document.getElementById('ctaLabel'),
    ctaSpinner:        document.getElementById('ctaSpinner'),
    btnPaste:          document.getElementById('btnPaste'),
    btnClear:          document.getElementById('btnClear'),
    btnDemoRegistered: document.getElementById('btnDemoRegistered'),
    btnDemoFresh:      document.getElementById('btnDemoFresh'),
    errorBanner:       document.getElementById('errorBanner'),
    scanningContainer: document.getElementById('scanningContainer'),
    scanStepText:      document.getElementById('scanStepText'),
    scanStepDetail:    document.getElementById('scanStepDetail'),
    scanEmojiImg:      document.getElementById('scanEmojiImg'),

    flipCardOuter:     document.getElementById('flipCardOuter'),
    flipCardInner:     document.getElementById('flipCardInner'),
    resultCard:        document.getElementById('resultCard'),
    resultHeader:      document.getElementById('resultHeader'),
    resultBrandLogo:   document.getElementById('resultBrandLogo'),
    resultBrandName:   document.getElementById('resultBrandName'),
    resultStatusBadge: document.getElementById('resultStatusBadge'),
    resultStatusIcon:  document.getElementById('resultStatusIcon'),
    resultStatusText:  document.getElementById('resultStatusText'),
    verdictTitle:      document.getElementById('verdictTitle'),
    verdictSubtitle:   document.getElementById('verdictSubtitle'),
    verdictEmojiImg:   document.getElementById('verdictEmojiImg'),
    verdictEmojiFallback: document.getElementById('verdictEmojiFallback'),
    resultPhoneNum:    document.getElementById('resultPhoneNum'),
    resultPhoneTap:    document.getElementById('resultPhoneTap'),
    resPlatformVal:    document.getElementById('resPlatformVal'),
    resStatusVal:      document.getElementById('resStatusVal'),
    resFreshVal:       document.getElementById('resFreshVal'),
    resTimeVal:        document.getElementById('resTimeVal'),
    btnRecheck:        document.getElementById('btnRecheck'),

    batchInput:        document.getElementById('batchInput'),
    btnBatchPaste:     document.getElementById('btnBatchPaste'),
    btnBatchClear:     document.getElementById('btnBatchClear'),
    btnBatchRun:       document.getElementById('btnBatchRun'),
    batchProgress:     document.getElementById('batchProgress'),
    batchProgressText: document.getElementById('batchProgressText'),
    batchProgressFill: document.getElementById('batchProgressFill'),
    batchResults:      document.getElementById('batchResults'),
    batchExportRow:    document.getElementById('batchExportRow'),
    btnBatchExport:    document.getElementById('btnBatchExport'),

    ptrIndicator:      document.getElementById('ptrIndicator'),
    historyList:       document.getElementById('historyList'),
    btnHistoryClear:   document.getElementById('btnHistoryClear'),

    copyToast:         document.getElementById('copyToast'),
    engineStatus:      document.getElementById('engineStatus'),
    bannerStatsPills:  document.getElementById('bannerStatsPills'),
    enginesGrid:       document.getElementById('enginesGrid'),
    engineSetupNote:   document.getElementById('engineSetupNote'),
    btnCheckAll:       document.getElementById('btnCheckAll'),
    allResults:        document.getElementById('allResults'),
    statTotalChecks:   document.getElementById('statTotalChecks'),
    statLiveEngines:   document.getElementById('statLiveEngines'),
    statAvgLatency:    document.getElementById('statAvgLatency'),
  };

  // ── Brand Switch ─────────────────────────────────────────────────────────────
  window.switchBrand = function (brandKey, chipEl, force) {
    if (state.activeBrand === brandKey && !force) return;
    state.activeBrand = brandKey;
    const brand = BRANDS[brandKey];
    clearError();

    // 1) Flash overlay
    el.brandFlash.classList.add('flash');
    setTimeout(() => el.brandFlash.classList.remove('flash'), 200);

    // 2) Set data-brand on <html>
    el.htmlRoot.setAttribute('data-brand', brandKey);

    // 2b) Update header brand logo & wordmark
    if (el.headerLogo) {
      el.headerLogo.innerHTML = `<img src="${brand.logo}" alt="${brand.name}" style="height:26px; width:26px; object-fit:contain; border-radius:6px; margin-right:8px; vertical-align:middle; display:inline-block;" /><span style="font-size:17px; font-weight:800; letter-spacing:0.5px; color:var(--brand-header-text); line-height:1;">${brand.name.toUpperCase()}</span>`;
    }

    // 3) Update chips active state
    document.querySelectorAll('.service-chip').forEach(c => c.classList.remove('active'));
    if (chipEl) chipEl.classList.add('active');

    // 4) Update banner
    el.bannerTitle.textContent = brand.bannerTitle;
    el.bannerSubtitle.textContent = brand.bannerSubtitle;

    // 5) Update banner emoji (Fluent animated)
    const emojiUrl = fluentUrl(brand.emoji);
    if (emojiUrl) {
      el.bannerEmojiImg.src = emojiUrl;
      el.bannerEmojiImg.style.display = 'block';
      el.bannerEmojiFallback.style.display = 'none';
    } else {
      el.bannerEmojiImg.style.display = 'none';
      el.bannerEmojiFallback.textContent = brand.emoji;
      el.bannerEmojiFallback.style.display = 'flex';
    }

    // 6) Update scan emoji
    const scanUrl = fluentUrl(brand.emoji);
    if (scanUrl) { el.scanEmojiImg.src = scanUrl; }

    // 7) Update CTA label
    el.ctaLabel.textContent = brand.ctaLabel;

    // 8) Update demo buttons
    el.btnDemoRegistered.textContent = `🎯 Registered (${brand.demoRegistered.slice(-4)})`;
    el.btnDemoFresh.textContent = `✨ Fresh (${brand.demoFresh.slice(-4)})`;

    // 9) Haptic feedback
    haptic('selection');

    // 10) Restore hero input card and reset scanning/result views
    if (el.heroBrandCard) el.heroBrandCard.style.display = 'block';
    if (el.allResults) el.allResults.style.display = 'none';
    el.flipCardOuter.style.display = 'none';
    el.flipCardInner.classList.remove('flipped');
    el.scanningContainer.style.display = 'none';

    // 11) Render banner stats for active brand
    renderBannerStats();
  };

  // ── Render Brand Stats Pill ──────────────────────────────────────────────────
  function renderBannerStats() {
    if (!el.bannerStatsPills) return;
    const stats = state.stats || {};
    const activeKey = state.activeBrand || 'zomato';
    const brand = BRANDS[activeKey] || { name: activeKey };
    const pchecks = Number((stats.platform_checks && stats.platform_checks[activeKey]) || 0);
    const brandLabel = pchecks >= 1000 ? Math.floor(pchecks / 1000) + 'K+' : String(pchecks);

    el.bannerStatsPills.innerHTML = `
      <div class="banner-pill brand-stat-pill" title="${brand.name} platform total checks">
        <span>✓</span><span id="bannerPlatformTotal">${brand.name}: ${brandLabel}</span>
      </div>
    `;
  }

  window.switchBrandFromEngine = function (brandKey) {
    const chipEl = document.querySelector(`.service-chip[data-platform="${brandKey}"]`);
    switchBrand(brandKey, chipEl);
    // Switch to single tab
    switchTab('single');
    // Scroll chip into view
    if (chipEl) chipEl.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
  };

  // ── Tab Navigation ───────────────────────────────────────────────────────────
  function switchTab(tabName) {
    state.currentTab = tabName;

    el.tabContents.forEach(tc => tc.classList.remove('active'));
    const target = document.getElementById('content' + tabName.charAt(0).toUpperCase() + tabName.slice(1));
    if (target) target.classList.add('active');

    el.modeTabs.forEach(t => {
      t.classList.toggle('active', t.dataset.tab === tabName);
    });

    el.bottomNavItems.forEach(b => {
      b.classList.toggle('active', b.dataset.tab === tabName);
    });

    if (tabName === 'history') renderHistory();
    haptic('selection');
  }

  // Tab click handlers
  el.modeTabs.forEach(t => t.addEventListener('click', () => switchTab(t.dataset.tab)));
  el.bottomNavItems.forEach(b => b.addEventListener('click', () => switchTab(b.dataset.tab)));

  // Direct URL hash navigation support (#history, #batch, #home)
  function handleUrlHash() {
    const rawHash = (window.location.hash || '').replace('#', '').toLowerCase();
    if (!rawHash) return;
    const tabMap = { history: 'history', batch: 'batch', home: 'single', single: 'single' };
    if (tabMap[rawHash]) {
      switchTab(tabMap[rawHash]);
    }
  }
  window.addEventListener('hashchange', handleUrlHash);
  setTimeout(handleUrlHash, 50);

  // ── Phone Input: Auto-format ─────────────────────────────────────────────────
  function cleanIndianPhone(val) {
    let raw = String(val || '').replace(/\D/g, '');
    if (raw.startsWith('91') && raw.length >= 11) {
      raw = raw.slice(2);
    }
    return raw.slice(0, 10);
  }

  el.mobileInput.addEventListener('input', (e) => {
    let raw = cleanIndianPhone(e.target.value);
    // Format: "98765 43210"
    if (raw.length > 5) {
      e.target.value = raw.slice(0, 5) + ' ' + raw.slice(5);
    } else {
      e.target.value = raw;
    }
    clearError();
  });

  el.mobileInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); doCheck(); }
  });

  // Paste & Clear
  el.btnPaste.addEventListener('click', async () => {
    try {
      const t = await navigator.clipboard.readText();
      const digits = cleanIndianPhone(t);
      el.mobileInput.value = digits.length > 5 ? digits.slice(0, 5) + ' ' + digits.slice(5) : digits;
      clearError();
      haptic('selection');
    } catch (e) { el.mobileInput.focus(); }
  });

  el.btnClear.addEventListener('click', () => {
    el.mobileInput.value = '';
    clearError();
    if (el.heroBrandCard) el.heroBrandCard.style.display = 'block';
    el.flipCardOuter.style.display = 'none';
    el.flipCardInner.classList.remove('flipped');
    haptic('selection');
  });

  // Demo buttons
  el.btnDemoRegistered.addEventListener('click', () => {
    const brand = BRANDS[state.activeBrand];
    const n = brand.demoRegistered;
    el.mobileInput.value = n.length > 5 ? n.slice(0,5) + ' ' + n.slice(5) : n;
    clearError();
    haptic('selection');
  });

  el.btnDemoFresh.addEventListener('click', () => {
    const brand = BRANDS[state.activeBrand];
    const n = brand.demoFresh;
    el.mobileInput.value = n.length > 5 ? n.slice(0,5) + ' ' + n.slice(5) : n;
    clearError();
    haptic('selection');
  });

  // ── CTA Button: Spring Bounce ────────────────────────────────────────────────
  el.btnCheck.addEventListener('click', () => {
    el.btnCheck.classList.add('spring-bounce');
    el.btnCheck.addEventListener('animationend', () => el.btnCheck.classList.remove('spring-bounce'), { once: true });
    doCheck();
  });

  // Re-check
  el.btnRecheck.addEventListener('click', () => {
    if (el.heroBrandCard) el.heroBrandCard.style.display = 'block';
    el.flipCardOuter.style.display = 'none';
    el.flipCardInner.classList.remove('flipped');
    el.mobileInput.value = '';
    el.mobileInput.focus();
    haptic('selection');
  });

  // ── Phone Validation ─────────────────────────────────────────────────────────
  function getCleanPhone() {
    return cleanIndianPhone(el.mobileInput.value);
  }

  function validatePhone(phone) {
    if (phone.length !== 10) return 'Enter a valid 10-digit mobile number';
    if (!/^[6-9]/.test(phone)) return 'Indian numbers must start with 6-9';
    return null;
  }

  function showError(msg) {
    el.errorBanner.textContent = msg;
    el.errorBanner.style.display = 'block';
  }

  function clearError() {
    el.errorBanner.style.display = 'none';
    el.errorBanner.textContent = '';
  }

  // ── Keyboard Dismiss (iOS) ───────────────────────────────────────────────────
  function dismissKeyboard() {
    el.mobileInput.blur();
    document.activeElement?.blur?.();
  }

  // ── Haptic Feedback ─────────────────────────────────────────────────────────
  function haptic(type) {
    try {
      if (tg && tg.isVersionAtLeast && tg.isVersionAtLeast('6.1') && tg.HapticFeedback) {
        if (type === 'success') tg.HapticFeedback.notificationOccurred('success');
        else if (type === 'error') tg.HapticFeedback.notificationOccurred('error');
        else if (type === 'selection') tg.HapticFeedback.selectionChanged();
        else if (type === 'impact') tg.HapticFeedback.impactOccurred('medium');
      } else if (navigator.vibrate) {
        if (type === 'success') navigator.vibrate([30, 30, 30]);
        else if (type === 'error') navigator.vibrate([80, 30, 80]);
        else if (type === 'impact') navigator.vibrate(40);
        else navigator.vibrate(20);
      }
    } catch { /* non-blocking */ }
  }

  // ── Sound Cue ─────────────────────────────────────────────────────────────────
  function playSound(type) {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      gain.gain.setValueAtTime(0.15, ctx.currentTime);

      if (type === 'success') {
        osc.frequency.setValueAtTime(880, ctx.currentTime);
        osc.frequency.setValueAtTime(1100, ctx.currentTime + 0.1);
      } else if (type === 'beep') {
        osc.type = 'sine';
        osc.frequency.setValueAtTime(660, ctx.currentTime);
      } else if (type === 'error') {
        osc.frequency.setValueAtTime(300, ctx.currentTime);
      }

      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.3);
      osc.start(ctx.currentTime);
      osc.stop(ctx.currentTime + 0.3);
    } catch { /* non-blocking */ }
  }

  // ── Copy to Clipboard Toast ───────────────────────────────────────────────────
  function copyToClipboard(text) {
    try {
      navigator.clipboard.writeText(text).then(() => showCopyToast('📋 Copied!'));
    } catch {
      // Fallback
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.cssText = 'position:fixed;opacity:0;';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      showCopyToast('📋 Copied!');
    }
    haptic('selection');
  }

  function showCopyToast(msg) {
    el.copyToast.textContent = msg;
    el.copyToast.classList.add('visible');
    setTimeout(() => el.copyToast.classList.remove('visible'), 2000);
  }

  el.resultPhoneTap.addEventListener('click', () => {
    copyToClipboard(getResultPhone());
  });

  let _resultPhoneRaw = '';
  function getResultPhone() { return _resultPhoneRaw; }

  // ── Scanning Steps Animation ──────────────────────────────────────────────────
  function animateScanSteps(steps, duration) {
    const stepDuration = Math.floor(duration / (steps.length + 1));
    steps.forEach((step, i) => {
      setTimeout(() => {
        el.scanStepText.textContent = step;
        el.scanStepDetail.textContent = `Step ${i + 1} of ${steps.length}`;
      }, stepDuration * i);
    });
  }

  // ── Main Check Function ───────────────────────────────────────────────────────
  function doCheck() {
    const phone = getCleanPhone();
    const err = validatePhone(phone);
    if (err) { showError(err); haptic('error'); return; }

    clearError();
    dismissKeyboard();

    const brand = BRANDS[state.activeBrand];
    state.checkStartTime = Date.now();

    // Show scanning
    el.heroBrandCard && (el.heroBrandCard = document.getElementById('heroBrandCard'));
    document.getElementById('heroBrandCard').style.display = 'none';
    if (el.allResults) el.allResults.style.display = 'none';
    el.flipCardOuter.style.display = 'none';
    el.flipCardInner.classList.remove('flipped');
    el.scanningContainer.style.display = 'flex';

    // Scan emoji
    const scanUrl = fluentUrl(brand.scanEmoji);
    if (scanUrl) el.scanEmojiImg.src = scanUrl;

    // Animate steps
    animateScanSteps(brand.scanSteps, 2400);

    // Disable btn
    el.btnCheck.disabled = true;
    el.ctaSpinner.style.display = 'block';
    el.ctaLabel.textContent = 'Checking...';

    haptic('impact');
    playSound('beep');

    // API call
    callCheckAPI(phone, state.activeBrand)
      .then(result => renderResult(phone, result, brand))
      .catch(err => {
        el.scanningContainer.style.display = 'none';
        document.getElementById('heroBrandCard').style.display = 'block';
        showError(err.message || 'Check failed. Try again.');
        haptic('error');
        playSound('error');
      })
      .finally(() => {
        el.btnCheck.disabled = false;
        el.ctaSpinner.style.display = 'none';
        el.ctaLabel.textContent = brand.ctaLabel;
      });
  }

  // ── API Call ──────────────────────────────────────────────────────────────────
  async function callCheckAPI(phone, platform, signal) {
    const resp = await apiFetch('/api/checker/phone', {
      method: 'POST',
      body: JSON.stringify({ phone, platform }),
      ...(signal ? { signal } : {}),
    });
    if (!resp.ok) {
      const data = await resp.json().catch(() => ({}));
      const detail = data.detail;
      const message = typeof detail === 'string'
        ? detail
        : (detail && (detail.message || detail.error)) || `HTTP ${resp.status}`;
      throw new Error(message);
    }
    return resp.json();
  }

  // ── Render Result ─────────────────────────────────────────────────────────────
  function renderResult(phone, result, brand) {
    const elapsed = Date.now() - state.checkStartTime;

    // ── ERROR / CHALLENGE state: checker engine offline / challenge / API error ──
    if (result.status === 'ERROR' || result.status === 'CHALLENGE' || (!result.success && result.status !== 'NOT_REGISTERED' && result.status !== 'REGISTERED')) {
      el.scanningContainer.style.display = 'none';
      el.flipCardOuter.style.display = 'none';
      document.getElementById('heroBrandCard').style.display = 'block';
      let errMsg = result.error || result.detail || result.message;
      if (result.setup_hint && errMsg && !String(errMsg).includes(result.setup_hint)) {
        errMsg = `${errMsg} — ${result.setup_hint}`;
      }
      if (result.status === 'CHALLENGE') {
        errMsg = `${brand.name} anti-bot challenge active. Server IP rate-limited or in maintenance mode.`;
      }
      showError('⚠ ' + (errMsg || 'Checker engine unavailable. Try again later.'));
      haptic('error');
      return;
    }

    // Update real-time stats immediately
    if (result.universal_total_checks != null) {
      state.stats.total_checks = result.universal_total_checks;
    } else {
      state.stats.total_checks = (state.stats.total_checks || 0) + 1;
    }
    state.stats.platform_checks = state.stats.platform_checks || {};
    if (result.platform_total_checks != null) {
      state.stats.platform_checks[state.activeBrand] = result.platform_total_checks;
    } else {
      state.stats.platform_checks[state.activeBrand] = (state.stats.platform_checks[state.activeBrand] || 0) + 1;
    }
    renderBannerStats();
    renderLiveStats();

    const isRegistered = result.registered === true || result.status === 'REGISTERED';
    const isFresh      = !isRegistered && (result.fresh === true || result.status === 'NOT_REGISTERED');

    _resultPhoneRaw = '+91 ' + phone.slice(0,5) + ' ' + phone.slice(5);

    // Result fields
    if (el.resultBrandLogo) {
      el.resultBrandLogo.src = brand.logo;
      el.resultBrandLogo.alt = brand.name;
    }
    el.resultBrandName.textContent = brand.name.toUpperCase();
    el.resPlatformVal.textContent  = brand.name;
    el.resStatusVal.textContent    = isFresh ? 'Fresh (Available)' : 'Already Registered';
    el.resStatusVal.className      = 'meta-value ' + (isFresh ? 'fresh' : 'taken');
    el.resFreshVal.textContent     = isFresh ? 'Fresh / Unused' : 'Existing Account';
    el.resFreshVal.className       = 'meta-value ' + (isFresh ? 'fresh' : 'taken');
    el.resTimeVal.textContent      = elapsed + 'ms';
    el.resultPhoneNum.textContent  = _resultPhoneRaw;

    // Reversed narrative: Fresh number is WIN (positive green), Registered is TAKEN (neutral/taken)
    if (isFresh) {
      el.verdictTitle.textContent    = 'Fresh Number ✓';
      el.verdictTitle.className      = 'verdict-title fresh';
      el.verdictSubtitle.textContent = brand.resultDescriptions?.fresh || 'Number is fresh and available for new account registration.';
      if (el.resultStatusBadge) {
        el.resultStatusBadge.className = 'result-status-badge fresh';
      }
      el.resultStatusIcon.textContent = '●';
      el.resultStatusText.textContent = 'FRESH / AVAILABLE';
    } else {
      el.verdictTitle.textContent    = 'Already Registered';
      el.verdictTitle.className      = 'verdict-title taken';
      el.verdictSubtitle.textContent = brand.resultDescriptions?.registered || ('Account already exists on ' + brand.name);
      if (el.resultStatusBadge) {
        el.resultStatusBadge.className = 'result-status-badge taken';
      }
      el.resultStatusIcon.textContent = '○';
      el.resultStatusText.textContent = 'ALREADY REGISTERED';
    }

    // Service brand logo inside verdict icon container instead of emoji
    if (el.verdictEmojiImg) {
      el.verdictEmojiImg.src = brand.logo;
      el.verdictEmojiImg.alt = brand.name;
      el.verdictEmojiImg.style.display = 'block';
    }
    if (el.verdictEmojiFallback) {
      el.verdictEmojiFallback.style.display = 'none';
    }

    // Hide scanning, show result card directly
    el.scanningContainer.style.display = 'none';
    el.flipCardOuter.style.display = 'block';

    // Trigger reveal effects: celebration for FRESH (available), subtle for registered
    if (isFresh) {
      haptic('success');
      playSound('success');
    } else {
      haptic('impact');
    }

    // Save to history
    saveHistory({ phone, platform: state.activeBrand, brandName: brand.name, registered: isRegistered, fresh: isFresh, time: Date.now() });
  }

  // ── High-Class Server-Side History ──────────────────────────────────────────
  let historyFetching = false;

  async function fetchServerHistory() {
    if (historyFetching) return;
    historyFetching = true;
    try {
      const resp = await apiFetch('/api/history?limit=50');
      if (resp.ok) {
        const data = await resp.json();
        if (data && Array.isArray(data.history)) {
          state.history = data.history;
          localStorage.setItem('nex_checker_history', JSON.stringify(data.history.slice(0, 25)));
        }
      }
    } catch (err) {
      console.warn('Could not load server history:', err);
    } finally {
      historyFetching = false;
      renderHistoryUI();
    }
  }

  function saveHistory(entry) {
    state.history.unshift(entry);
    if (state.history.length > 50) state.history = state.history.slice(0, 50);
    localStorage.setItem('nex_checker_history', JSON.stringify(state.history));
    renderHistoryUI();
    // Synchronize authoritative server history shortly after API completes
    setTimeout(fetchServerHistory, 400);
  }

  function renderHistory() {
    renderHistoryUI();
    fetchServerHistory();
  }

  function renderHistoryUI() {
    const list = el.historyList;
    if (!list) return;
    list.innerHTML = '';

    if (!state.history || !state.history.length) {
      list.innerHTML = `
        <div class="history-empty">
          <div class="empty-emoji">📭</div>
          <div class="empty-title">No checks yet</div>
          <div class="empty-sub">Run a check on the Home tab to log history</div>
        </div>`;
      return;
    }

    state.history.forEach((entry, idx) => {
      const item = document.createElement('div');
      item.className = 'history-item';
      item.dataset.idx = idx;
      if (entry.id) item.dataset.id = entry.id;

      const pKey = (entry.platform || 'zomato').toLowerCase();
      const brandCfg = BRANDS[pKey] || {};
      const dotColor = brandCfg.primary || '#E23744';

      const entryTime = entry.timestamp ? (entry.timestamp * 1000) : (entry.time || Date.now());
      const timeStr  = new Date(entryTime).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
      const dateStr  = new Date(entryTime).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });

      const rawPhone = String(entry.phone || '');
      const formatted = rawPhone.length === 10 ? rawPhone.replace(/(\d{5})(\d{5})/, '$1 $2') : rawPhone;

      const rawStatus = String(entry.status || '').toUpperCase();
      const isError = ['ERROR', 'UNKNOWN', 'CHALLENGE', 'DISABLED', 'RATE_LIMIT', 'AUTH_ERROR']
        .includes(rawStatus);
      const isFresh = !isError && (entry.fresh === true || entry.registered === false);
      const statusLabel = isError ? '⚠ Error' : (isFresh ? '✓ Fresh' : '● Registered');
      const statusClass = isError ? 'registered' : (isFresh ? 'fresh' : 'registered');

      item.innerHTML = `
        <div class="hist-brand-dot" style="background:${dotColor};"></div>
        <div class="hist-phone">+91 ${formatted}</div>
        <div class="hist-meta">
          <span class="hist-status ${statusClass}">${statusLabel}</span>
          <span class="hist-platform">${entry.brand_name || entry.brandName || brandCfg.name || pKey}</span>
          <span class="hist-time">${dateStr}, ${timeStr}</span>
        </div>`;

      // Long press to delete
      let pressTimer;
      item.addEventListener('pointerdown', () => {
        pressTimer = setTimeout(() => {
          item.classList.add('shaking');
          haptic('impact');
          setTimeout(() => {
            item.classList.remove('shaking');
            if (confirm(`Delete check history for +91 ${formatted}?`)) {
              item.classList.add('deleting');
              setTimeout(async () => {
                if (entry.id) {
                  try {
                    await apiFetch(`/api/history/${entry.id}`, { method: 'DELETE' });
                  } catch (e) {}
                }
                state.history = state.history.filter((_, i) => i !== idx);
                localStorage.setItem('nex_checker_history', JSON.stringify(state.history));
                renderHistoryUI();
              }, 300);
            }
          }, 400);
        }, 600);
      });
      item.addEventListener('pointerup', () => clearTimeout(pressTimer));
      item.addEventListener('pointercancel', () => clearTimeout(pressTimer));

      list.appendChild(item);
    });
  }

  el.btnHistoryClear.addEventListener('click', async () => {
    if (!state.history.length) return;
    if (confirm('Clear all check history from server?')) {
      haptic('selection');
      try {
        await apiFetch('/api/history/clear', { method: 'POST' });
      } catch (err) {
        console.warn('Server history clear failed:', err);
      }
      state.history = [];
      localStorage.removeItem('nex_checker_history');
      renderHistoryUI();
    }
  });

  // Pull-to-refresh on history
  (function setupPTR() {
    const histSection = document.getElementById('contentHistory');
    let startY = 0;
    let pulling = false;

    histSection.addEventListener('touchstart', e => {
      if (histSection.scrollTop === 0) { startY = e.touches[0].clientY; pulling = true; }
    }, { passive: true });

    histSection.addEventListener('touchmove', e => {
      if (!pulling) return;
      const dy = e.touches[0].clientY - startY;
      if (dy > 50) el.ptrIndicator.classList.add('visible');
    }, { passive: true });

    histSection.addEventListener('touchend', () => {
      if (el.ptrIndicator.classList.contains('visible')) {
        setTimeout(() => {
          el.ptrIndicator.classList.remove('visible');
          renderHistory();
          haptic('selection');
        }, 800);
      }
      pulling = false;
    });
  })();

  // ── Batch Check ───────────────────────────────────────────────────────────────
  el.btnBatchPaste.addEventListener('click', async () => {
    try {
      const t = await navigator.clipboard.readText();
      el.batchInput.value = t;
    } catch { el.batchInput.focus(); }
  });

  el.btnBatchClear.addEventListener('click', () => {
    el.batchInput.value = '';
    el.batchResults.innerHTML = '';
    el.batchExportRow.style.display = 'none';
    el.batchProgress.style.display = 'none';
  });

  el.btnBatchRun.addEventListener('click', runBatch);

  async function runBatch() {
    if (state.batchRunning) return;
    const brand = BRANDS[state.activeBrand];

    const raw = el.batchInput.value;
    const phones = raw.split(/[\n,;\s]+/)
      .map(p => p.replace(/\D/g, ''))
      .filter(p => p.length === 10 && /^[6-9]/.test(p))
      .slice(0, 50);

    if (!phones.length) { showCopyToast('⚠ No valid numbers found'); return; }

    state.batchRunning = true;
    state.batchResults = [];
    el.batchResults.innerHTML = '';
    el.batchExportRow.style.display = 'none';
    el.batchProgress.style.display = 'block';

    haptic('impact');

    for (let i = 0; i < phones.length; i++) {
      const phone = phones[i];
      el.batchProgressText.textContent = `Checking ${i + 1} / ${phones.length}`;
      el.batchProgressFill.style.width = ((i + 1) / phones.length * 100) + '%';

      // Add pending row
      const row = createBatchRow(phone, 'checking');
      el.batchResults.appendChild(row);

      try {
        const result = await callCheckAPI(phone, state.activeBrand);
        const rawStatus = String(result.status || '').toUpperCase();
        const failed = ['ERROR', 'UNKNOWN', 'CHALLENGE', 'DISABLED', 'RATE_LIMIT', 'AUTH_ERROR'].includes(rawStatus)
          || (result.success === false && rawStatus !== 'REGISTERED' && rawStatus !== 'NOT_REGISTERED');
        const isReg = !failed && result.registered === true;
        const isFresh = !failed && (result.fresh === true || result.registered === false);
        const rowClass = failed ? 'registered' : (isFresh ? 'fresh' : 'registered');
        row.querySelector('.batch-status-dot').className = `batch-status-dot ${rowClass}`;
        row.querySelector('.batch-status-label').className = `batch-status-label ${rowClass}`;
        row.querySelector('.batch-status-label').textContent = failed ? '⚠ Error' : (isFresh ? '✓ Fresh' : '● Registered');
        if (failed) row.title = result.error || result.setup_hint || 'Check failed';
        state.batchResults.push({ phone, platform: state.activeBrand, brandName: brand.name, registered: failed ? null : isReg, fresh: failed ? null : isFresh });
        if (isFresh) haptic('success');
      } catch (err) {
        row.querySelector('.batch-status-dot').className = 'batch-status-dot taken';
        row.querySelector('.batch-status-label').textContent = '⚠ Error';
        state.batchResults.push({ phone, platform: state.activeBrand, brandName: brand.name, registered: null, fresh: null });
      }

      // Small delay between requests
      if (i < phones.length - 1) await sleep(400);
    }

    state.batchRunning = false;
    el.batchProgressText.textContent = `Done — ${phones.length} numbers checked`;
    el.batchExportRow.style.display = 'block';
    haptic('success');
    playSound('success');
  }

  function createBatchRow(phone, status) {
    const row = document.createElement('div');
    row.className = 'batch-result-row';
    row.innerHTML = `
      <div class="batch-status-dot ${status}"></div>
      <div class="batch-result-phone">+91 ${phone.slice(0,5)} ${phone.slice(5)}</div>
      <div class="batch-status-label" style="color:var(--text-muted);">Checking...</div>`;
    return row;
  }

  function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

  // Export CSV
  el.btnBatchExport.addEventListener('click', () => {
    const csv = ['Phone,Platform,Status']
      .concat(state.batchResults.map(r =>
        `"+91${r.phone}","${r.brandName}","${r.registered === true ? 'Registered' : r.registered === false ? 'Not Found' : 'Error'}"`
      )).join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href = url;
    a.download = `nexchecker_${state.activeBrand}_${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    showCopyToast('📥 CSV downloaded!');
  });

  // ── Live stats strip ─────────────────────────────────────────────────────────
  function animateNumber(node, target) {
    if (!node) return;
    const start = Number(String(node.textContent).replace(/[^\d.]/g, '')) || 0;
    const end = Number(target) || 0;
    if (start === end) return;
    const t0 = performance.now();
    const dur = 650;
    function step(now) {
      const p = Math.min(1, (now - t0) / dur);
      const val = Math.round(start + (end - start) * (1 - Math.pow(1 - p, 3)));
      node.textContent = val.toLocaleString('en-IN');
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function renderLiveStats() {
    animateNumber(el.statTotalChecks, state.stats.total_checks || 0);
    if (el.statLiveEngines) {
      if (state.platforms && state.platforms.length) {
        const active = state.platforms.filter(p => p.status === 'active').length;
        el.statLiveEngines.textContent = `${active}/${state.platforms.length}`;
      } else {
        el.statLiveEngines.textContent = '—';
      }
    }
    if (el.statAvgLatency) {
      el.statAvgLatency.textContent = state.avgLatency ? `${Math.round(state.avgLatency)}ms` : '—';
    }
  }

  // ── Check every platform at once ────────────────────────────────────────────
  async function doCheckAll() {
    const phone = getCleanPhone();
    const err = validatePhone(phone);
    if (err) { showError(err); haptic('error'); return; }

    clearError();
    dismissKeyboard();
    haptic('impact');
    playSound('beep');

    const keys = (state.platforms.length
      ? state.platforms.filter(p => p.status !== 'disabled').map(p => p.key)
      : Object.keys(BRANDS));

    el.btnCheckAll.disabled = true;
    el.btnCheckAll.classList.add('is-loading');
    el.allResults.style.display = 'block';
    el.allResults.innerHTML = `
      <div class="all-results-head">
        <div>
          <div class="all-results-title">Scanning every platform…</div>
          <div class="all-results-phone">+91 ${phone.slice(0, 5)} ${phone.slice(5)}</div>
        </div>
        <div class="all-results-count"><span id="allDoneCount">0</span> / ${keys.length}</div>
      </div>
      <div class="all-rows">
        ${keys.map(k => `
          <div class="all-row is-pending" data-key="${k}">
            <div class="all-row-logo skeleton"></div>
            <div class="all-row-main"><span class="all-row-name">${(BRANDS[k] || {}).name || k}</span></div>
            <span class="all-row-status pending">checking…</span>
          </div>`).join('')}
      </div>`;
    el.allResults.scrollIntoView({ behavior: 'smooth', block: 'start' });

    // One verdict row — same markup as renderAllResults, so a single
    // platform's result can land the moment it arrives.
    function allRowHTML(key, res) {
      const brand = BRANDS[key] || { name: key, logo: '' };
      const status = String(res.status || 'UNKNOWN').toUpperCase();
      const isReg = res.registered === true || status === 'REGISTERED';
      const isFresh = res.fresh === true || status === 'NOT_REGISTERED';
      const cls = isFresh ? 'fresh' : isReg ? 'taken' : 'error';
      const label = isFresh ? 'Fresh ✓' : isReg ? 'Registered' : (res.setup_hint ? 'Setup needed' : 'Unavailable');
      const ms = res.latency_ms != null ? `${res.latency_ms}ms` : (res.timing_ms != null ? `${res.timing_ms}ms` : '');
      const tip = res.setup_hint || res.error || '';
      const shortTip = tip.length > 90 ? `${tip.slice(0, 88)}…` : tip;
      return `
        <div class="all-row" data-key="${key}" title="${String(tip).replace(/"/g, '&quot;')}">
          <div class="all-row-logo" style="background:${brand.primary || '#222'}"><img src="${brand.logo}" alt="${brand.name}"></div>
          <div class="all-row-main">
            <span class="all-row-name">${brand.name}</span>
            ${tip && cls === 'error' ? `<span class="all-row-tip">${shortTip}</span>` : ''}
          </div>
          <div class="all-row-side">
            <span class="all-row-status ${cls}">${label}</span>
            ${ms ? `<span class="all-row-ms">${ms}</span>` : ''}
          </div>
        </div>`;
    }

    const results = {};
    const summary = { fresh: 0, registered: 0, errors: 0 };
    let done = 0;

    function updateRow(key, res) {
      results[key] = res;
      const status = String(res.status || 'UNKNOWN').toUpperCase();
      if (res.registered === true || status === 'REGISTERED') summary.registered++;
      else if (res.fresh === true || status === 'NOT_REGISTERED') summary.fresh++;
      else summary.errors++;
      done++;
      const row = el.allResults.querySelector(`.all-row[data-key="${key}"]`);
      if (row) row.outerHTML = allRowHTML(key, res);
      const cnt = document.getElementById('allDoneCount');
      if (cnt) cnt.textContent = done;
      if (res.universal_total_checks != null) {
        state.stats.total_checks = res.universal_total_checks;
        renderLiveStats();
      }
    }

    // Check each platform through the same fast single-check endpoint the
    // single checker uses, at most 4 at a time so the free-tier server is
    // never flooded with browser sessions. A slow or dead platform can no
    // longer kill the whole scan — it just gets its own "Unavailable" row.
    const CONCURRENCY = 4;
    const queue = [...keys];
    async function worker() {
      while (queue.length) {
        const key = queue.shift();
        const started = Date.now();
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 60000);
        try {
          const res = await callCheckAPI(phone, key, controller.signal);
          res.latency_ms = Date.now() - started;
          updateRow(key, res);
        } catch (e) {
          updateRow(key, { status: 'ERROR', error: e.name === 'AbortError' ? 'Timed out (60s)' : (e.message || 'Check failed') });
        } finally {
          clearTimeout(timer);
        }
      }
    }
    await Promise.all(Array.from({ length: Math.min(CONCURRENCY, keys.length) }, () => worker()));

    const head = el.allResults.querySelector('.all-results-head');
    if (head) {
      head.outerHTML = `
        <div class="all-results-head">
          <div>
            <div class="all-results-title">All-platform scan</div>
            <div class="all-results-phone">+91 ${phone.slice(0, 5)} ${phone.slice(5)}</div>
          </div>
          <button class="all-results-copy" id="btnCopyAll">Copy summary</button>
        </div>
        <div class="all-summary-chips">
          <span class="all-chip fresh">${summary.fresh} fresh</span>
          <span class="all-chip taken">${summary.registered} registered</span>
          ${summary.errors ? `<span class="all-chip error">${summary.errors} unavailable</span>` : ''}
        </div>`;
      const copyBtn = document.getElementById('btnCopyAll');
      if (copyBtn) {
        copyBtn.addEventListener('click', () => {
          const lines = [`NexChecker — +91 ${phone}`];
          keys.forEach(k => {
            const res = results[k] || {};
            const status = String(res.status || '').toUpperCase();
            const isReg = res.registered === true || status === 'REGISTERED';
            const isFresh = res.fresh === true || status === 'NOT_REGISTERED';
            lines.push(`${(BRANDS[k] || {}).name || k}: ${isFresh ? 'Fresh' : isReg ? 'Registered' : 'Unavailable'}`);
          });
          copyToClipboard(lines.join('\n'));
        });
      }
    }
    const foot = document.createElement('div');
    foot.className = 'all-results-foot';
    foot.textContent = 'Tap any platform above to open its single checker.';
    el.allResults.appendChild(foot);

    el.btnCheckAll.disabled = false;
    el.btnCheckAll.classList.remove('is-loading');
    haptic('success');
    playSound('success');
  }

  function renderAllResults(payload, phone) {
    const platforms = payload.platforms || {};
    const summary = payload.summary || {};
    const order = Object.keys(BRANDS);
    const keys = Object.keys(platforms).sort((a, b) => order.indexOf(a) - order.indexOf(b));

    const rows = keys.map(key => {
      const res = platforms[key] || {};
      const brand = BRANDS[key] || { name: key, logo: '' };
      const status = String(res.status || 'UNKNOWN').toUpperCase();
      const isReg = res.registered === true || status === 'REGISTERED';
      const isFresh = res.fresh === true || status === 'NOT_REGISTERED';
      const cls = isFresh ? 'fresh' : isReg ? 'taken' : 'error';
      const label = isFresh ? 'Fresh ✓' : isReg ? 'Registered' : (res.setup_hint ? 'Setup needed' : 'Unavailable');
      const ms = res.latency_ms != null ? `${res.latency_ms}ms` : '';
      const tip = res.setup_hint || res.error || '';
      const shortTip = tip.length > 90 ? `${tip.slice(0, 88)}…` : tip;
      return `
        <div class="all-row" title="${String(tip).replace(/"/g, '&quot;')}">
          <div class="all-row-logo" style="background:${brand.primary || '#222'}"><img src="${brand.logo}" alt="${brand.name}"></div>
          <div class="all-row-main">
            <span class="all-row-name">${brand.name}</span>
            ${tip && cls === 'error' ? `<span class="all-row-tip">${shortTip}</span>` : ''}
          </div>
          <div class="all-row-side">
            <span class="all-row-status ${cls}">${label}</span>
            ${ms ? `<span class="all-row-ms">${ms}</span>` : ''}
          </div>
        </div>`;
    }).join('');

    el.allResults.innerHTML = `
      <div class="all-results-head">
        <div>
          <div class="all-results-title">All-platform scan</div>
          <div class="all-results-phone">+91 ${phone.slice(0, 5)} ${phone.slice(5)}</div>
        </div>
        <button class="all-results-copy" id="btnCopyAll">Copy summary</button>
      </div>
      <div class="all-summary-chips">
        <span class="all-chip fresh">${summary.fresh || 0} fresh</span>
        <span class="all-chip taken">${summary.registered || 0} registered</span>
        ${summary.errors ? `<span class="all-chip error">${summary.errors} unavailable</span>` : ''}
      </div>
      <div class="all-rows">${rows}</div>
      <div class="all-results-foot">Tap any platform above to open its single checker.</div>`;

    const copyBtn = document.getElementById('btnCopyAll');
    if (copyBtn) {
      copyBtn.addEventListener('click', () => {
        const lines = [`NexChecker — +91 ${phone}`];
        keys.forEach(key => {
          const res = platforms[key] || {};
          const status = String(res.status || '').toUpperCase();
          const isReg = res.registered === true || status === 'REGISTERED';
          const isFresh = res.fresh === true || status === 'NOT_REGISTERED';
          const label = isFresh ? 'Fresh' : isReg ? 'Registered' : 'Unavailable';
          lines.push(`${(BRANDS[key] || {}).name || key}: ${label}`);
        });
        copyToClipboard(lines.join('\n'));
      });
    }

    el.allResults.querySelectorAll('.all-row').forEach((row, index) => {
      const key = keys[index];
      row.addEventListener('click', () => {
        const chip = document.querySelector(`.service-chip[data-platform="${key}"]`);
        switchBrand(key, chip);
      });
      row.style.cursor = 'pointer';
    });
  }

  el.btnCheckAll.addEventListener('click', doCheckAll);

  // ── Gate "Continue to Checker" — dismiss the overlay, use the app as guest ──
  const btnGateContinue = document.getElementById('btnGateContinue');
  if (btnGateContinue) {
    btnGateContinue.addEventListener('click', () => {
      const gate = document.getElementById('securityGate');
      const app = document.getElementById('app');
      if (gate) gate.style.display = 'none';
      if (app) app.style.display = 'block';
    });
  }

  // ── API Health Check + Real Stats ────────────────────────────────────────────
  async function checkHealth() {
    try {
      const r = await fetch('/api/health');
      if (!r.ok) throw new Error();
      const data = await r.json();
      // Update live indicator
      const pulse = document.querySelector('.status-pulse');
      const text  = document.querySelector('.status-text');
      if (pulse) pulse.style.background = '';
      if (text)  { text.textContent = 'LIVE'; text.style.color = ''; }
      // Render real stats if available
      if (data) {
        state.stats = {
          total_checks: data.total_checks || 0,
          registered_checks: data.registered_checks || 0,
          fresh_checks: data.fresh_checks || 0,
          platform_checks: data.platform_checks || {},
        };
        state.avgLatency = data.avg_latency_ms || null;
        renderBannerStats();
        renderLiveStats();
      }
    } catch {
      const pulse = document.querySelector('.status-pulse');
      const text  = document.querySelector('.status-text');
      if (pulse) pulse.style.background = '#f87171';
      if (text)  { text.textContent = 'DOWN'; text.style.color = '#f87171'; }
    }
  }

  // ── Platform Availability (live engine status) ────────────────────────────
  async function fetchPlatforms() {
    try {
      const resp = await fetch('/api/platforms');
      if (!resp.ok) return;
      const data = await resp.json();
      if (!Array.isArray(data.platforms)) return;
      state.platforms = data.platforms;
      renderPlatformStatus();
      renderLiveStats();
      pickWorkingDefault();

      // While the browser engine is downloading, keep the note moving.
      const installing = data.platforms.some(p => p.status === 'installing');
      if (installing && !state.installWatch) {
        state.installWatch = true;
        setTimeout(async () => {
          state.installWatch = false;
          await fetchPlatforms();
        }, 6000);
      }
    } catch (err) {
      console.warn('Could not load platform status:', err);
    }
  }

  function platformInfo(key) {
    return (state.platforms || []).find(p => p.key === key) || null;
  }

  function renderPlatformStatus() {
    const needsSetup = [];

    state.platforms.forEach(p => {
      const ready = p.status === 'active';
      const installing = p.status === 'installing';
      if (!ready) needsSetup.push(p);

      // Engine card in the Engines tab
      const card = document.querySelector(`.engine-card[data-platform="${p.key}"]`);
      if (card) {
        const dot = card.querySelector('.engine-dot');
        const label = card.querySelector('.engine-status-label');
        const color = ready ? '' : (installing ? '#38bdf8' : '#f59e0b');
        if (dot) dot.style.background = color;
        if (label) {
          label.textContent = ready ? 'ACTIVE'
            : installing ? 'SETTING UP'
            : (p.status === 'disabled' ? 'OFFLINE' : 'SETUP');
          label.style.color = color;
        }
        card.title = ready ? `${p.label} is live` : (p.setup_hint || 'Needs setup');
      }

      // Service chip: subtle marker, still tappable
      const chip = document.querySelector(`.service-chip[data-platform="${p.key}"]`);
      if (chip) {
        chip.classList.toggle('needs-setup', !ready);
        chip.title = ready ? `${p.label} is live` : (p.setup_hint || 'Needs setup');
      }
    });

    if (el.engineSetupNote) {
      if (!needsSetup.length) {
        el.engineSetupNote.style.display = 'none';
        el.engineSetupNote.innerHTML = '';
      } else {
        // Group platforms that share the same fix so the note stays short.
        const groups = new Map();
        needsSetup.forEach(p => {
          const hint = p.setup_hint || 'Not configured';
          if (!groups.has(hint)) groups.set(hint, []);
          groups.get(hint).push(p.label);
        });
        const installing = needsSetup.some(p => p.status === 'installing');

        el.engineSetupNote.style.display = 'block';
        el.engineSetupNote.innerHTML = `
          <div class="engine-setup-title">⚙ ${needsSetup.length} engine${needsSetup.length > 1 ? 's' : ''} ${installing ? 'setting up' : 'need one-time setup'}</div>
          ${[...groups.entries()].map(([hint, names]) => `
            <div class="engine-setup-row">
              <span class="engine-setup-name">${names.join(', ')}</span>
              <span class="engine-setup-hint">${hint}</span>
            </div>`).join('')}
          <button class="engine-setup-btn" id="btnEngineSetup" ${installing ? 'disabled' : ''}>
            ${installing ? 'Setting up…' : 'Set up browser engine'}
          </button>
          <div class="engine-setup-status" id="engineSetupStatus">${installing ? 'Downloading the browser engine — this happens once.' : 'One tap. NexChecker uses your Chrome/Edge, or downloads its own browser.'}</div>
          <div class="engine-setup-foot">Everything else is live right now — the chips above keep working.</div>`;

        const btn = document.getElementById('btnEngineSetup');
        if (btn) btn.onclick = startBrowserSetup;
      }
    }
  }

  // One-tap engine setup: asks the server to install a browser, then polls it.
  async function startBrowserSetup() {
    const btn = document.getElementById('btnEngineSetup');
    const status = () => document.getElementById('engineSetupStatus');
    if (btn) { btn.disabled = true; btn.textContent = 'Setting up…'; }
    const line = status();
    if (line) line.textContent = 'Starting the one-time browser download…';

    try {
      const resp = await fetch('/api/engines/setup', { method: 'POST' });
      const data = await resp.json();
      if (line && data.message) line.textContent = data.message;
    } catch (err) {
      if (line) line.textContent = 'Could not start setup. Check the connection and try again.';
      if (btn) { btn.disabled = false; btn.textContent = 'Set up browser engine'; }
      return;
    }

    let tries = 0;
    const poll = async () => {
      tries += 1;
      try {
        const resp = await fetch('/api/engines/status');
        const st = await resp.json();
        const el2 = status();
        if (el2) el2.textContent = st.installing
          ? `Downloading the browser engine… (${tries * 3}s)`
          : (st.detail || st.state || 'Working…');
        if (st.installing && tries < 120) { setTimeout(poll, 3000); return; }
        if (st.available) {
          await fetchPlatforms();
          showCopyToast('Browser engine ready');
          haptic('success');
          return;
        }
      } catch (_) { /* keep polling */ }
      if (tries < 40) { setTimeout(poll, 3000); return; }
      const el3 = status();
      if (el3) el3.textContent = 'Setup is taking longer than usual — reload the page in a minute.';
      if (btn) { btn.disabled = false; btn.textContent = 'Try again'; }
    };
    setTimeout(poll, 1500);
  }

  // If the default brand cannot answer yet, start on a platform that can.
  function pickWorkingDefault() {
    if (!state.platforms.length) return;
    const current = platformInfo(state.activeBrand);
    if (current && current.status === 'active') return;
    const working = state.platforms.find(p => p.status === 'active');
    if (!working || working.key === state.activeBrand) return;
    const chip = document.querySelector(`.service-chip[data-platform="${working.key}"]`);
    switchBrand(working.key, chip);
    showCopyToast(`${working.label} selected — ready to check`);
  }

  // ── Init ──────────────────────────────────────────────────────────────────────
  async function init() {
    // 1) Telegram session check — a failed/expired session no longer blocks
    // the web app; it just continues as a guest (no Telegram needed).
    const isAuthed = await enforceTelegramSecurity();
    if (!isAuthed) {
      console.warn('[NexChecker Security] Telegram session not verified — continuing as guest.');
    }

    // Apply default brand (force = render even though zomato is already active)
    switchBrand('zomato', document.querySelector('.service-chip[data-platform="zomato"]'), true);

    // Handle URL search parameters (e.g. ?phone=9027936246&platform=zomato)
    try {
      const urlParams = new URLSearchParams(window.location.search);
      const qPlatform = (urlParams.get('platform') || '').toLowerCase();
      const qPhone = urlParams.get('phone');
      if (qPlatform && BRANDS[qPlatform]) {
        const chip = document.querySelector(`.service-chip[data-platform="${qPlatform}"]`);
        switchBrand(qPlatform, chip);
      }
      if (qPhone) {
        const clean = cleanIndianPhone(qPhone);
        if (clean) {
          el.mobileInput.value = clean.length > 5 ? clean.slice(0, 5) + ' ' + clean.slice(5) : clean;
          if (clean.length === 10) {
            setTimeout(() => doCheck(), 350);
          }
        }
      }
    } catch (_) {}

    // Health check + live engine availability every 30s
    checkHealth();
    fetchPlatforms();
    setInterval(checkHealth, 30000);
    setInterval(fetchPlatforms, 60000);

    // Render history
    renderHistory();

    // Focus input if not pre-filled
    if (!el.mobileInput.value) {
      setTimeout(() => el.mobileInput.focus(), 300);
    }

  }

  init();

})();
