/* ==============================================================================
   NexChecker — theme + UI enhancements
   Small, self-contained script: dark/light switch with memory, safe to run
   before app.js. Nothing here touches the checker logic.
   ============================================================================== */
(function () {
  "use strict";

  var STORAGE_KEY = "nex-theme";
  var root = document.documentElement;

  function systemPrefersLight() {
    try {
      return window.matchMedia("(prefers-color-scheme: light)").matches;
    } catch (e) {
      return false;
    }
  }

  function applyTheme(theme) {
    var light = theme === "light";
    if (light) {
      root.setAttribute("data-theme", "light");
    } else {
      root.removeAttribute("data-theme");
    }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", light ? "#f4f5fa" : "#06060b");
    var btn = document.getElementById("nexThemeBtn");
    if (btn) {
      btn.setAttribute("aria-pressed", light ? "true" : "false");
      btn.setAttribute("title", light ? "Switch to dark mode" : "Switch to light mode");
      btn.innerHTML = light ? ICON_MOON : ICON_SUN;
    }
  }

  var ICON_SUN =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">' +
    '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2' +
    'M5.2 5.2l1.4 1.4M17.4 17.4l1.4 1.4M18.8 5.2l-1.4 1.4M6.6 17.4l-1.4 1.4"/></svg>';
  var ICON_MOON =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">' +
    '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg>';

  var saved = null;
  try { saved = localStorage.getItem(STORAGE_KEY); } catch (e) { saved = null; }
  // Dark is the signature look; the system preference only wins on first run
  // when it is explicitly light.
  applyTheme(saved || (systemPrefersLight() ? "light" : "dark"));

  function attach() {
    var btn = document.getElementById("nexThemeBtn");
    if (!btn || btn.dataset.bound) return;
    btn.dataset.bound = "1";
    btn.addEventListener("click", function () {
      var light = root.getAttribute("data-theme") === "light";
      var next = light ? "dark" : "light";
      applyTheme(next);
      try { localStorage.setItem(STORAGE_KEY, next); } catch (e) {}
    });
    // Keep the icon in sync after app.js re-renders the header.
    applyTheme(root.getAttribute("data-theme") === "light" ? "light" : "dark");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", attach);
  } else {
    attach();
  }
  // The gate hides #app on first load; try again shortly after it appears.
  setTimeout(attach, 800);
  setTimeout(attach, 2500);
})();
