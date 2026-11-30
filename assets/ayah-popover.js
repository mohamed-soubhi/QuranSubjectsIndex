// Ayah text popover shared by the explorer and book pages.
//
// Needs assets/quran-meta.js and a page config loaded first:
//   const POPOVER_TEXT = {
//     title(surah, from, to), erratum(surah, from, maxAyah),   // -> string
//     loading, needsServer, notFound,                          // strings
//     offsetX,          // horizontal offset of the popover from the reference (px)
//     preloadDelay,     // ms after window load before fetching the Ayah texts
//   };
// Exposes loadQuranText(), showAyahPopover(el) and hidePopover() globally
// (hidePopover is used by the close button's onclick).

let quranCache = null;
let quranPromise = null;
let hoverTimeout = null;
let activeRef = null;

function loadQuranText() {
  if (quranCache) return Promise.resolve(quranCache);
  if (quranPromise) return quranPromise;
  quranPromise = fetch('data/quran_text_hafs.json')
    .then(resp => {
      if (!resp.ok) throw new Error('Network error: ' + resp.status);
      return resp.json();
    })
    .then(data => {
      quranCache = data.ayahs || {};
      return quranCache;
    })
    .catch(err => {
      console.warn('Could not load data/quran_text_hafs.json directly.', err);
      quranPromise = null;
      return null;
    });
  return quranPromise;
}

window.addEventListener('load', () => {
  setTimeout(loadQuranText, POPOVER_TEXT.preloadDelay);
});

function hidePopover() {
  const popover = document.getElementById('ayahPopover');
  if (popover) popover.style.display = 'none';
  if (activeRef) {
    activeRef.classList.remove('active-ayah');
    activeRef = null;
  }
}

async function showAyahPopover(el) {
  activeRef = el;
  el.classList.add('active-ayah');

  const popover = document.getElementById('ayahPopover');
  const popoverTitle = document.getElementById('popoverTitle');
  const popoverBody = document.getElementById('popoverBody');
  if (!popover || !popoverTitle || !popoverBody) return;

  const s = parseInt(el.getAttribute('data-s'));
  const from = parseInt(el.getAttribute('data-from'));
  const to = parseInt(el.getAttribute('data-to'));
  const maxA = SURAH_MAX_AYAHS[s] || 0;

  popoverTitle.innerText = POPOVER_TEXT.title(s, from, to);
  popoverBody.innerHTML = `<div style="text-align: center; color: #64748b; font-size: 1rem; padding: 10px;">${POPOVER_TEXT.loading}</div>`;

  const rect = el.getBoundingClientRect();
  const scrollX = window.pageXOffset || document.documentElement.scrollLeft;
  const scrollY = window.pageYOffset || document.documentElement.scrollTop;

  const top = rect.bottom + scrollY + 8;
  let left = rect.left + scrollX + POPOVER_TEXT.offsetX;

  // Keep the popover on screen
  if (left < 16) left = 16;
  if (left + 390 > window.innerWidth) left = Math.max(16, window.innerWidth - 410);

  popover.style.top = top + 'px';
  popover.style.left = left + 'px';
  popover.style.display = 'block';

  const cache = await loadQuranText();

  // Citations past the end of the Surah are documented misprints in the
  // printed book (e.g. 77:78 on PDF page 25 / printed page 24)
  let alertMsg = '';
  if (maxA > 0 && from > maxA) {
    alertMsg = `<div class="popover-alert">⚠️ ${POPOVER_TEXT.erratum(s, from, maxA)}</div>`;
  }

  if (!cache) {
    popoverBody.innerHTML = alertMsg || `<div style="color: #b91c1c; font-size: 0.95rem;">${POPOVER_TEXT.needsServer}</div>`;
    return;
  }

  let contentHtml = '';
  for (let a = from; a <= to; a++) {
    if (a > maxA && maxA > 0) continue;
    const text = cache[`${s}:${a}`] || '';
    if (text) {
      contentHtml += `
        <div class="popover-ayah-item">
          <span class="popover-ayah-badge">﴿${a}﴾</span>
          ${text}
        </div>
      `;
    }
  }
  contentHtml += alertMsg;

  popoverBody.innerHTML = contentHtml || `<div style="color: #64748b;">${POPOVER_TEXT.notFound}</div>`;
}

// One set of delegated listeners serves every .a-ref on the page,
// including references rendered later (explorer results).
document.addEventListener('mouseover', (e) => {
  const el = e.target.closest && e.target.closest('.a-ref');
  if (!el || (e.relatedTarget && el.contains(e.relatedTarget))) return;
  clearTimeout(hoverTimeout);
  hoverTimeout = setTimeout(() => showAyahPopover(el), 180);
});

document.addEventListener('mouseout', (e) => {
  const el = e.target.closest && e.target.closest('.a-ref');
  if (el && !(e.relatedTarget && el.contains(e.relatedTarget))) clearTimeout(hoverTimeout);
});

document.addEventListener('click', (e) => {
  const ref = e.target.closest && e.target.closest('.a-ref');
  if (ref) {
    clearTimeout(hoverTimeout);
    showAyahPopover(ref);
    return;
  }
  const popover = document.getElementById('ayahPopover');
  if (popover && popover.style.display !== 'none' && !popover.contains(e.target)) {
    hidePopover();
  }
});

// Keyboard access to ayah references: Enter/Space opens the popover,
// Escape closes it and returns focus to the reference.
document.addEventListener('keydown', (e) => {
  const ref = e.target.closest && e.target.closest('.a-ref');
  if (ref && (e.key === 'Enter' || e.key === ' ')) {
    e.preventDefault();
    clearTimeout(hoverTimeout);
    showAyahPopover(ref);
  } else if (e.key === 'Escape' && activeRef) {
    const lastRef = activeRef;
    hidePopover();
    lastRef.focus();
  }
});
