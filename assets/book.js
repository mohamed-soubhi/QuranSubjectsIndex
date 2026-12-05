// Book replica navigation and in-page search for book.html (Arabic) and
// book_en.html (English). The pages and their pageSelect options are generated
// by export_book_data.py; Ayah popovers come from assets/ayah-popover.js.

let isSingleMode = false;
let currentIdx = 0;
const sections = Array.from(document.querySelectorAll('section[data-page]'));
const pageSelect = document.getElementById('pageSelect');

// Make the generated ayah references keyboard-focusable buttons
document.querySelectorAll('section[data-page] .a-ref').forEach(el => {
  el.tabIndex = 0;
  el.setAttribute('role', 'button');
});

function jumpToSelectedPage() {
  const pageNum = pageSelect.value;
  const targetSec = document.querySelector(`section[data-page="${pageNum}"]`);
  if (targetSec) {
    if (isSingleMode) {
      sections.forEach(s => s.classList.remove('active-single'));
      targetSec.classList.add('active-single');
      currentIdx = sections.indexOf(targetSec);
    } else {
      targetSec.scrollIntoView({ behavior: 'smooth', block: 'start' });
      targetSec.classList.add('highlight-page');
      setTimeout(() => targetSec.classList.remove('highlight-page'), 1500);
      currentIdx = sections.indexOf(targetSec);
    }
  }
}

function prevPage() {
  if (currentIdx > 0) {
    currentIdx--;
    updateActivePage();
  }
}

function nextPage() {
  if (currentIdx < sections.length - 1) {
    currentIdx++;
    updateActivePage();
  }
}

function updateActivePage() {
  const sec = sections[currentIdx];
  const pageNum = sec.getAttribute('data-page');
  pageSelect.value = pageNum;
  jumpToSelectedPage();
}

function toggleViewMode(singleLabel, allLabel) {
  isSingleMode = !isSingleMode;
  const body = document.body;
  const modeBtn = document.getElementById('modeBtn');
  if (isSingleMode) {
    body.classList.add('single-page-mode');
    modeBtn.innerText = allLabel;
    sections.forEach((s, idx) => {
      if (idx === currentIdx) s.classList.add('active-single');
      else s.classList.remove('active-single');
    });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  } else {
    body.classList.remove('single-page-mode');
    modeBtn.innerText = singleLabel;
    sections.forEach(s => s.classList.remove('active-single'));
    sections[currentIdx].scrollIntoView({ behavior: 'smooth' });
  }
}

let searchMatches = [];
let currentMatchIdx = -1;

function normalizeText(str) {
  if (!str) return '';
  return str
    .replace(/[\u064B-\u065F\u0670]/g, '')
    .replace(/[أإآٱ]/g, 'ا')
    .replace(/ة/g, 'ه')
    .replace(/ى/g, 'ي')
    .replace(/[:،,()؛;?!«»"'\.]/g, ' ')
    .replace(/[\s\-_ـ]+/g, ' ')
    .trim()
    .toLowerCase();
}

function clearSearch() {
  const input = document.getElementById('filterInput');
  if (input) input.value = '';
  const counter = document.getElementById('searchCounter');
  if (counter) counter.innerText = '';
  clearSearchHighlights();
  searchMatches = [];
  currentMatchIdx = -1;
}

function clearSearchHighlights() {
  searchMatches.forEach(el => el.classList.remove('search-hit', 'search-hit-active'));
}

// Search index over the ~22k searchable elements (textContent avoids the forced
// layout that innerText would trigger). It is built in small slices while the
// browser is idle after load, so the first search is instant without freezing
// the page; a search that comes earlier finishes the remaining slices itself.
const SEARCHABLE = 'section[data-page] h3, section[data-page] .sub, section[data-page] .section, section[data-page] .title, section[data-page] .c-badge, section[data-page] .s, section[data-page] .a-ref, section[data-page] .l';
let searchIndex = null;      // complete index, once built
let indexEls = null;         // elements still being indexed
let partialIndex = [];

function indexElement(el) {
  const rawText = el.textContent || '';
  const rawTitle = el.getAttribute('title') || '';
  return { el, rawText, rawTitle, normText: normalizeText(rawText), normTitle: normalizeText(rawTitle) };
}

// Indexes elements until `hasTime()` says stop; returns true when done.
function buildSearchIndexSlice(hasTime) {
  if (searchIndex) return true;
  if (!indexEls) indexEls = document.querySelectorAll(SEARCHABLE);
  while (partialIndex.length < indexEls.length) {
    partialIndex.push(indexElement(indexEls[partialIndex.length]));
    if (partialIndex.length % 20 === 0 && !hasTime()) return false;
  }
  searchIndex = partialIndex;
  indexEls = null;
  return true;
}

function getSearchIndex() {
  buildSearchIndexSlice(() => true);
  return searchIndex;
}

function buildSearchIndexWhenIdle() {
  const idle = window.requestIdleCallback ||
    (cb => setTimeout(() => { const end = performance.now() + 12; cb({ timeRemaining: () => end - performance.now() }); }, 50));
  // Each slice stops after ~10ms so the page stays responsive even on slow phones
  idle(function step(deadline) {
    const sliceEnd = performance.now() + 10;
    if (!buildSearchIndexSlice(() => deadline.timeRemaining() > 4 && performance.now() < sliceEnd)) idle(step);
  });
}

if (document.readyState === 'complete') buildSearchIndexWhenIdle();
else window.addEventListener('load', buildSearchIndexWhenIdle);

let filterDebounce = null;
function scheduleFilterInBook() {
  clearTimeout(filterDebounce);
  filterDebounce = setTimeout(() => filterInBook(), 200);
}

function filterInBook(targetPage = null) {
  const input = document.getElementById('filterInput');
  const counter = document.getElementById('searchCounter');
  const rawQuery = input ? input.value : '';
  const query = normalizeText(rawQuery);

  clearSearchHighlights();
  searchMatches = [];
  currentMatchIdx = -1;

  if (!query) {
    if (counter) counter.innerText = '';
    return;
  }

  // Check for Regex search
  let regexObj = null;
  if ((rawQuery.startsWith('/') && rawQuery.lastIndexOf('/') > 0) || rawQuery.startsWith('^') || rawQuery.includes('|') || rawQuery.includes('.*')) {
    try {
      let pattern = rawQuery;
      let flags = 'i';
      if (pattern.startsWith('/') && pattern.lastIndexOf('/') > 0) {
        const lastSlash = pattern.lastIndexOf('/');
        flags = pattern.slice(lastSlash + 1) || 'i';
        pattern = pattern.slice(1, lastSlash);
      }
      regexObj = new RegExp(pattern, flags);
    } catch (e) {}
  }

  // A single non-regex character matches ~20k elements; wait for a real query
  if (!regexObj && query.length < 2) {
    if (counter) counter.innerText = '';
    return;
  }

  getSearchIndex().forEach(({ el, rawText, rawTitle, normText, normTitle }) => {
    let isMatch = false;
    if (regexObj) {
      isMatch = regexObj.test(rawText) || regexObj.test(normText) || regexObj.test(rawTitle) || regexObj.test(normTitle);
    } else {
      isMatch = normText.includes(query) || normTitle.includes(query);
    }

    if (isMatch) searchMatches.push(el);
  });
  searchMatches.forEach(el => el.classList.add('search-hit'));

  if (searchMatches.length > 0) {
    let chosenIdx = 0;
    const pageToPrioritize = targetPage || (pageSelect ? pageSelect.value : null);

    if (pageToPrioritize) {
      // 1. Look for a heading match (h3, .sub, .title, .section) inside that target page
      const headingMatchIdx = searchMatches.findIndex(el => {
        const sec = el.closest('section[data-page]');
        if (!sec || sec.getAttribute('data-page') !== String(pageToPrioritize)) return false;
        return el.matches('h3, .sub, .title, .section, .l');
      });

      if (headingMatchIdx !== -1) {
        chosenIdx = headingMatchIdx;
      } else {
        // 2. Look for any match inside that target page
        const pageMatchIdx = searchMatches.findIndex(el => {
          const sec = el.closest('section[data-page]');
          return sec && sec.getAttribute('data-page') === String(pageToPrioritize);
        });
        if (pageMatchIdx !== -1) {
          chosenIdx = pageMatchIdx;
        } else if (targetPage) {
          // Target page was specifically requested from URL, but has no matches on this page:
          // Keep the user on their requested page and do not jump away to match 0 on another page!
          currentMatchIdx = -1;
          if (counter) {
            counter.innerText = (document.documentElement.lang === 'ar') 
              ? `${searchMatches.length} في صفحات أخرى` 
              : `${searchMatches.length} on other pages`;
          }
          return;
        }
      }
    }

    currentMatchIdx = chosenIdx;
    updateMatchHighlight(true);
  } else {
    if (counter) counter.innerText = (document.documentElement.lang === 'ar') ? 'لا نتائج' : 'No results';
  }
}

function updateMatchHighlight(shouldScroll) {
  const counter = document.getElementById('searchCounter');
  document.querySelectorAll('.search-hit-active').forEach(el => {
    el.classList.remove('search-hit-active');
  });

  if (currentMatchIdx >= 0 && currentMatchIdx < searchMatches.length) {
    const activeEl = searchMatches[currentMatchIdx];
    activeEl.classList.add('search-hit-active');

    if (counter) {
      counter.innerText = `${currentMatchIdx + 1} / ${searchMatches.length}`;
    }

    if (shouldScroll) {
      const sec = activeEl.closest('section[data-page]');
      if (sec) {
        const pageNum = sec.getAttribute('data-page');
        if (isSingleMode) {
          sections.forEach(s => s.classList.remove('active-single'));
          sec.classList.add('active-single');
          pageSelect.value = pageNum;
          currentIdx = sections.indexOf(sec);
        } else {
          pageSelect.value = pageNum;
          currentIdx = sections.indexOf(sec);
        }
      }
      activeEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  } else if (counter) {
    counter.innerText = '';
  }
}

function nextMatch() {
  if (searchMatches.length === 0) return;
  currentMatchIdx = (currentMatchIdx + 1) % searchMatches.length;
  updateMatchHighlight(true);
}

function prevMatch() {
  if (searchMatches.length === 0) return;
  currentMatchIdx = (currentMatchIdx - 1 + searchMatches.length) % searchMatches.length;
  updateMatchHighlight(true);
}

function handleSearchKey(e) {
  if (e.key === 'Enter') {
    e.preventDefault();
    if (e.shiftKey) {
      prevMatch();
    } else {
      nextMatch();
    }
  } else if (e.key === 'Escape') {
    clearSearch();
  }
}

const mobileToggle = document.getElementById('navMobileToggle');
const centerMenu = document.getElementById('navCenterMenu');
mobileToggle?.addEventListener('click', () => {
  const isOpen = centerMenu.classList.toggle('open');
  mobileToggle.setAttribute('aria-expanded', isOpen);
  mobileToggle.textContent = isOpen ? '✕' : '☰';
});

// Assign id="page-X" to all sections for native anchor navigation
sections.forEach(sec => {
  const p = sec.getAttribute('data-page');
  if (p && !sec.id) sec.id = `page-${p}`;
});

// Cache ordered [data-tid] headings for O(log n) / fast reverse lookup
const tidHeadings = Array.from(document.querySelectorAll('section[data-page] [data-tid]'));

function findEnclosingTopicId(refEl) {
  if (!refEl) return null;
  // Fast path: check immediate parent container for a direct heading child
  const parentDiv = refEl.closest('div');
  if (parentDiv) {
    const direct = parentDiv.querySelector(':scope > [data-tid]');
    if (direct) return Number(direct.getAttribute('data-tid'));
  }
  // General path (handles continuation blocks across page boundaries):
  // find the last [data-tid] heading preceding refEl in document order.
  let lo = 0;
  let hi = tidHeadings.length - 1;
  let ans = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    const rel = tidHeadings[mid].compareDocumentPosition(refEl);
    if (rel & Node.DOCUMENT_POSITION_FOLLOWING) {
      ans = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  return ans >= 0 ? Number(tidHeadings[ans].getAttribute('data-tid')) : null;
}

let activeTidEl = null;
function goToTopicById(tid, pageNum, updateHistory = true) {
  const targetHeading = document.querySelector(`section[data-page] [data-tid="${tid}"]`);
  const targetSec = targetHeading
    ? targetHeading.closest('section[data-page]')
    : (pageNum ? document.querySelector(`section[data-page="${pageNum}"]`) : null);

  if (activeTidEl) {
    activeTidEl.classList.remove('topic-tid-active');
    activeTidEl = null;
  }

  if (targetSec) {
    const resolvedPage = targetSec.getAttribute('data-page');
    if (pageSelect) pageSelect.value = resolvedPage;
    currentIdx = sections.indexOf(targetSec);
    if (isSingleMode) {
      sections.forEach(s => s.classList.remove('active-single'));
      targetSec.classList.add('active-single');
    }
    if (updateHistory && window.history && typeof window.history.replaceState === 'function') {
      const nextUrl = `${window.location.pathname}?page=${resolvedPage}&tid=${tid}#page-${resolvedPage}`;
      window.history.replaceState(null, '', nextUrl);
    }
  }

  if (targetHeading) {
    activeTidEl = targetHeading;
    targetHeading.classList.add('topic-tid-active');
    targetHeading.scrollIntoView({ behavior: 'smooth', block: 'center' });
    return true;
  }
  if (targetSec) {
    targetSec.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return true;
  }
  return false;
}

// Lazy stats provider for book.html / book_en.html popovers
function getBookAyahTags(surah, ayah, refEl) {
  if (typeof loadAyahStats !== 'function') return Promise.resolve(null);
  return loadAyahStats().then(stats => {
    if (!stats || !stats.ayahs || !stats.topics) return null;
    const rec = stats.ayahs[`${surah}:${ayah}`];
    if (!rec || !Array.isArray(rec.t) || rec.t.length === 0) return null;
    const topics = rec.t
      .map(id => stats.topics[String(id)])
      .filter(Boolean);
    return {
      topics,
      currentTid: findEnclosingTopicId(refEl),
    };
  });
}

// Auto-navigate to page, topic ID, or search query from URL
// (e.g., book.html?page=15&tid=301#page-15 or book.html?page=15&q=الصلاة#page-15)
function initPageFromUrl() {
  const urlParams = new URLSearchParams(window.location.search);
  let pageParam = urlParams.get('page');
  const tidParam = urlParams.get('tid');

  // Also check URL hash e.g. #page-5 or #5
  if (!pageParam && window.location.hash) {
    const hashMatch = window.location.hash.match(/page-(\d+)|\b(\d+)\b/);
    if (hashMatch) {
      pageParam = hashMatch[1] || hashMatch[2];
    }
  }

  const queryParam = urlParams.get('q') || urlParams.get('topic') || urlParams.get('search');

  if (tidParam && /^\d+$/.test(tidParam)) {
    if (goToTopicById(Number(tidParam), pageParam, false)) {
      return;
    }
  }

  if (pageParam) {
    const targetSec = document.querySelector(`section[data-page="${pageParam}"], #page-${pageParam}`);
    if (targetSec) {
      if (pageSelect) pageSelect.value = pageParam;
      currentIdx = sections.indexOf(targetSec);
      if (isSingleMode) {
        sections.forEach(s => s.classList.remove('active-single'));
        targetSec.classList.add('active-single');
      } else {
        targetSec.scrollIntoView({ behavior: 'smooth', block: 'start' });
        targetSec.classList.add('highlight-page');
        setTimeout(() => targetSec.classList.remove('highlight-page'), 2500);
      }
    }
  }

  if (queryParam) {
    const filterInput = document.getElementById('filterInput');
    if (filterInput) {
      filterInput.value = queryParam;
      // Prioritize matches on the target page so search doesn't jump to citations on earlier pages
      setTimeout(() => filterInBook(pageParam), 150);
    }
  }
}

function initMobileBookExperience() {
  const isEn = document.documentElement.lang === 'en';

  // Single-page mode by default on phones (<=600px) (#9)
  if (window.innerWidth <= 600 && !isSingleMode && sections.length) {
    isSingleMode = true;
    document.body.classList.add('single-page-mode');
    sections.forEach((s, idx) => s.classList.toggle('active-single', idx === currentIdx));
    const modeBtn = document.getElementById('modeBtn');
    if (modeBtn) {
      modeBtn.innerText = isEn ? '📜 Continuous Scroll View' : '📜 عرض متتابع لجميع الصفحات';
    }
  }

  // Inject fixed 4-button mobile bottom bar (Pages, Search, Explorer, More) (#4)
  if (!document.querySelector('.mobile-book-bar')) {
    const bar = document.createElement('nav');
    bar.className = 'mobile-book-bar';
    bar.setAttribute('aria-label', isEn ? 'Quick mobile book actions' : 'اختصارات تصفح الكتاب');
    const explorerHref = isEn ? 'index_en.html#interactive-explorer' : 'index.html#interactive-explorer';
    bar.innerHTML = isEn
      ? `<button type="button" class="mobile-book-bar-btn" data-mbb="pages"><span class="mbb-ico">📄</span><span>Pages</span></button>
         <button type="button" class="mobile-book-bar-btn" data-mbb="search"><span class="mbb-ico">🔍</span><span>Search</span></button>
         <a class="mobile-book-bar-btn" href="${explorerHref}"><span class="mbb-ico">🧭</span><span>Explorer</span></a>
         <button type="button" class="mobile-book-bar-btn" data-mbb="more"><span class="mbb-ico">☰</span><span>More</span></button>`
      : `<button type="button" class="mobile-book-bar-btn" data-mbb="pages"><span class="mbb-ico">📄</span><span>الصفحات</span></button>
         <button type="button" class="mobile-book-bar-btn" data-mbb="search"><span class="mbb-ico">🔍</span><span>بحث</span></button>
         <a class="mobile-book-bar-btn" href="${explorerHref}"><span class="mbb-ico">🧭</span><span>المستعرض</span></a>
         <button type="button" class="mobile-book-bar-btn" data-mbb="more"><span class="mbb-ico">☰</span><span>المزيد</span></button>`;
    bar.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-mbb]');
      if (!btn) return;
      const act = btn.getAttribute('data-mbb');
      if (act === 'pages') {
        toggleViewMode(
          isEn ? '📖 Single Page View' : '📖 عرض صفحة مفردة',
          isEn ? '📜 Continuous Scroll View' : '📜 عرض متتابع لجميع الصفحات'
        );
        btn.classList.toggle('active', !isSingleMode);
      } else if (act === 'search') {
        const sub = document.querySelector('.book-subnav');
        if (sub) {
          const open = sub.classList.toggle('mobile-search-open');
          btn.classList.toggle('active', open);
          if (open) {
            const inp = document.getElementById('filterInput');
            if (inp) inp.focus();
          }
        }
      } else if (act === 'more') {
        const toggle = document.getElementById('navMobileToggle');
        if (toggle) toggle.click();
      }
    });
    document.body.appendChild(bar);
  }
}

function bootBookPage() {
  initMobileBookExperience();
  initPageFromUrl();
}

if (document.readyState === 'loading') {
  window.addEventListener('DOMContentLoaded', bootBookPage);
} else {
  bootBookPage();
}
window.addEventListener('hashchange', initPageFromUrl);
