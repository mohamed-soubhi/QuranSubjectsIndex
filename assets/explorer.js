// Multi-Book Topic Explorer for index.html (Arabic) and index_en.html (English).
//
// Searches Book 1 (فهرس مواضيع القرآن الكريم) and Book 2 (معجم مواضيع القرآن الكريم)
// together by default, with book filter chips (All / Fahras / Mujam) and per-book counts.
// Book 1 loads first for immediate paint; Book 2 loads right after first paint.
//
// Needs assets/quran-meta.js, assets/topic-labels.js, assets/ayah-popover.js,
// and an inline EXPLORER_TEXT config object defined before this script loads.

let book1Topics = [];
let book2Topics = [];
let allTopics = [];
let explorerTagIndex = null;
let currentFilter = 'all';
let currentBookFilter = 'all';

const BOOK2_KIND_TO_LEVEL = {
  bab: 'major_topic',
  fasl: 'section',
  section: 'section',
  number: 'topic',
  letter: 'subtopic',
  sub: 'subtopic',
  other: 'subtopic',
};

function getExplorerAyahTags(surah, ayah, refEl) {
  if (!explorerTagIndex) return Promise.resolve(null);
  const tids = explorerTagIndex.ayahs[`${surah}:${ayah}`];
  if (!Array.isArray(tids) || tids.length === 0) return Promise.resolve(null);
  let topics = tids.map(id => explorerTagIndex.topics[String(id)]).filter(Boolean);
  if (currentBookFilter !== 'all') {
    const scoped = topics.filter(t => t.book_id === currentBookFilter);
    if (scoped.length > 0) topics = scoped;
  }
  const card = refEl && refEl.closest ? refEl.closest('.topic-card[data-tid]') : null;
  const currentTid = card ? card.getAttribute('data-tid') : null;
  return Promise.resolve({ topics, currentTid });
}

// Scroll and Focus Handler for Orange Action buttons
function focusInteractiveExplorer(e) {
  if (e) e.preventDefault();
  const explorer = document.getElementById('interactive-explorer');
  const searchInput = document.getElementById('topicSearch');
  const wrapper = document.getElementById('searchBoxWrapper');

  if (explorer) {
    explorer.scrollIntoView({ behavior: 'smooth' });
  }

  setTimeout(() => {
    if (searchInput) {
      searchInput.focus({ preventScroll: true });
    }
    if (wrapper) {
      wrapper.classList.remove('search-glow');
      void wrapper.offsetWidth;
      wrapper.classList.add('search-glow');
    }
  }, 350);
}

document.getElementById('navCtaExplorer')?.addEventListener('click', focusInteractiveExplorer);
document.getElementById('heroCtaExplorer')?.addEventListener('click', focusInteractiveExplorer);

// Responsive Mobile Menu Toggle
const mobileToggle = document.getElementById('navMobileToggle');
const centerMenu = document.getElementById('navCenterMenu');
mobileToggle?.addEventListener('click', () => {
  const isOpen = centerMenu.classList.toggle('open');
  mobileToggle.setAttribute('aria-expanded', isOpen);
  mobileToggle.textContent = isOpen ? '✕' : '☰';
});

document.querySelectorAll('.nav-center-menu .nav-link').forEach(link => {
  link.addEventListener('click', () => {
    if (centerMenu?.classList.contains('open')) {
      centerMenu.classList.remove('open');
      mobileToggle.setAttribute('aria-expanded', 'false');
      mobileToggle.textContent = '☰';
    }
  });
});

// Nav Active Link Scroll Sync via IntersectionObserver
const navSections = [
  { id: 'interactive-explorer', link: document.querySelector('.nav-center-menu a[href="#interactive-explorer"]') },
  { id: 'data-docs-section', link: document.querySelector('.nav-center-menu a[href="#data-docs-section"]') },
  { id: 'about-section', link: document.querySelector('.nav-center-menu a[href="#about-section"]') }
];

const sectionObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      navSections.forEach(item => {
        if (item.link) {
          const matches = item.id === entry.target.id;
          item.link.classList.toggle('active', matches);
          if (matches) {
            item.link.setAttribute('aria-current', 'page');
          } else {
            item.link.removeAttribute('aria-current');
          }
        }
      });
    }
  });
}, { root: null, rootMargin: '-20% 0px -70% 0px', threshold: 0 });

navSections.forEach(item => {
  const el = document.getElementById(item.id);
  if (el) sectionObserver.observe(el);
});

// Keyboard shortcut '/' to jump to search bar
document.addEventListener('keydown', (e) => {
  if (e.key === '/' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName)) {
    e.preventDefault();
    focusInteractiveExplorer();
  }
});

// Clear Search & Regex Toggle Controls
const searchInput = document.getElementById('topicSearch');
const clearBtn = document.getElementById('searchClearBtn');
const regexBtn = document.getElementById('regexToggleBtn');
const searchHintBox = document.getElementById('searchHintBox');
let isRegexMode = false;

regexBtn.addEventListener('click', () => {
  isRegexMode = !isRegexMode;
  regexBtn.classList.toggle('active', isRegexMode);
  searchHintBox.classList.toggle('active-regex', isRegexMode);
  searchInput.placeholder = isRegexMode ? EXPLORER_TEXT.placeholderRegex : EXPLORER_TEXT.placeholder;
  applyFilters();
  searchInput.focus();
});

let searchDebounce = null;
searchInput.addEventListener('input', () => {
  clearBtn.style.display = searchInput.value.trim() ? 'flex' : 'none';
  syncActiveChips();
  clearTimeout(searchDebounce);
  searchDebounce = setTimeout(applyFilters, 150);
});

clearBtn.addEventListener('click', () => {
  resetSearch();
});

function syncActiveChips() {
  const val = searchInput.value.trim();
  document.querySelectorAll('.search-chip').forEach(chip => {
    chip.classList.toggle('active-chip', chip.dataset.query === val);
  });
}

document.querySelectorAll('.search-chip').forEach(chip => {
  chip.addEventListener('click', () => {
    const query = chip.dataset.query;
    if (searchInput.value === query) {
      searchInput.value = '';
      chip.classList.remove('active-chip');
      clearBtn.style.display = 'none';
    } else {
      searchInput.value = query;
      document.querySelectorAll('.search-chip').forEach(c => c.classList.remove('active-chip'));
      chip.classList.add('active-chip');
      clearBtn.style.display = 'flex';
    }
    applyFilters();
    focusInteractiveExplorer();
  });
});

document.querySelectorAll('.regex-chip').forEach(chip => {
  chip.addEventListener('click', () => {
    const pattern = chip.dataset.regex;
    isRegexMode = true;
    regexBtn.classList.add('active');
    searchHintBox.classList.add('active-regex');
    searchInput.placeholder = EXPLORER_TEXT.placeholderRegex;
    searchInput.value = pattern;
    clearBtn.style.display = 'flex';
    document.querySelectorAll('.search-chip').forEach(c => c.classList.remove('active-chip'));
    applyFilters();
    focusInteractiveExplorer();
  });
});

function resetSearch() {
  searchInput.value = '';
  clearBtn.style.display = 'none';
  document.querySelectorAll('.search-chip').forEach(c => c.classList.remove('active-chip'));
  document.querySelectorAll('.filter-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.filter === 'all');
  });
  document.querySelectorAll('.book-filter-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.book === 'all');
  });
  currentFilter = 'all';
  currentBookFilter = 'all';
  applyFilters();
  searchInput.focus();
}

function normalizeBook2Topics(rawTopics) {
  return (rawTopics || []).map(item => {
    const path = Array.isArray(item.path) ? item.path : [];
    const parentMajor = path[0] || '';
    const parentSection = path.length >= 2 ? path[1] : '';

    // Group consecutive valid refs by Surah into Book 1's references[] shape
    const references = [];
    let currentGroup = null;
    const refs = Array.isArray(item.refs) ? item.refs : [];
    for (let i = 0; i < refs.length; i++) {
      const r = refs[i];
      const sNum = Number(r.surah_number);
      if (!sNum || sNum < 1 || sNum > 114) continue;
      if (!currentGroup || currentGroup.surah_number !== sNum) {
        currentGroup = { surah_number: sNum, ayahs: [] };
        references.push(currentGroup);
      }
      const aFrom = Number(r.ayah_from);
      const aTo = Number(r.ayah_to);
      currentGroup.ayahs.push(aTo > aFrom ? [aFrom, aTo] : aFrom);
    }

    const mappedLevel = BOOK2_KIND_TO_LEVEL[item.kind] || 'subtopic';
    return {
      book: 'book_2',
      _tid: `b2:${item.id}`,
      source_id: String(item.id),
      title: (item.title || '').trim(),
      level: mappedLevel,
      rawKind: item.kind || 'sub',
      page_number: item.page,
      column: item.column || 'right',
      parentMajor,
      parentSection,
      references,
      _titleNorm: normalizeArabic(item.title || ''),
      _secNorm: normalizeArabic(parentSection),
      _majorNorm: normalizeArabic(parentMajor),
    };
  });
}

function buildCombinedTagIndex(b1Topics, b2Topics) {
  if (typeof TopicLabels === 'undefined' || typeof SURAH_MAX_AYAHS === 'undefined') return null;

  const combinedTopics = {};
  const combinedAyahs = {};

  // 1. Index Book 1 via TopicLabels for exact parity
  const b1Idx = TopicLabels.buildAyahTagIndex(b1Topics, SURAH_MAX_AYAHS);
  Object.keys(b1Idx.topics).forEach(tid => {
    const ck = `b1:${tid}`;
    const t = Object.assign({}, b1Idx.topics[tid], {
      id: ck,
      book_id: 'book_1',
      source_id: b1Idx.topics[tid].id,
    });
    combinedTopics[ck] = t;
  });
  Object.keys(b1Idx.ayahs).forEach(ayahKey => {
    combinedAyahs[ayahKey] = b1Idx.ayahs[ayahKey].map(tid => `b1:${tid}`);
  });

  // 2. Append Book 2 topics into the same Ayah -> topic tag map
  (b2Topics || []).forEach(item => {
    const ck = item._tid;
    const context = item.parentSection && item.parentSection !== item.title
      ? item.parentSection
      : (item.parentMajor && item.parentMajor !== item.title ? item.parentMajor : '');
    const label = context ? `${context} › ${item.title}` : item.title;
    let citedAny = false;
    const seenKeys = new Set();

    (item.references || []).forEach(ref => {
      const sNum = Number(ref.surah_number);
      const maxA = SURAH_MAX_AYAHS[sNum] || 0;
      (ref.ayahs || []).forEach(spec => {
        const fromA = Array.isArray(spec) ? Number(spec[0]) : Number(spec);
        const toA = Array.isArray(spec) ? Number(spec[1]) : Number(spec);
        for (let a = fromA; a <= toA; a++) {
          if (a < 1 || (maxA > 0 && a > maxA)) continue;
          const ayahKey = `${sNum}:${a}`;
          if (seenKeys.has(ayahKey)) continue;
          seenKeys.add(ayahKey);
          citedAny = true;
          if (!combinedAyahs[ayahKey]) combinedAyahs[ayahKey] = [];
          combinedAyahs[ayahKey].push(ck);
        }
      });
    });

    if (citedAny) {
      combinedTopics[ck] = {
        id: ck,
        book_id: 'book_2',
        source_id: item.source_id,
        title: item.title,
        display_title: item.title,
        level: item.level,
        page: item.page_number,
        major: item.parentMajor,
        section: item.parentSection,
        parent_topic: '',
        label,
      };
    }
  });

  return { topics: combinedTopics, ayahs: combinedAyahs };
}

function updateBookFilterCounts(allMatched) {
  let c1 = 0;
  let c2 = 0;
  for (let i = 0; i < allMatched.length; i++) {
    if (allMatched[i].book === 'book_2') c2++;
    else c1++;
  }
  const setCount = (id, n) => {
    const el = document.getElementById(id);
    if (el) el.textContent = `(${n})`;
  };
  setCount('bookCountAll', c1 + c2);
  setCount('bookCountB1', c1);
  setCount('bookCountB2', c2);
}

async function loadBook2Deferred() {
  try {
    const resp = await fetch('data/mujam_curated.json');
    if (!resp.ok) return;
    const mujamData = await resp.json();
    book2Topics = normalizeBook2Topics(mujamData.topics || []);
    allTopics = book1Topics.concat(book2Topics);
    explorerTagIndex = buildCombinedTagIndex(book1Topics, book2Topics);
    applyFilters();
  } catch (err) {
    console.warn('Could not load data/mujam_curated.json directly.', err);
  }
}

async function loadData() {
  try {
    const response = await fetch('data/quran_topics.json');
    const data = await response.json();
    book1Topics = data.topics || [];

    let currentMajor = '';
    let currentSection = '';
    book1Topics.forEach((t, idx) => {
      t.book = 'book_1';
      t._tid = `b1:${idx + 1}`;
      t.source_id = idx + 1;
      if (t.level === 'major_topic') {
        currentMajor = t.title;
        currentSection = '';
      } else if (t.level === 'section') {
        currentSection = t.title;
      }
      t.parentSection = currentSection;
      t.parentMajor = currentMajor;
      t._titleNorm = normalizeArabic(t.title);
      t._secNorm = normalizeArabic(t.parentSection || '');
      t._majorNorm = normalizeArabic(t.parentMajor || '');
    });

    allTopics = book1Topics.slice();
    explorerTagIndex = buildCombinedTagIndex(book1Topics, []);
    applyFilters();

    if (window.location.hash === '#interactive-explorer' || window.location.hash === '#explorer') {
      setTimeout(() => focusInteractiveExplorer(), 200);
    }

    // Load Book 2 right after first paint so initial landing stays instant
    requestAnimationFrame(() => setTimeout(loadBook2Deferred, 0));
  } catch (err) {
    console.warn('Could not load data/quran_topics.json directly.', err);
    document.getElementById('topicsContainer').innerHTML = EXPLORER_TEXT.loadFailedHtml;
  }
}

function escapeHtml(str) {
  if (!str) return '';
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

const FIRST_CARDS = 10;
const CARDS_PER_BATCH = 25;
let renderToken = 0;

function getTopicBookUrl(item) {
  const T = EXPLORER_TEXT;
  const page = item.page_number;
  if (item.book === 'book_2') {
    const mujamPage = T.mujamBookPage || 'mujam_book.html';
    const sid = encodeURIComponent(item.source_id || '');
    return `${mujamPage}?page=${encodeURIComponent(page)}&tid=${sid}#${sid}`;
  }
  return `${T.bookPage}?page=${encodeURIComponent(page)}&q=${encodeURIComponent(item.title)}#page-${encodeURIComponent(page)}`;
}

function renderTopics(topics) {
  const T = EXPLORER_TEXT;
  const token = ++renderToken;
  const container = document.getElementById('topicsContainer');
  const countEl = document.getElementById('resultsCount');
  const rawQuery = searchInput.value.trim();

  if (rawQuery) {
    if (isRegexMode || (rawQuery.startsWith('/') && rawQuery.lastIndexOf('/') > 0)) {
      countEl.innerHTML = T.countRegex(topics.length, `<code>${escapeHtml(rawQuery)}</code>`);
    } else {
      countEl.innerText = T.countQuery(topics.length, rawQuery);
    }
  } else {
    const totalScope = currentBookFilter === 'book_1'
      ? book1Topics.length
      : (currentBookFilter === 'book_2' ? book2Topics.length : allTopics.length);
    countEl.innerText = T.countAll(Math.min(topics.length, 150), totalScope);
  }

  if (topics.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-state-icon">🔍</div>
        <div class="empty-state-title">${T.emptyTitle}</div>
        <p class="empty-state-desc">${T.emptyDesc}</p>
        <button type="button" class="btn-reset-search" onclick="resetSearch()">🔄 ${T.resetSearch}</button>
      </div>
    `;
    return;
  }

  const displayItems = topics.slice(0, 150);

  const cards = displayItems.map(item => {
    let levelClass = 'topic-level-subtopic';
    if (item.level === 'major_topic') levelClass = 'topic-level-major';
    if (item.level === 'section') levelClass = 'topic-level-section';

    const isBook2 = item.book === 'book_2';
    const bookFlagLabel = isBook2
      ? (T.book2Badge || '📗 المعجم')
      : (T.book1Badge || '📘 الفهرس');
    const bookFlagClass = isBook2 ? 'book-flag book-flag-b2' : 'book-flag book-flag-b1';

    const refsHtml = (item.references || []).map(ref => {
      const ayahsElements = ref.ayahs.map(a => {
        const isRange = Array.isArray(a);
        const fromAyah = isRange ? a[0] : a;
        const toAyah = isRange ? a[1] : a;
        const label = isRange ? `${a[0]}-${a[1]}` : a;
        return `<span class="a-ref" tabindex="0" role="button" data-s="${ref.surah_number}" data-from="${fromAyah}" data-to="${toAyah}" title="${T.refTitle}">${label}</span>`;
      }).join(T.listSeparator);

      return `
        <div class="ref-badge">
          <span class="ref-surah">${T.refSurah(ref.surah_number)}:</span>
          <span class="ref-ayahs">${ayahsElements}</span>
        </div>
      `;
    }).join('');

    const page = item.page_number;
    const colText = item.column === 'right' ? T.rightColumn : T.leftColumn;
    const parentInfo = item.parentSection && (item.level === 'subtopic' || item.level === 'topic')
      ? ` &bull; ${T.sectionLabel}: <strong>${escapeHtml(item.parentSection)}</strong>`
      : '';
    const matchBadge = item._matchReason
      ? `<span style="display:inline-block; ${T.badgeMargin}:8px; font-size:0.75rem; color:#b45309; background:#fef3c7; border:1px solid #fcd34d; padding:1px 6px; border-radius:4px;">${item._matchReason}</span>`
      : '';
    const bookUrl = getTopicBookUrl(item);

    return `
      <div class="topic-card${isBook2 ? ' topic-card-b2' : ''}" data-tid="${escapeHtml(item._tid)}" data-book="${item.book}">
        <div class="topic-header">
          <div class="topic-title">
            <a href="${bookUrl}" target="_blank" rel="noopener" class="topic-title-link" title="${T.titleLinkTitle(page)}">
              ${escapeHtml(item.title)}
            </a>
            ${matchBadge}
          </div>
          <div class="topic-header-actions">
            <span class="${bookFlagClass}">${escapeHtml(bookFlagLabel)}</span>
            <span class="topic-level-badge ${levelClass}">${T.levels[item.level] || item.level}</span>
            <a href="${bookUrl}" target="_blank" rel="noopener" class="topic-book-btn" title="${T.bookBtnTitle(page)}">
              📖 ${T.pageLabel} ${page} ↗
            </a>
          </div>
        </div>
        ${refsHtml ? `<div class="references-container">${refsHtml}</div>` : ''}
        <div class="page-tag">
          <a href="${bookUrl}" target="_blank" rel="noopener" class="book-page-link" title="${T.bookLinkTitle(page)}">
            📖 ${T.bookPageLabel}: <strong>${page}</strong> (${colText}) ↗
          </a>
          ${parentInfo ? `<span>${parentInfo}</span>` : ''}
        </div>
      </div>
    `;
  });

  container.innerHTML = cards.slice(0, FIRST_CARDS).join('');
  let next = FIRST_CARDS;
  const appendBatch = () => {
    if (token !== renderToken || next >= cards.length) return;
    container.insertAdjacentHTML('beforeend', cards.slice(next, next + CARDS_PER_BATCH).join(''));
    next += CARDS_PER_BATCH;
    requestAnimationFrame(() => setTimeout(appendBatch, 0));
  };
  requestAnimationFrame(() => setTimeout(appendBatch, 0));
}

function normalizeArabic(str) {
  if (!str) return '';
  return str
    .replace(/[\u064B-\u065F\u0670]/g, '')
    .replace(/[أإآٱ]/g, 'ا')
    .replace(/ة/g, 'ه')
    .replace(/ى/g, 'ي')
    .trim()
    .toLowerCase();
}

function applyFilters() {
  const T = EXPLORER_TEXT;
  const latin = T.matchEnglishSurahNames;
  const rawQuery = searchInput.value.trim();
  const normQuery = normalizeArabic(rawQuery);
  const latinQuery = rawQuery.toLowerCase();
  const countEl = document.getElementById('resultsCount');

  if (!rawQuery) {
    const levelMatched = allTopics.filter(t => currentFilter === 'all' || t.level === currentFilter);
    levelMatched.forEach(t => delete t._matchReason);
    updateBookFilterCounts(levelMatched);
    const scoped = currentBookFilter === 'all'
      ? levelMatched
      : levelMatched.filter(t => t.book === currentBookFilter);
    renderTopics(scoped);
    return;
  }

  const isExplicitRegex = rawQuery.startsWith('/') && rawQuery.lastIndexOf('/') > 0;
  const useRegex = isRegexMode || isExplicitRegex;
  let regexObj = null;

  if (useRegex) {
    try {
      let pattern = rawQuery;
      let flags = 'i';
      if (pattern.startsWith('/') && pattern.lastIndexOf('/') > 0) {
        const lastSlash = pattern.lastIndexOf('/');
        flags = pattern.slice(lastSlash + 1) || 'i';
        pattern = pattern.slice(1, lastSlash);
      }
      regexObj = new RegExp(pattern, flags);
    } catch (err) {
      if (countEl) {
        countEl.innerHTML = `<span style="color: #ea580c; font-weight: 700;">⚠️ ${T.invalidRegex}: ${escapeHtml(err.message)}</span>`;
      }
      return;
    }
  }

  const rank1 = [];
  const rank2 = [];
  const rank3 = [];

  if (regexObj) {
    allTopics.forEach(t => {
      delete t._matchReason;
      if (currentFilter !== 'all' && t.level !== currentFilter) return;

      const titleMatch = regexObj.test(t.title) || regexObj.test(t._titleNorm);
      const secMatch = (t.parentSection && (regexObj.test(t.parentSection) || regexObj.test(t._secNorm))) ||
                       (t.parentMajor && (regexObj.test(t.parentMajor) || regexObj.test(t._majorNorm)));

      if (titleMatch) {
        t._matchReason = T.regexTitleMatch;
        rank1.push(t);
      } else if (secMatch) {
        t._matchReason = T.regexSectionMatch;
        rank2.push(t);
      } else if (t.references) {
        let matchedSurah = 0;
        const matchSurah = t.references.some(r => {
          const sNameEn = SURAH_NAMES_EN[r.surah_number] || '';
          const sNameAr = SURAH_NAMES_AR[r.surah_number] || '';
          const sNumStr = r.surah_number.toString();
          if (regexObj.test(sNumStr) || (latin && regexObj.test(sNameEn)) || regexObj.test(sNameAr) || regexObj.test(normalizeArabic(sNameAr))) {
            matchedSurah = r.surah_number;
            return true;
          }
          return false;
        });
        if (matchSurah) {
          t._matchReason = T.citedRegex(T.surahName(matchedSurah));
          rank3.push(t);
        }
      }
    });

    const combined = rank1.concat(rank2, rank3);
    updateBookFilterCounts(combined);
    const scoped = currentBookFilter === 'all' ? combined : combined.filter(t => t.book === currentBookFilter);
    renderTopics(scoped);
    return;
  }

  const isSurahExplicit = normQuery.startsWith('سوره ') || normQuery.startsWith('سورة ') || (latin && latinQuery.startsWith('surah ')) || /^\d+$/.test(rawQuery);
  const cleanSurahQuery = normQuery.replace(/^سورة\s*|^سوره\s*/, '').trim();
  const cleanLatinSurah = latinQuery.replace(/^surah\s*/, '').trim();

  allTopics.forEach(t => {
    delete t._matchReason;
    if (currentFilter !== 'all' && t.level !== currentFilter) return;

    if (t._titleNorm.includes(normQuery)) {
      rank1.push(t);
    } else if (t._secNorm.includes(normQuery) || t._majorNorm.includes(normQuery)) {
      rank2.push(t);
    } else if (t.references) {
      let matchedSurah = 0;
      const matchSurah = t.references.some(r => {
        const sNumStr = r.surah_number.toString();
        if (sNumStr === rawQuery || sNumStr === cleanSurahQuery || (latin && sNumStr === cleanLatinSurah)) {
          matchedSurah = r.surah_number;
          return true;
        }
        const sNameArNorm = normalizeArabic(SURAH_NAMES_AR[r.surah_number] || '');
        const sNameEnNorm = (SURAH_NAMES_EN[r.surah_number] || '').toLowerCase();

        if (isSurahExplicit && (sNameArNorm.includes(cleanSurahQuery) || (latin && sNameEnNorm.includes(cleanLatinSurah)))) {
          matchedSurah = r.surah_number;
          return true;
        }
        if (!isSurahExplicit && (sNameArNorm === normQuery || (latin && sNameEnNorm === latinQuery))) {
          matchedSurah = r.surah_number;
          return true;
        }
        return false;
      });
      if (matchSurah) {
        t._matchReason = T.citedSearch(T.surahName(matchedSurah));
        rank3.push(t);
      }
    }
  });

  let results;
  if (isSurahExplicit) {
    results = rank3.concat(rank1, rank2);
  } else {
    results = rank1.concat(rank2);
    if (results.length === 0) {
      results = rank3;
    }
  }

  updateBookFilterCounts(results);
  const scoped = currentBookFilter === 'all' ? results : results.filter(t => t.book === currentBookFilter);
  renderTopics(scoped);
}

document.querySelectorAll('.filter-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilter = btn.dataset.filter;
    applyFilters();
  });
});

document.querySelectorAll('.book-filter-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.book-filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentBookFilter = btn.dataset.book;
    applyFilters();
  });
});

loadData();
