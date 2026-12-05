// Ayah text & topic-tags popover shared by the explorer, book, and stats pages.
//
// Needs assets/quran-meta.js (and assets/topic-labels.js when tags are enabled)
// plus a page config loaded first:
//   const POPOVER_TEXT = {
//     title(surah, from, to), erratum(surah, from, maxAyah),   // -> string
//     loading, needsServer, notFound,                          // strings
//     offsetX,          // horizontal offset of the popover from the reference (px)
//     preloadDelay,     // ms after window load before fetching the Ayah texts
//     // Optional tag-display hooks:
//     getAyahTags(surah, ayah, el),  // -> Promise<{topics, currentTid?} | null>
//     onTagClick(topic),             // optional in-place handler (e.g. book.js)
//     preloadStats,                  // boolean: lazily fetch data/quran_ayah_statistics.json
//     bookPage,                      // 'book.html' or 'book_en.html'
//     statsPage,                     // 'stats.html' or 'stats_en.html'
//     tagsHeading(count),            // e.g. n => `المواضيع المرتبطة (${n})`
//     moreTags(count),               // e.g. n => `+${n} أخرى`
//     viewInStats,                   // e.g. 'عرض في الإحصائيات ←'
//     isEnglish,                     // boolean for tooltip formatting
//   };
// Exposes loadQuranText(), loadAyahStats(), showAyahPopover(el) and hidePopover()
// globally (hidePopover is used by the close button's onclick).

let quranCache = null;
let quranPromise = null;
let ayahStatsCache = null;
let ayahStatsPromise = null;
let hoverTimeout = null;
let activeRef = null;
let popoverBackdrop = null;
let sheetSwipeBound = false;

const SHEET_BREAKPOINT_PX = 640;
const SINGLE_VISIBLE_TAGS = 8;
const RANGE_VISIBLE_TAGS = 4;

function isSheetMode() {
  return typeof window !== 'undefined' && window.innerWidth <= SHEET_BREAKPOINT_PX;
}

function isTouchHoverDisabled() {
  return isSheetMode() || (typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(hover: none)').matches);
}

function ensureSheetChrome(popover) {
  if (!popover) return null;
  if (!popoverBackdrop) {
    popoverBackdrop = document.createElement('div');
    popoverBackdrop.className = 'popover-backdrop';
    popoverBackdrop.setAttribute('aria-hidden', 'true');
    popoverBackdrop.addEventListener('click', () => hidePopover(true));
    document.body.appendChild(popoverBackdrop);
  }
  if (!popover.querySelector('.popover-sheet-handle')) {
    const handle = document.createElement('div');
    handle.className = 'popover-sheet-handle';
    handle.setAttribute('aria-hidden', 'true');
    popover.insertBefore(handle, popover.firstChild);
  }
  if (!sheetSwipeBound) {
    sheetSwipeBound = true;
    let startY = 0;
    let deltaY = 0;
    let dragging = false;

    const onStart = (e) => {
      if (!popover.classList.contains('is-sheet') || !e.touches || e.touches.length !== 1) return;
      const target = e.target;
      if (!target.closest('.popover-sheet-handle, .popover-header')) return;
      startY = e.touches[0].clientY;
      deltaY = 0;
      dragging = true;
      popover.style.transition = 'none';
    };
    const onMove = (e) => {
      if (!dragging || !e.touches || e.touches.length !== 1) return;
      deltaY = Math.max(0, e.touches[0].clientY - startY);
      popover.style.transform = `translateY(${deltaY}px)`;
      if (deltaY > 8) e.preventDefault();
    };
    const onEnd = () => {
      if (!dragging) return;
      dragging = false;
      popover.style.transition = 'transform 0.2s ease';
      if (deltaY > 70) {
        popover.style.transform = '';
        popover.style.transition = '';
        hidePopover(true);
      } else {
        popover.style.transform = '';
        setTimeout(() => { popover.style.transition = ''; }, 220);
      }
    };
    popover.addEventListener('touchstart', onStart, { passive: true });
    popover.addEventListener('touchmove', onMove, { passive: false });
    popover.addEventListener('touchend', onEnd, { passive: true });
    popover.addEventListener('touchcancel', onEnd, { passive: true });
  }
  return popoverBackdrop;
}

function loadQuranText() {
  if (quranCache) return Promise.resolve(quranCache);
  if (quranPromise) return quranPromise;
  const quranUrl = (typeof POPOVER_TEXT !== 'undefined' && POPOVER_TEXT.quranTextUrl) || 'data/quran_text_hafs.json';
  quranPromise = fetch(quranUrl)
    .then(resp => {
      if (!resp.ok) throw new Error('Network error: ' + resp.status);
      return resp.json();
    })
    .then(data => {
      quranCache = data.ayahs || {};
      return quranCache;
    })
    .catch(err => {
      console.warn('Could not load Quran text JSON directly.', err);
      quranPromise = null;
      return null;
    });
  return quranPromise;
}

function loadAyahStats() {
  if (ayahStatsCache) return Promise.resolve(ayahStatsCache);
  if (ayahStatsPromise) return ayahStatsPromise;
  const statsUrl = (typeof POPOVER_TEXT !== 'undefined' && POPOVER_TEXT.statsJsonUrl) || 'data/quran_ayah_statistics.json';
  ayahStatsPromise = fetch(statsUrl)
    .then(resp => {
      if (!resp.ok) throw new Error('Network error: ' + resp.status);
      return resp.json();
    })
    .then(data => {
      ayahStatsCache = data;
      return ayahStatsCache;
    })
    .catch(err => {
      console.warn('Could not load Ayah statistics JSON directly.', err);
      ayahStatsPromise = null;
      return null;
    });
  return ayahStatsPromise;
}

function shouldDeferPreload() {
  if (typeof window === 'undefined') return false;
  if (isTouchHoverDisabled()) return true;
  const conn = navigator && (navigator.connection || navigator.mozConnection || navigator.webkitConnection);
  if (conn && conn.saveData) return true;
  return false;
}

window.addEventListener('load', () => {
  if (shouldDeferPreload()) return; // Phase 4 (#8): load lazily on first tap on touch/Save-Data
  setTimeout(() => {
    const p = loadQuranText();
    if (typeof POPOVER_TEXT !== 'undefined' && POPOVER_TEXT.preloadStats) {
      p.finally(() => loadAyahStats());
    }
  }, POPOVER_TEXT.preloadDelay);
});

function escapePopoverHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function positionPopover(popover, el) {
  ensureSheetChrome(popover);
  if (isSheetMode()) {
    popover.classList.add('is-sheet');
    popover.setAttribute('aria-modal', 'true');
    popover.style.top = '';
    popover.style.left = '';
    popover.style.display = 'flex';
    if (popoverBackdrop) popoverBackdrop.classList.add('is-open');
    document.body.classList.add('popover-sheet-open');
    return;
  }

  popover.classList.remove('is-sheet');
  popover.removeAttribute('aria-modal');
  popover.style.transform = '';
  if (popoverBackdrop) popoverBackdrop.classList.remove('is-open');
  document.body.classList.remove('popover-sheet-open');

  const rect = el.getBoundingClientRect();
  const scrollX = window.pageXOffset || document.documentElement.scrollLeft;
  const scrollY = window.pageYOffset || document.documentElement.scrollTop;
  const margin = 16;

  // Measure actual rendered dimensions
  const popWidth = popover.offsetWidth || 380;
  const popHeight = popover.offsetHeight || 160;

  let left = rect.left + scrollX + (POPOVER_TEXT.offsetX || 0);
  const maxLeft = Math.max(margin, scrollX + window.innerWidth - popWidth - margin);
  if (left < scrollX + margin) left = scrollX + margin;
  if (left > maxLeft) left = maxLeft;

  // Prefer below the reference; flip above if overflowing the bottom of viewport
  const spaceBelow = window.innerHeight - rect.bottom - 12;
  const spaceAbove = rect.top - 72; // leave clearance below fixed 64px global nav
  let top = rect.bottom + scrollY + 8;
  if (spaceBelow < popHeight && spaceAbove > spaceBelow) {
    top = Math.max(scrollY + 72, rect.top + scrollY - popHeight - 8);
  }

  popover.style.top = top + 'px';
  popover.style.left = left + 'px';
}

function buildTagChipsHtml(topics, currentTid, maxVisible, compact) {
  if (!Array.isArray(topics) || topics.length === 0) return '';
  const hasLabelsApi = typeof TopicLabels !== 'undefined';
  const isEn = Boolean(POPOVER_TEXT.isEnglish);
  const bookPage = POPOVER_TEXT.bookPage || (isEn ? 'fahras_book_en.html' : 'fahras_book.html');
  const useInPlace = typeof POPOVER_TEXT.onTagClick === 'function';

  const chips = topics.map((topic, idx) => {
    const text = hasLabelsApi
      ? TopicLabels.getChipDisplayText(topic, topics)
      : (topic.display_title || topic.title || '');
    const tip = hasLabelsApi
      ? TopicLabels.formatTopicTooltip(topic, isEn)
      : (topic.label || topic.title || '');
    const isCurrent = currentTid != null && String(topic.id) === String(currentTid);
    const hiddenClass = idx >= maxVisible ? ' popover-tag-hidden' : '';
    const currentClass = isCurrent ? ' popover-tag-current' : '';
    const compactClass = compact ? ' popover-tag-compact' : '';
    const page = topic.page || '';
    const href = typeof POPOVER_TEXT.topicHref === 'function'
      ? POPOVER_TEXT.topicHref(topic)
      : `${bookPage}?page=${page}&tid=${topic.id}#page-${page}`;

    const bookFlag = topic.book_id && POPOVER_TEXT.bookBadges && POPOVER_TEXT.bookBadges[topic.book_id]
      ? `<span class="popover-book-flag popover-book-${topic.book_id}">${escapePopoverHtml(POPOVER_TEXT.bookBadges[topic.book_id])}</span> `
      : '';
    if (useInPlace) {
      return `<button type="button" class="popover-tag-chip${currentClass}${compactClass}${hiddenClass}" data-tag-tid="${topic.id}" data-tag-page="${page}" title="${escapePopoverHtml(tip)}">${bookFlag}${escapePopoverHtml(text)}</button>`;
    }
    return `<a href="${href}" class="popover-tag-chip${currentClass}${compactClass}${hiddenClass}" data-tag-tid="${topic.id}" data-tag-page="${page}" title="${escapePopoverHtml(tip)}">${bookFlag}${escapePopoverHtml(text)}</a>`;
  });

  const overflow = topics.length - maxVisible;
  if (overflow > 0) {
    const moreText = typeof POPOVER_TEXT.moreTags === 'function'
      ? POPOVER_TEXT.moreTags(overflow)
      : `+${overflow}`;
    chips.push(`<button type="button" class="popover-tag-more" data-expand-tags="1">${escapePopoverHtml(moreText)}</button>`);
  }

  return `<div class="popover-tags-list">${chips.join('')}</div>`;
}

function buildStatsFooterHtml(surah, ayah) {
  if (!POPOVER_TEXT.statsPage || !POPOVER_TEXT.viewInStats) return '';
  const href = `${POPOVER_TEXT.statsPage}?ayah=${surah}:${ayah}`;
  return `<div class="popover-stats-footer"><a href="${href}" class="popover-stats-link">${escapePopoverHtml(POPOVER_TEXT.viewInStats)}</a></div>`;
}

function hidePopover(restoreFocus) {
  const popover = document.getElementById('ayahPopover');
  const wasSheet = popover && popover.classList.contains('is-sheet');
  const prevRef = activeRef;
  if (popover) {
    popover.style.display = 'none';
    popover.style.transform = '';
    popover.classList.remove('is-sheet');
    popover.removeAttribute('aria-modal');
  }
  if (popoverBackdrop) popoverBackdrop.classList.remove('is-open');
  document.body.classList.remove('popover-sheet-open');
  if (activeRef) {
    activeRef.classList.remove('active-ayah');
    activeRef = null;
  }
  if ((restoreFocus || wasSheet) && prevRef && typeof prevRef.focus === 'function') {
    try { prevRef.focus({ preventScroll: true }); } catch (_) { prevRef.focus(); }
  }
}

async function showAyahPopover(el, opts) {
  const moveFocus = Boolean((opts && opts.focus) || isSheetMode());
  if (activeRef && activeRef !== el) {
    activeRef.classList.remove('active-ayah');
  }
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

  popover.style.display = isSheetMode() ? 'flex' : 'block';
  positionPopover(popover, el);
  if (moveFocus) {
    const closeBtn = popover.querySelector('.popover-close');
    if (closeBtn) {
      try { closeBtn.focus({ preventScroll: true }); } catch (_) { closeBtn.focus(); }
    }
  }

  const cache = await loadQuranText();
  if (activeRef !== el) return; // Stale-response guard

  // Citations past the end of the Surah are documented misprints in the
  // printed book (e.g. 77:78 on PDF page 25 / printed page 24)
  let alertMsg = '';
  if (maxA > 0 && from > maxA) {
    alertMsg = `<div class="popover-alert">⚠️ ${POPOVER_TEXT.erratum(s, from, maxA)}</div>`;
  }

  if (!cache) {
    popoverBody.innerHTML = alertMsg || `<div style="color: #b91c1c; font-size: 0.95rem;">${POPOVER_TEXT.needsServer}</div>`;
    positionPopover(popover, el);
    return;
  }

  const validAyahs = [];
  for (let a = from; a <= to; a++) {
    if (a > maxA && maxA > 0) continue;
    const text = cache[`${s}:${a}`] || '';
    if (text) validAyahs.push({ num: a, text });
  }

  const isSingle = validAyahs.length === 1;
  let contentHtml = validAyahs.map(item => `
    <div class="popover-ayah-item" data-ayah-key="${s}:${item.num}">
      <span class="popover-ayah-badge">﴿${item.num}﴾</span>
      ${item.text}
      ${!isSingle ? '<div class="popover-range-tags-slot"></div>' : ''}
    </div>
  `).join('');
  contentHtml += alertMsg;
  if (isSingle) {
    contentHtml += '<div class="popover-single-tags-slot"></div>';
  }

  popoverBody.innerHTML = contentHtml || `<div style="color: #64748b;">${POPOVER_TEXT.notFound}</div>`;
  positionPopover(popover, el);

  // Resolve and render related topic tags if the page provides a tag provider
  if (typeof POPOVER_TEXT.getAyahTags !== 'function' || validAyahs.length === 0) {
    return;
  }

  if (isSingle) {
    const aNum = validAyahs[0].num;
    const tagData = await POPOVER_TEXT.getAyahTags(s, aNum, el);
    if (activeRef !== el) return; // Stale-response guard
    if (tagData && Array.isArray(tagData.topics) && tagData.topics.length > 0) {
      const slot = popoverBody.querySelector('.popover-single-tags-slot');
      if (slot) {
        const heading = typeof POPOVER_TEXT.tagsHeading === 'function'
          ? POPOVER_TEXT.tagsHeading(tagData.topics.length)
          : `🏷️ (${tagData.topics.length})`;
        slot.innerHTML = `
          <div class="popover-tags-section">
            <div class="popover-tags-header">🏷️ ${escapePopoverHtml(heading)}</div>
            ${buildTagChipsHtml(tagData.topics, tagData.currentTid, SINGLE_VISIBLE_TAGS, false)}
            ${buildStatsFooterHtml(s, aNum)}
          </div>
        `;
        positionPopover(popover, el);
      }
    }
  } else {
    const tagResults = await Promise.all(
      validAyahs.map(item => POPOVER_TEXT.getAyahTags(s, item.num, el))
    );
    if (activeRef !== el) return; // Stale-response guard

    let renderedAny = false;
    validAyahs.forEach((item, idx) => {
      const tagData = tagResults[idx];
      if (!tagData || !Array.isArray(tagData.topics) || tagData.topics.length === 0) return;
      const itemEl = popoverBody.querySelector(`.popover-ayah-item[data-ayah-key="${s}:${item.num}"] .popover-range-tags-slot`);
      if (!itemEl) return;
      renderedAny = true;
      itemEl.innerHTML = `
        <div class="popover-tags-section popover-tags-inline">
          ${buildTagChipsHtml(tagData.topics, tagData.currentTid, RANGE_VISIBLE_TAGS, true)}
        </div>
      `;
    });
    if (renderedAny) {
      const footerHtml = buildStatsFooterHtml(s, validAyahs[0].num);
      if (footerHtml) popoverBody.insertAdjacentHTML('beforeend', footerHtml);
      positionPopover(popover, el);
    }
  }
}

// One set of delegated listeners serves every .a-ref on the page,
// including references rendered later (explorer & stats results).
document.addEventListener('mouseover', (e) => {
  if (isTouchHoverDisabled()) return;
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
  // Handle "+N more" tag expansion inside the popover
  const moreBtn = e.target.closest && e.target.closest('.popover-tag-more');
  if (moreBtn) {
    e.stopPropagation();
    const list = moreBtn.closest('.popover-tags-list');
    if (list) {
      list.querySelectorAll('.popover-tag-hidden').forEach(chip => chip.classList.remove('popover-tag-hidden'));
      moreBtn.remove();
      const popover = document.getElementById('ayahPopover');
      if (popover && activeRef) positionPopover(popover, activeRef);
    }
    return;
  }

  // Handle in-place topic tag navigation (when page supplies POPOVER_TEXT.onTagClick)
  const tagBtn = e.target.closest && e.target.closest('button.popover-tag-chip[data-tag-tid]');
  if (tagBtn && typeof POPOVER_TEXT.onTagClick === 'function') {
    e.stopPropagation();
    const tid = Number(tagBtn.getAttribute('data-tag-tid'));
    const page = Number(tagBtn.getAttribute('data-tag-page')) || null;
    hidePopover();
    POPOVER_TEXT.onTagClick({ id: tid, page });
    return;
  }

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
// Tab stays trapped in bottom-sheet mode, Escape closes and returns focus.
document.addEventListener('keydown', (e) => {
  const ref = e.target.closest && e.target.closest('.a-ref');
  if (ref && (e.key === 'Enter' || e.key === ' ')) {
    e.preventDefault();
    clearTimeout(hoverTimeout);
    showAyahPopover(ref, { focus: true });
    return;
  }
  if (e.key === 'Escape' && activeRef) {
    hidePopover(true);
    return;
  }
  if (e.key === 'Tab') {
    const popover = document.getElementById('ayahPopover');
    if (popover && popover.classList.contains('is-sheet') && popover.style.display !== 'none') {
      const focusables = Array.from(popover.querySelectorAll(
        'button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])'
      )).filter(n => n.offsetParent !== null);
      if (focusables.length) {
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    }
  }
});

window.addEventListener('resize', () => {
  const popover = document.getElementById('ayahPopover');
  if (popover && activeRef && popover.style.display !== 'none') {
    positionPopover(popover, activeRef);
  }
});
