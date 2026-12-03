// Topic explorer for index.html (Arabic) and index_en.html (English).
//
// Needs assets/quran-meta.js, assets/ayah-popover.js and a page config:
//   const EXPLORER_TEXT = { ... }   (all language-specific strings and options;
//                                    see the inline script of either index page)

let allTopics = [];
let explorerTagIndex = null;
let currentFilter = 'all';

function getExplorerAyahTags(surah, ayah, refEl) {
  if (!explorerTagIndex) return Promise.resolve(null);
  const tids = explorerTagIndex.ayahs[`${surah}:${ayah}`];
  if (!Array.isArray(tids) || tids.length === 0) return Promise.resolve(null);
  const topics = tids.map(id => explorerTagIndex.topics[String(id)]).filter(Boolean);
  const card = refEl && refEl.closest ? refEl.closest('.topic-card[data-tid]') : null;
  const currentTid = card ? Number(card.getAttribute('data-tid')) : null;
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
      void wrapper.offsetWidth; // Force reflow so the animation restarts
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

// Close mobile menu on nav link click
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
  { id: 'stats-section', link: document.querySelector('.nav-center-menu a[href="#stats-section"]') },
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

// Quick filter chips click
document.querySelectorAll('.search-chip').forEach(chip => {
  chip.addEventListener('click', () => {
    const query = chip.dataset.query;
    if (searchInput.value === query) {
      // Toggle off if clicked again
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

// Regex hint chips click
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
  currentFilter = 'all';
  applyFilters();
  searchInput.focus();
}

async function loadData() {
  try {
    const response = await fetch('data/quran_topics.json');
    const data = await response.json();
    allTopics = data.topics || [];

    // Build hierarchical context (parent section and major topic)
    let currentMajor = '';
    let currentSection = '';
    allTopics.forEach((t, idx) => {
      t._tid = idx + 1;
      if (t.level === 'major_topic') {
        currentMajor = t.title;
        currentSection = '';
      } else if (t.level === 'section') {
        currentSection = t.title;
      }
      t.parentSection = currentSection;
      t.parentMajor = currentMajor;
      // Pre-compute normalized strings once so search doesn't redo it per keystroke
      t._titleNorm = normalizeArabic(t.title);
      t._secNorm = normalizeArabic(t.parentSection || '');
      t._majorNorm = normalizeArabic(t.parentMajor || '');
    });

    if (typeof TopicLabels !== 'undefined' && typeof SURAH_MAX_AYAHS !== 'undefined') {
      explorerTagIndex = TopicLabels.buildAyahTagIndex(allTopics, SURAH_MAX_AYAHS);
    }

    renderTopics(allTopics);

    // Check URL hash on page load
    if (window.location.hash === '#interactive-explorer' || window.location.hash === '#explorer') {
      setTimeout(() => focusInteractiveExplorer(), 200);
    }
  } catch (err) {
    console.warn('Could not load data/quran_topics.json directly.', err);
    document.getElementById('topicsContainer').innerHTML = EXPLORER_TEXT.loadFailedHtml;
  }
}

function escapeHtml(str) {
  if (!str) return '';
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// Cards are inserted progressively: the first batch (enough to fill the screen)
// right away, the rest in later frames. Laying out all 150 cards at once (mostly
// Arabic text shaping) took ~0.4s, or over a second on slow phones, before the
// first result could appear. A new render cancels batches still pending.
const FIRST_CARDS = 10;
const CARDS_PER_BATCH = 25;
let renderToken = 0;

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
    countEl.innerText = T.countAll(Math.min(topics.length, 150), allTopics.length);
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

  // Limit initial rendering to first 150 items for high UI responsiveness
  const displayItems = topics.slice(0, 150);

  const cards = displayItems.map(item => {
    let levelClass = 'topic-level-subtopic';
    if (item.level === 'major_topic') levelClass = 'topic-level-major';
    if (item.level === 'section') levelClass = 'topic-level-section';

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
    const parentInfo = item.parentSection && item.level === 'subtopic' ? ` &bull; ${T.sectionLabel}: <strong>${item.parentSection}</strong>` : '';
    const matchBadge = item._matchReason ? `<span style="display:inline-block; ${T.badgeMargin}:8px; font-size:0.75rem; color:#b45309; background:#fef3c7; border:1px solid #fcd34d; padding:1px 6px; border-radius:4px;">${item._matchReason}</span>` : '';
    const bookUrl = `${T.bookPage}?page=${page}&q=${encodeURIComponent(item.title)}#page-${page}`;

    return `
      <div class="topic-card" data-tid="${item._tid}">
        <div class="topic-header">
          <div class="topic-title">
            <a href="${bookUrl}" target="_blank" rel="noopener" class="topic-title-link" title="${T.titleLinkTitle(page)}">
              ${item.title}
            </a>
            ${matchBadge}
          </div>
          <div class="topic-header-actions">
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
    requestAnimationFrame(() => setTimeout(appendBatch, 0));   // let the browser paint first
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

// Search and Filter Handlers
function applyFilters() {
  const T = EXPLORER_TEXT;
  // On the English page, Surahs can also be searched by English name ("Surah Baqarah")
  const latin = T.matchEnglishSurahNames;
  const rawQuery = searchInput.value.trim();
  const normQuery = normalizeArabic(rawQuery);
  const latinQuery = rawQuery.toLowerCase();
  const countEl = document.getElementById('resultsCount');

  if (!rawQuery) {
    const filtered = allTopics.filter(t => currentFilter === 'all' || t.level === currentFilter);
    filtered.forEach(t => delete t._matchReason);
    renderTopics(filtered);
    return;
  }

  // Check for Regex search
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

  const rank1 = []; // Direct match in Topic Title
  const rank2 = []; // Match in Parent Section or Major Topic
  const rank3 = []; // Match in cited Surah name / number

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

    renderTopics(rank1.concat(rank2, rank3));
    return;
  }

  // Standard Non-Regex Search; check for a Surah query first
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

  renderTopics(results);
}

document.querySelectorAll('.filter-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilter = btn.dataset.filter;
    applyFilters();
  });
});

loadData();
