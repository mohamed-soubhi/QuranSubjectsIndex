// Interactive Ayah Topic Statistics Dashboard for stats.html (Arabic) and
// stats_en.html (English).
//
// Needs assets/quran-meta.js, assets/topic-labels.js, assets/ayah-popover.js,
// and an inline STATS_TEXT config object defined before this script loads.

(function () {
  'use strict';

  const PAGE_SIZE = 30;
  let statsData = null;
  let quranTexts = null;
  let allAyahRows = [];
  let untaggedAyahRows = [];
  let filteredRows = [];
  let visibleCount = PAGE_SIZE;

  const state = {
    preset: 'top25',    // 'top25' | 'top100' | 'cross' | 'all' | 'untagged'
    query: '',
    surah: '',
    major: '',
    exactTags: null,
    sort: 'tags',       // 'tags' | 'majors' | 'single' | 'mushaf'
    surahSortKey: 'surah_number',
    surahSortDir: 'asc',
  };

  function escapeHtml(str) {
    if (str == null) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function normalizeArabic(str) {
    if (!str) return '';
    return String(str)
      .replace(/[\u064B-\u065F\u0670\u06D6-\u06ED]/g, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ة/g, 'ه')
      .replace(/ى/g, 'ي')
      .replace(/[ـ]/g, '')
      .replace(/\s+/g, ' ')
      .trim()
      .toLowerCase();
  }

  function formatNumber(n) {
    return Number(n || 0).toLocaleString(STATS_TEXT.locale);
  }

  // Provider for assets/ayah-popover.js on stats*.html (reuses loaded statsData)
  window.getStatsPageAyahTags = function (surah, ayah) {
    if (!statsData || !statsData.ayahs || !statsData.topics) return Promise.resolve(null);
    const rec = statsData.ayahs[`${surah}:${ayah}`];
    if (!rec || !Array.isArray(rec.t) || rec.t.length === 0) return Promise.resolve(null);
    const topics = rec.t.map(id => statsData.topics[String(id)]).filter(Boolean);
    return Promise.resolve({ topics, currentTid: null });
  };

  // Mobile nav toggle
  const mobileToggle = document.getElementById('navMobileToggle');
  const centerMenu = document.getElementById('navCenterMenu');
  if (mobileToggle && centerMenu) {
    mobileToggle.addEventListener('click', () => {
      const isOpen = centerMenu.classList.toggle('open');
      mobileToggle.setAttribute('aria-expanded', String(isOpen));
      mobileToggle.textContent = isOpen ? '✕' : '☰';
    });
    document.querySelectorAll('.nav-center-menu .nav-link').forEach(link => {
      link.addEventListener('click', () => {
        if (centerMenu.classList.contains('open')) {
          centerMenu.classList.remove('open');
          mobileToggle.setAttribute('aria-expanded', 'false');
          mobileToggle.textContent = '☰';
        }
      });
    });
  }

  function hydrateKpis(summary, topAyahs, topCross) {
    const set = (id, html) => {
      const el = document.getElementById(id);
      if (el) el.innerHTML = html;
    };

    set('kpiTaggedVal', formatNumber(summary.tagged_ayahs));
    set('kpiTaggedSub', STATS_TEXT.kpiTaggedSub(summary.total_ayahs, summary.coverage_pct));

    set('kpiMappingsVal', formatNumber(summary.total_tag_mappings));
    set('kpiMappingsSub', STATS_TEXT.kpiMappingsSub(summary.single_citation_mappings, summary.range_citation_mappings));

    set('kpiAvgVal', String(summary.avg_tags_per_tagged_ayah));
    set('kpiAvgSub', STATS_TEXT.kpiAvgSub(summary.median_tags_per_tagged_ayah, summary.avg_tags_per_all_ayahs));

    const top1 = topAyahs && topAyahs[0];
    if (top1) {
      const [s, a] = top1.key.split(':').map(Number);
      set('kpiTopVal', `${top1.tag_count}`);
      set('kpiTopSub', `<button type="button" class="kpi-jump-btn" data-jump-ayah="${top1.key}">${escapeHtml(STATS_TEXT.surahAyahShort(s, a))}</button>`);
    }

    const cross1 = topCross && topCross[0];
    if (cross1) {
      const [s, a] = cross1.key.split(':').map(Number);
      set('kpiCrossVal', `${cross1.major_topic_count}`);
      set('kpiCrossSub', `<button type="button" class="kpi-jump-btn" data-jump-ayah="${cross1.key}">${escapeHtml(STATS_TEXT.surahAyahShort(s, a))}</button>`);
    }

    set('kpiUntaggedVal', formatNumber(summary.untagged_ayahs));
    set(
      'kpiUntaggedSub',
      `${STATS_TEXT.kpiUntaggedSub((100 - summary.coverage_pct).toFixed(2), summary.total_unique_topics_citing_ayahs)} ` +
      `<button type="button" class="kpi-jump-btn kpi-jump-muted" data-jump-untagged="1">${escapeHtml(STATS_TEXT.viewUntaggedBtn)}</button>`
    );
  }

  function renderDistribution(distribution) {
    const container = document.getElementById('distributionChart');
    if (!container || !Array.isArray(distribution)) return;

    const maxCount = Math.max(...distribution.map(d => d.ayah_count), 1);
    const barsHtml = distribution.map(d => {
      const heightPct = d.ayah_count > 0 ? Math.max(4, Math.round((d.ayah_count / maxCount) * 100)) : 0;
      const isZero = d.tag_count === 0;
      const isEmpty = d.ayah_count === 0;
      const isActive = state.exactTags === d.tag_count || (isZero && state.preset === 'untagged' && state.exactTags == null);
      const tip = STATS_TEXT.distTooltip(d.tag_count, d.ayah_count, d.pct);
      const cls = [
        'dist-bar-col',
        isZero ? 'dist-zero' : '',
        isEmpty ? 'dist-empty' : '',
        isActive ? 'dist-active' : '',
      ].filter(Boolean).join(' ');

      return `
        <button type="button" class="${cls}" data-dist-tags="${d.tag_count}"
                ${isEmpty ? 'disabled' : ''}
                title="${escapeHtml(tip)}" aria-label="${escapeHtml(tip)}">
          <span class="dist-count">${d.ayah_count > 0 ? formatNumber(d.ayah_count) : ''}</span>
          <span class="dist-track">
            <span class="dist-fill" style="height: ${heightPct}%; --bar-pct: ${heightPct}%;"></span>
          </span>
          <span class="dist-label">${d.tag_count}</span>
        </button>
      `;
    }).join('');

    container.innerHTML = barsHtml;
  }

  function renderMajorTopicBars(majorStats) {
    const container = document.getElementById('majorTopicBars');
    if (!container || !Array.isArray(majorStats)) return;
    const maxMap = Math.max(...majorStats.map(m => m.total_mappings), 1);

    container.innerHTML = majorStats.map(m => {
      const widthPct = Math.max(3, Math.round((m.total_mappings / maxMap) * 100));
      const isActive = state.major === m.title;
      return `
        <button type="button" class="major-bar-row${isActive ? ' active' : ''}" data-major-filter="${escapeHtml(m.title)}">
          <div class="major-bar-meta">
            <span class="major-bar-title">${escapeHtml(m.title)}</span>
            <span class="major-bar-nums">${STATS_TEXT.majorBarMeta(m.unique_ayahs, m.total_mappings, m.topic_count)}</span>
          </div>
          <div class="major-bar-track">
            <div class="major-bar-fill" style="width: ${widthPct}%;"></div>
          </div>
        </button>
      `;
    }).join('');
  }

  function populateFilters() {
    const surahSelect = document.getElementById('surahFilter');
    if (surahSelect) {
      const opts = [`<option value="">${escapeHtml(STATS_TEXT.allSurahs)}</option>`];
      for (let s = 1; s <= 114; s++) {
        opts.push(`<option value="${s}">${escapeHtml(STATS_TEXT.surahOption(s))}</option>`);
      }
      surahSelect.innerHTML = opts.join('');
    }

    const majorSelect = document.getElementById('majorFilter');
    if (majorSelect && statsData && Array.isArray(statsData.major_topic_stats)) {
      const opts = [`<option value="">${escapeHtml(STATS_TEXT.allMajors)}</option>`];
      statsData.major_topic_stats.forEach(m => {
        opts.push(`<option value="${escapeHtml(m.title)}">${escapeHtml(m.title)} (${formatNumber(m.unique_ayahs)})</option>`);
      });
      majorSelect.innerHTML = opts.join('');
    }
  }

  function buildAllAyahRows() {
    const topicsById = statsData.topics || {};
    const ayahsObj = statsData.ayahs || {};
    const rows = [];

    Object.keys(ayahsObj).forEach(key => {
      const rec = ayahsObj[key];
      const parts = key.split(':');
      const surah = Number(parts[0]);
      const ayah = Number(parts[1]);
      const topicObjs = rec.t.map(id => topicsById[String(id)]).filter(Boolean);
      const majorsSet = new Set();
      const topicTitlesNorm = [];
      for (let i = 0; i < topicObjs.length; i++) {
        const t = topicObjs[i];
        if (t.major) majorsSet.add(t.major);
        topicTitlesNorm.push(normalizeArabic(t.title + ' ' + t.label));
      }

      rows.push({
        key,
        surah,
        ayah,
        tagCount: rec.t.length,
        singleCount: rec.s,
        rangeCount: rec.r,
        majorCount: rec.m,
        topics: topicObjs,
        majors: majorsSet,
        _topicsNorm: topicTitlesNorm.join(' '),
        _surahNorm: normalizeArabic(`${surah} ${SURAH_NAMES_AR[surah] || ''} ${SURAH_NAMES_EN[surah] || ''}`),
        _textNorm: null, // lazily normalized on first text search
      });
    });

    // Global rank by tagCount DESC, majorCount DESC, Mushaf ASC
    rows.sort((a, b) =>
      (b.tagCount - a.tagCount) ||
      (b.majorCount - a.majorCount) ||
      (a.surah - b.surah) ||
      (a.ayah - b.ayah)
    );
    rows.forEach((r, idx) => { r.globalRank = idx + 1; });

    allAyahRows = rows;

    // Build untagged Ayah rows in Mushaf order from JSON (fallback to SURAH_MAX_AYAHS diff)
    const untaggedKeys = Array.isArray(statsData.untagged_ayahs) ? statsData.untagged_ayahs : [];
    const uRows = [];
    if (untaggedKeys.length > 0) {
      untaggedKeys.forEach((key, idx) => {
        const parts = key.split(':');
        const surah = Number(parts[0]);
        const ayah = Number(parts[1]);
        uRows.push({
          key,
          surah,
          ayah,
          tagCount: 0,
          singleCount: 0,
          rangeCount: 0,
          majorCount: 0,
          topics: [],
          majors: new Set(),
          globalRank: idx + 1,
          _topicsNorm: '',
          _surahNorm: normalizeArabic(`${surah} ${SURAH_NAMES_AR[surah] || ''} ${SURAH_NAMES_EN[surah] || ''}`),
          _textNorm: null,
        });
      });
    } else if (typeof SURAH_MAX_AYAHS !== 'undefined') {
      let rank = 0;
      for (let s = 1; s <= 114; s++) {
        const maxA = SURAH_MAX_AYAHS[s] || 0;
        for (let a = 1; a <= maxA; a++) {
          const key = `${s}:${a}`;
          if (!ayahsObj[key]) {
            rank++;
            uRows.push({
              key,
              surah: s,
              ayah: a,
              tagCount: 0,
              singleCount: 0,
              rangeCount: 0,
              majorCount: 0,
              topics: [],
              majors: new Set(),
              globalRank: rank,
              _topicsNorm: '',
              _surahNorm: normalizeArabic(`${s} ${SURAH_NAMES_AR[s] || ''} ${SURAH_NAMES_EN[s] || ''}`),
              _textNorm: null,
            });
          }
        }
      }
    }
    untaggedAyahRows = uRows;
  }

  function applyFiltersAndRender() {
    const isUntaggedView = state.preset === 'untagged' || state.exactTags === 0;
    let base = isUntaggedView ? untaggedAyahRows : allAyahRows;

    const hasCustomFilter = Boolean(state.query || state.surah || state.major || state.exactTags != null);

    // Apply preset only when no narrowing filter is active, or let presets define sort & slice
    if (!isUntaggedView && !hasCustomFilter) {
      if (state.preset === 'top25') {
        base = allAyahRows.slice(0, 25);
      } else if (state.preset === 'top100') {
        base = allAyahRows.slice(0, 100);
      } else if (state.preset === 'cross') {
        base = allAyahRows.slice().sort((a, b) =>
          (b.majorCount - a.majorCount) ||
          (b.tagCount - a.tagCount) ||
          (a.surah - b.surah) ||
          (a.ayah - b.ayah)
        ).slice(0, 50);
      }
    }

    const qNorm = normalizeArabic(state.query);
    const exactRefMatch = state.query.trim().match(/^(\d{1,3})\s*[:\-]\s*(\d{1,3})$/);

    filteredRows = base.filter(row => {
      if (state.surah && String(row.surah) !== String(state.surah)) return false;
      if (state.major && !row.majors.has(state.major)) return false;
      if (state.exactTags != null && row.tagCount !== state.exactTags) return false;
      if (qNorm) {
        if (exactRefMatch) {
          return row.surah === Number(exactRefMatch[1]) && row.ayah === Number(exactRefMatch[2]);
        }
        if (row.key === state.query.trim()) return true;
        if (row._surahNorm.includes(qNorm) || row._topicsNorm.includes(qNorm)) return true;
        if (quranTexts) {
          if (row._textNorm === null) {
            row._textNorm = normalizeArabic(quranTexts[row.key] || '');
          }
          if (row._textNorm.includes(qNorm)) return true;
        }
        return false;
      }
      return true;
    });

    // Sort according to state.sort (untagged rows always stay in Mushaf order)
    if (isUntaggedView) {
      filteredRows = filteredRows.slice().sort((a, b) => (a.surah - b.surah) || (a.ayah - b.ayah));
    } else if (state.preset !== 'cross' || hasCustomFilter || state.sort !== 'tags') {
      filteredRows = filteredRows.slice().sort((a, b) => {
        if (state.sort === 'majors') {
          return (b.majorCount - a.majorCount) || (b.tagCount - a.tagCount) || (a.surah - b.surah) || (a.ayah - b.ayah);
        }
        if (state.sort === 'single') {
          return (b.singleCount - a.singleCount) || (b.tagCount - a.tagCount) || (a.surah - b.surah) || (a.ayah - b.ayah);
        }
        if (state.sort === 'mushaf') {
          return (a.surah - b.surah) || (a.ayah - b.ayah);
        }
        return (b.tagCount - a.tagCount) || (b.majorCount - a.majorCount) || (a.surah - b.surah) || (a.ayah - b.ayah);
      });
    }

    visibleCount = PAGE_SIZE;
    renderActiveFilterBadges();
    renderAyahCards();
  }

  function renderActiveFilterBadges() {
    const bar = document.getElementById('activeFilterBar');
    if (!bar) return;
    const chips = [];
    if (state.exactTags != null) {
      chips.push(`<span class="active-filter-chip">${escapeHtml(STATS_TEXT.filterTagCount(state.exactTags))} <button type="button" data-clear="exactTags" aria-label="${escapeHtml(STATS_TEXT.clearFilter)}">✕</button></span>`);
    }
    if (state.surah) {
      chips.push(`<span class="active-filter-chip">${escapeHtml(STATS_TEXT.surahOption(Number(state.surah)))} <button type="button" data-clear="surah" aria-label="${escapeHtml(STATS_TEXT.clearFilter)}">✕</button></span>`);
    }
    if (state.major) {
      chips.push(`<span class="active-filter-chip">${escapeHtml(state.major)} <button type="button" data-clear="major" aria-label="${escapeHtml(STATS_TEXT.clearFilter)}">✕</button></span>`);
    }
    if (state.query) {
      chips.push(`<span class="active-filter-chip">«${escapeHtml(state.query)}» <button type="button" data-clear="query" aria-label="${escapeHtml(STATS_TEXT.clearFilter)}">✕</button></span>`);
    }

    if (chips.length > 0) {
      chips.push(`<button type="button" class="clear-all-btn" data-clear="all">${escapeHtml(STATS_TEXT.resetFilters)}</button>`);
      bar.innerHTML = chips.join('');
      bar.style.display = 'flex';
    } else {
      bar.innerHTML = '';
      bar.style.display = 'none';
    }
  }

  function renderAyahCards() {
    const container = document.getElementById('ayahStatsList');
    const summaryEl = document.getElementById('explorerCount');
    const loadMoreWrap = document.getElementById('loadMoreWrap');
    if (!container) return;

    const total = filteredRows.length;
    const shown = Math.min(visibleCount, total);
    if (summaryEl) {
      summaryEl.textContent = STATS_TEXT.showingCount(shown, total);
    }

    if (total === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state-icon">🔍</div>
          <div class="empty-state-title">${escapeHtml(STATS_TEXT.emptyTitle)}</div>
          <p class="empty-state-desc">${escapeHtml(STATS_TEXT.emptyDesc)}</p>
          <button type="button" class="btn-primary-action" data-clear="all">${escapeHtml(STATS_TEXT.resetFilters)}</button>
        </div>
      `;
      if (loadMoreWrap) loadMoreWrap.style.display = 'none';
      return;
    }

    const slice = filteredRows.slice(0, shown);
    const isEn = Boolean(STATS_TEXT.isEnglish);
    const bookPage = STATS_TEXT.bookPage;

    container.innerHTML = slice.map((row, idx) => {
      const isUntagged = row.tagCount === 0;
      const rankNum = isUntagged
        ? (idx + 1)
        : ((state.preset === 'cross' && state.sort === 'tags') ? (idx + 1) : row.globalRank);
      const ayahText = quranTexts ? (quranTexts[row.key] || '') : '';

      const metricsHtml = isUntagged
        ? `<span class="metric-badge metric-untagged">${escapeHtml(STATS_TEXT.untaggedBadge)}</span>`
        : `
            <span class="metric-badge metric-tags">${escapeHtml(STATS_TEXT.tagBadge(row.tagCount))}</span>
            <span class="metric-badge metric-majors">${escapeHtml(STATS_TEXT.majorBadge(row.majorCount))}</span>
            <span class="metric-badge metric-split" title="${escapeHtml(STATS_TEXT.splitTooltip(row.singleCount, row.rangeCount))}">
              ${escapeHtml(STATS_TEXT.splitBadge(row.singleCount, row.rangeCount))}
            </span>
          `;

      const tagsHtml = isUntagged
        ? `<div class="ayah-untagged-note">${escapeHtml(STATS_TEXT.untaggedNote)}</div>`
        : `<div class="ayah-tags-wrap">${row.topics.map(t => {
            const label = TopicLabels.getChipDisplayText(t, row.topics);
            const tip = TopicLabels.formatTopicTooltip(t, isEn);
            const page = t.page || '';
            const href = typeof STATS_TEXT.topicHref === 'function'
              ? STATS_TEXT.topicHref(t)
              : `${bookPage}?page=${page}&tid=${t.id}#page-${page}`;
            return `<a href="${href}" class="stat-topic-chip" title="${escapeHtml(tip)}">${escapeHtml(label)}</a>`;
          }).join('')}</div>`;

      return `
        <article class="ayah-stat-card${isUntagged ? ' ayah-card-untagged' : ''}" data-ayah-key="${row.key}">
          <div class="ayah-card-top">
            <div class="ayah-card-id">
              <span class="rank-pill${isUntagged ? ' rank-pill-muted' : ''}">#${rankNum}</span>
              <span class="a-ref ayah-key-pill" tabindex="0" role="button"
                    data-s="${row.surah}" data-from="${row.ayah}" data-to="${row.ayah}"
                    title="${escapeHtml(STATS_TEXT.refTooltip)}">
                ${escapeHtml(STATS_TEXT.surahAyahLabel(row.surah, row.ayah))}
              </span>
            </div>
            <div class="ayah-card-metrics">${metricsHtml}</div>
          </div>
          ${ayahText ? `<p class="ayah-quran-text">${escapeHtml(ayahText)} <span class="ayah-end-mark">﴿${row.ayah}﴾</span></p>` : ''}
          ${tagsHtml}
        </article>
      `;
    }).join('');

    if (loadMoreWrap) {
      if (shown < total) {
        loadMoreWrap.style.display = 'flex';
        const btn = document.getElementById('loadMoreBtn');
        if (btn) btn.textContent = STATS_TEXT.loadMore(total - shown);
      } else {
        loadMoreWrap.style.display = 'none';
      }
    }
  }

  function renderSurahTable() {
    const tbody = document.getElementById('surahStatsBody');
    if (!tbody || !statsData || !Array.isArray(statsData.surah_stats)) return;

    const rows = statsData.surah_stats.slice().sort((a, b) => {
      const k = state.surahSortKey;
      const diff = (a[k] || 0) - (b[k] || 0);
      return state.surahSortDir === 'asc' ? (diff || a.surah_number - b.surah_number) : (-diff || a.surah_number - b.surah_number);
    });

    tbody.innerHTML = rows.map(s => {
      const sName = STATS_TEXT.surahTableName(s.surah_number);
      let topCell = '—';
      if (s.top_ayah_key) {
        const parts = s.top_ayah_key.split(':');
        topCell = `
          <span class="a-ref surah-top-ref" tabindex="0" role="button"
                data-s="${parts[0]}" data-from="${parts[1]}" data-to="${parts[1]}"
                title="${escapeHtml(STATS_TEXT.refTooltip)}">
            ${s.top_ayah_key} (${s.max_tags_in_surah})
          </span>
        `;
      }

      const untaggedCell = s.untagged_ayahs > 0
        ? `<button type="button" class="surah-untagged-btn" data-filter-surah-untagged="${s.surah_number}" title="${escapeHtml(STATS_TEXT.surahUntaggedTooltip(s.surah_number, s.untagged_ayahs))}">${formatNumber(s.untagged_ayahs)}</button>`
        : `<span class="surah-zero-muted">${formatNumber(0)}</span>`;

      return `
        <tr>
          <td class="num-col">${formatNumber(s.surah_number)}</td>
          <td>
            <button type="button" class="surah-filter-link" data-filter-surah="${s.surah_number}">
              ${escapeHtml(sName)}
            </button>
          </td>
          <td class="num-col">${formatNumber(s.total_ayahs)}</td>
          <td class="num-col">${formatNumber(s.tagged_ayahs)}</td>
          <td class="num-col">${untaggedCell}</td>
          <td class="num-col">
            <div class="cov-cell">
              <span>${s.coverage_pct}%</span>
              <span class="cov-bar"><span style="width:${Math.min(100, s.coverage_pct)}%"></span></span>
            </div>
          </td>
          <td class="num-col"><strong>${formatNumber(s.total_tags)}</strong></td>
          <td class="num-col">${s.avg_tags_per_ayah}</td>
          <td class="num-col">${topCell}</td>
        </tr>
      `;
    }).join('');

    // Update header sort indicators
    document.querySelectorAll('#surahStatsTable th[data-sort-col]').forEach(th => {
      const col = th.getAttribute('data-sort-col');
      const isCurrent = col === state.surahSortKey;
      th.classList.toggle('sort-active', isCurrent);
      th.setAttribute('aria-sort', isCurrent ? (state.surahSortDir === 'asc' ? 'ascending' : 'descending') : 'none');
    });
  }

  function resetAllFilters() {
    state.query = '';
    state.surah = '';
    state.major = '';
    state.exactTags = null;
    if (state.preset === 'untagged') {
      state.preset = 'top25';
      syncPresetTabs();
    }
    const searchEl = document.getElementById('ayahSearchInput');
    const surahEl = document.getElementById('surahFilter');
    const majorEl = document.getElementById('majorFilter');
    if (searchEl) searchEl.value = '';
    if (surahEl) surahEl.value = '';
    if (majorEl) majorEl.value = '';
    if (statsData) {
      renderDistribution(statsData.distribution);
      renderMajorTopicBars(statsData.major_topic_stats);
    }
    applyFiltersAndRender();
  }

  function showUntaggedList(surahNumber) {
    state.preset = 'untagged';
    state.query = '';
    state.major = '';
    state.exactTags = null;
    state.surah = surahNumber ? String(surahNumber) : '';
    syncPresetTabs();
    const searchEl = document.getElementById('ayahSearchInput');
    const surahEl = document.getElementById('surahFilter');
    const majorEl = document.getElementById('majorFilter');
    if (searchEl) searchEl.value = '';
    if (surahEl) surahEl.value = state.surah;
    if (majorEl) majorEl.value = '';
    if (statsData) {
      renderDistribution(statsData.distribution);
      renderMajorTopicBars(statsData.major_topic_stats);
    }
    applyFiltersAndRender();
    const explorer = document.getElementById('ayah-explorer-section');
    if (explorer) explorer.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function jumpToAyah(key) {
    state.preset = 'all';
    state.surah = '';
    state.major = '';
    state.exactTags = null;
    state.query = key;
    syncPresetTabs();
    const searchEl = document.getElementById('ayahSearchInput');
    const surahEl = document.getElementById('surahFilter');
    const majorEl = document.getElementById('majorFilter');
    if (searchEl) searchEl.value = key;
    if (surahEl) surahEl.value = '';
    if (majorEl) majorEl.value = '';
    if (statsData) {
      renderDistribution(statsData.distribution);
      renderMajorTopicBars(statsData.major_topic_stats);
    }
    applyFiltersAndRender();
    const explorer = document.getElementById('ayah-explorer-section');
    if (explorer) explorer.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function syncPresetTabs() {
    document.querySelectorAll('.preset-tab').forEach(btn => {
      const active = btn.getAttribute('data-preset') === state.preset;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });
  }

  function bindEvents() {
    let searchTimer = null;
    const searchInput = document.getElementById('ayahSearchInput');
    if (searchInput) {
      searchInput.addEventListener('input', () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => {
          state.query = searchInput.value.trim();
          applyFiltersAndRender();
        }, 150);
      });
    }

    const surahSelect = document.getElementById('surahFilter');
    if (surahSelect) {
      surahSelect.addEventListener('change', () => {
        state.surah = surahSelect.value;
        applyFiltersAndRender();
      });
    }

    const majorSelect = document.getElementById('majorFilter');
    if (majorSelect) {
      majorSelect.addEventListener('change', () => {
        state.major = majorSelect.value;
        if (statsData) renderMajorTopicBars(statsData.major_topic_stats);
        applyFiltersAndRender();
      });
    }

    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect) {
      sortSelect.addEventListener('change', () => {
        state.sort = sortSelect.value;
        applyFiltersAndRender();
      });
    }

    document.querySelectorAll('.preset-tab').forEach(btn => {
      btn.addEventListener('click', () => {
        const nextPreset = btn.getAttribute('data-preset');
        state.preset = nextPreset;
        if (nextPreset === 'untagged') {
          state.major = '';
          state.exactTags = null;
          const majorEl = document.getElementById('majorFilter');
          if (majorEl) majorEl.value = '';
        } else if (state.exactTags === 0) {
          state.exactTags = null;
        }
        syncPresetTabs();
        if (statsData) {
          renderDistribution(statsData.distribution);
          renderMajorTopicBars(statsData.major_topic_stats);
        }
        applyFiltersAndRender();
      });
    });

    const loadMoreBtn = document.getElementById('loadMoreBtn');
    if (loadMoreBtn) {
      loadMoreBtn.addEventListener('click', () => {
        visibleCount += PAGE_SIZE;
        renderAyahCards();
      });
    }

    document.addEventListener('click', (e) => {
      const distBtn = e.target.closest && e.target.closest('.dist-bar-col[data-dist-tags]');
      if (distBtn && !distBtn.disabled) {
        const val = Number(distBtn.getAttribute('data-dist-tags'));
        if (val === 0) {
          if (state.exactTags === 0 || state.preset === 'untagged') {
            state.exactTags = null;
            state.preset = 'top25';
          } else {
            state.exactTags = 0;
            state.preset = 'untagged';
            state.major = '';
            const majorEl = document.getElementById('majorFilter');
            if (majorEl) majorEl.value = '';
          }
          syncPresetTabs();
        } else {
          if (state.preset === 'untagged') {
            state.preset = 'all';
            syncPresetTabs();
          }
          state.exactTags = (state.exactTags === val) ? null : val;
        }
        if (statsData) renderDistribution(statsData.distribution);
        applyFiltersAndRender();
        const explorer = document.getElementById('ayah-explorer-section');
        if (explorer && (state.exactTags != null || state.preset === 'untagged')) {
          explorer.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
        return;
      }

      const jumpUntaggedBtn = e.target.closest && e.target.closest('[data-jump-untagged]');
      if (jumpUntaggedBtn) {
        showUntaggedList('');
        return;
      }

      const surahUntaggedBtn = e.target.closest && e.target.closest('.surah-untagged-btn[data-filter-surah-untagged]');
      if (surahUntaggedBtn) {
        showUntaggedList(surahUntaggedBtn.getAttribute('data-filter-surah-untagged'));
        return;
      }

      const majorBtn = e.target.closest && e.target.closest('.major-bar-row[data-major-filter]');
      if (majorBtn) {
        const mTitle = majorBtn.getAttribute('data-major-filter');
        state.major = (state.major === mTitle) ? '' : mTitle;
        if (state.major && (state.preset === 'untagged' || state.exactTags === 0)) {
          state.preset = 'all';
          state.exactTags = null;
          syncPresetTabs();
        }
        const majorSelectEl = document.getElementById('majorFilter');
        if (majorSelectEl) majorSelectEl.value = state.major;
        if (statsData) {
          renderDistribution(statsData.distribution);
          renderMajorTopicBars(statsData.major_topic_stats);
        }
        applyFiltersAndRender();
        const explorer = document.getElementById('ayah-explorer-section');
        if (explorer && state.major) explorer.scrollIntoView({ behavior: 'smooth', block: 'start' });
        return;
      }

      const surahBtn = e.target.closest && e.target.closest('.surah-filter-link[data-filter-surah]');
      if (surahBtn) {
        state.surah = surahBtn.getAttribute('data-filter-surah');
        state.preset = 'all';
        if (state.exactTags === 0) state.exactTags = null;
        syncPresetTabs();
        const surahSelectEl = document.getElementById('surahFilter');
        if (surahSelectEl) surahSelectEl.value = state.surah;
        if (statsData) renderDistribution(statsData.distribution);
        applyFiltersAndRender();
        const explorer = document.getElementById('ayah-explorer-section');
        if (explorer) explorer.scrollIntoView({ behavior: 'smooth', block: 'start' });
        return;
      }

      const jumpBtn = e.target.closest && e.target.closest('.kpi-jump-btn[data-jump-ayah]');
      if (jumpBtn) {
        jumpToAyah(jumpBtn.getAttribute('data-jump-ayah'));
        return;
      }

      const clearBtn = e.target.closest && e.target.closest('[data-clear]');
      if (clearBtn) {
        const target = clearBtn.getAttribute('data-clear');
        if (target === 'all') {
          resetAllFilters();
        } else if (target === 'exactTags') {
          state.exactTags = null;
          if (statsData) renderDistribution(statsData.distribution);
          applyFiltersAndRender();
        } else if (target === 'surah') {
          state.surah = '';
          const el = document.getElementById('surahFilter');
          if (el) el.value = '';
          applyFiltersAndRender();
        } else if (target === 'major') {
          state.major = '';
          const el = document.getElementById('majorFilter');
          if (el) el.value = '';
          if (statsData) renderMajorTopicBars(statsData.major_topic_stats);
          applyFiltersAndRender();
        } else if (target === 'query') {
          state.query = '';
          const el = document.getElementById('ayahSearchInput');
          if (el) el.value = '';
          applyFiltersAndRender();
        }
        return;
      }

      const sortTh = e.target.closest && e.target.closest('#surahStatsTable th[data-sort-col]');
      if (sortTh) {
        const col = sortTh.getAttribute('data-sort-col');
        if (state.surahSortKey === col) {
          state.surahSortDir = state.surahSortDir === 'asc' ? 'desc' : 'asc';
        } else {
          state.surahSortKey = col;
          state.surahSortDir = col === 'surah_number' ? 'asc' : 'desc';
        }
        renderSurahTable();
      }
    });
  }

  function applyUrlParams() {
    const params = new URLSearchParams(window.location.search);
    const ayahParam = params.get('ayah');
    const surahParam = params.get('surah');
    const tagsParam = params.get('tags');
    const majorParam = params.get('major');

    let scrollToExplorer = false;
    if (ayahParam) {
      state.query = ayahParam.trim();
      state.preset = 'all';
      const el = document.getElementById('ayahSearchInput');
      if (el) el.value = state.query;
      scrollToExplorer = true;
    }
    if (surahParam && /^\d+$/.test(surahParam)) {
      state.surah = surahParam;
      state.preset = 'all';
      const el = document.getElementById('surahFilter');
      if (el) el.value = state.surah;
      scrollToExplorer = true;
    }
    if (tagsParam && /^\d+$/.test(tagsParam)) {
      state.exactTags = Number(tagsParam);
      if (state.exactTags === 0) state.preset = 'untagged';
      scrollToExplorer = true;
    }
    if (majorParam) {
      state.major = majorParam;
      const el = document.getElementById('majorFilter');
      if (el) el.value = state.major;
      scrollToExplorer = true;
    }

    syncPresetTabs();
    if (scrollToExplorer) {
      setTimeout(() => {
        const explorer = document.getElementById('ayah-explorer-section');
        if (explorer) explorer.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 200);
    }
  }

  function initMobileFilterDrawer() {
    const grid = document.querySelector('.toolbar-grid');
    if (!grid || document.querySelector('.mobile-filter-toggle')) return;
    grid.classList.add('mobile-collapsible');
    const isEn = Boolean(STATS_TEXT && STATS_TEXT.isEnglish);
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'mobile-filter-toggle';
    btn.setAttribute('aria-expanded', 'false');
    btn.textContent = isEn ? '⚙️ Filter, Search & Sort' : '⚙️ البحث والتصفية والترتيب';
    btn.addEventListener('click', () => {
      const open = grid.classList.toggle('mobile-open');
      btn.setAttribute('aria-expanded', String(open));
      btn.textContent = open
        ? (isEn ? '✕ Hide Filters' : '✕ إخفاء خيارات التصفية')
        : (isEn ? '⚙️ Filter, Search & Sort' : '⚙️ البحث والتصفية والترتيب');
    });
    grid.parentNode.insertBefore(btn, grid);
  }

  async function init() {
    initMobileFilterDrawer();
    bindEvents();
    const statsUrl = STATS_TEXT.statsUrl || 'data/quran_ayah_statistics.json?v=2.0.2';
    try {
      const resp = await fetch(statsUrl);
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      statsData = await resp.json();

      populateFilters();
      buildAllAyahRows();
      applyUrlParams();
      hydrateKpis(statsData.summary, statsData.top_ayahs, statsData.top_cross_major_ayahs);
      if (typeof STATS_TEXT.onStatsLoaded === 'function') {
        STATS_TEXT.onStatsLoaded(statsData);
      }
      renderDistribution(statsData.distribution);
      renderMajorTopicBars(statsData.major_topic_stats);
      renderSurahTable();
      applyFiltersAndRender();

      // Load canonical RasmUthmani Ayah text in parallel unless Save-Data is requested (#8)
      const conn = navigator && (navigator.connection || navigator.mozConnection || navigator.webkitConnection);
      if (typeof loadQuranText === 'function' && !(conn && conn.saveData)) {
        const texts = await loadQuranText();
        if (texts) {
          quranTexts = texts;
          renderAyahCards();
        }
      }
    } catch (err) {
      console.warn('Could not load statistics JSON directly:', statsUrl, err);
      const container = document.getElementById('ayahStatsList');
      if (container) container.innerHTML = STATS_TEXT.loadFailedHtml;
    }
  }

  if (document.readyState === 'loading') {
    window.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
