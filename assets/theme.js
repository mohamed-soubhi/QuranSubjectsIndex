/* ==========================================================================
   QuranSubjectsIndex — Theme Controller (assets/theme.js)
   Zero-FOUC dark/light theme detection, localStorage persistence, live
   system preference tracking, and accessible navbar toggle button.
   ========================================================================== */
(function () {
  var STORAGE_KEY = 'qsi_theme';
  var root = document.documentElement;
  var mql = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

  var ICON_MOON =
    '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';

  var ICON_SUN =
    '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<circle cx="12" cy="12" r="5"/>' +
    '<line x1="12" y1="1" x2="12" y2="3"/>' +
    '<line x1="12" y1="21" x2="12" y2="23"/>' +
    '<line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/>' +
    '<line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/>' +
    '<line x1="1" y1="12" x2="3" y2="12"/>' +
    '<line x1="21" y1="12" x2="23" y2="12"/>' +
    '<line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/>' +
    '<line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>';

  function getSaved() {
    try {
      var v = localStorage.getItem(STORAGE_KEY);
      return v === 'dark' || v === 'light' ? v : null;
    } catch (e) {
      return null;
    }
  }

  function getEffective() {
    var attr = root.getAttribute('data-theme');
    if (attr === 'dark' || attr === 'light') return attr;
    var saved = getSaved();
    if (saved) return saved;
    return mql && mql.matches ? 'dark' : 'light';
  }

  function updateMetaThemeColor(theme) {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) {
      meta.setAttribute('content', theme === 'dark' ? '#082f28' : '#0f5c4c');
    }
  }

  function syncButton(btn) {
    if (!btn) return;
    var dark = getEffective() === 'dark';
    var isEn = (root.getAttribute('lang') || '').toLowerCase().indexOf('en') === 0;
    btn.innerHTML = dark ? ICON_SUN : ICON_MOON;
    btn.setAttribute('aria-pressed', dark ? 'true' : 'false');
    var label = dark
      ? (isEn ? 'Switch to light mode' : 'تفعيل الوضع الفاتح')
      : (isEn ? 'Switch to dark mode' : 'تفعيل الوضع الداكن');
    btn.setAttribute('aria-label', label);
    btn.setAttribute('title', label);
  }

  function applyTheme(theme, persist) {
    if (theme === 'dark' || theme === 'light') {
      root.setAttribute('data-theme', theme);
      if (persist) {
        try {
          localStorage.setItem(STORAGE_KEY, theme);
        } catch (e) {
          /* ignore storage errors in restricted contexts */
        }
      }
    } else {
      root.removeAttribute('data-theme');
      if (persist) {
        try {
          localStorage.removeItem(STORAGE_KEY);
        } catch (e) {
          /* ignore */
        }
      }
    }
    updateMetaThemeColor(getEffective());
    syncButton(document.getElementById('themeToggleBtn'));
  }

  // Run immediately in <head> before first paint to avoid flash of wrong theme
  var initialSaved = getSaved();
  root.setAttribute('data-theme', initialSaved || (mql && mql.matches ? 'dark' : 'light'));

  function mountToggle() {
    updateMetaThemeColor(getEffective());
    var existing = document.getElementById('themeToggleBtn');
    if (existing) {
      syncButton(existing);
      return;
    }
    var util = document.querySelector('.global-nav .nav-left-utility, .global-nav .nav-right-utility');
    var navContainer = document.querySelector('.global-nav .global-nav-container');
    if (!util && !navContainer) return;

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.id = 'themeToggleBtn';
    btn.className = 'theme-toggle-btn';
    syncButton(btn);
    btn.addEventListener('click', function () {
      var next = getEffective() === 'dark' ? 'light' : 'dark';
      applyTheme(next, true);
    });

    if (util) {
      util.insertBefore(btn, util.firstChild);
      return;
    }
    var mobileToggle = navContainer.querySelector('#navMobileToggle');
    if (mobileToggle) {
      var wrap = document.createElement('div');
      wrap.className = 'nav-utility-inline';
      mobileToggle.parentNode.insertBefore(wrap, mobileToggle);
      wrap.appendChild(btn);
      wrap.appendChild(mobileToggle);
    } else {
      navContainer.appendChild(btn);
    }
  }

  if (mql && mql.addEventListener) {
    mql.addEventListener('change', function () {
      if (!getSaved()) {
        root.setAttribute('data-theme', mql.matches ? 'dark' : 'light');
        updateMetaThemeColor(getEffective());
        syncButton(document.getElementById('themeToggleBtn'));
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountToggle);
  } else {
    mountToggle();
  }

  window.QSITheme = {
    get: getEffective,
    set: function (theme) {
      applyTheme(theme, true);
    },
    toggle: function () {
      var next = getEffective() === 'dark' ? 'light' : 'dark';
      applyTheme(next, true);
      return next;
    }
  };
})();
