// Shared topic label disambiguation and Ayah-to-topic tag indexing.
//
// Mirrors the Python logic in export_ayah_statistics.py so the client-side
// explorer tag provider (built from data/quran_topics.json) and the exported
// data/quran_ayah_statistics.json stay 100% identical. Verified by a Node
// parity test in tests/test_ayah_statistics.py.

(function (root) {
  'use strict';

  const ARABIC_DIGITS = '٠١٢٣٤٥٦٧٨٩';

  function intToAr(n) {
    return String(n).replace(/\d/g, d => ARABIC_DIGITS[Number(d)]);
  }

  function stripLeadingDash(text) {
    const raw = (text || '').trim();
    const cleaned = raw.replace(/^[\s\-–—]+/, '').trim();
    return cleaned || raw;
  }

  function buildTopicCatalog(rawTopics) {
    let currentMajor = '';
    let currentSection = '';
    let currentTopic = '';
    const catalog = {};

    (rawTopics || []).forEach((item, idx) => {
      const tid = idx + 1;
      const level = item.level || 'subtopic';
      const title = (item.title || '').trim();
      const page = item.page_number;

      if (level === 'major_topic') {
        currentMajor = title;
        currentSection = '';
        currentTopic = '';
      } else if (level === 'section') {
        currentSection = title;
        currentTopic = '';
      } else if (level === 'topic') {
        currentTopic = title;
      }

      const parentTopic = level === 'subtopic' ? currentTopic : '';
      const section = currentSection;
      const major = currentMajor;
      const displayTitle = stripLeadingDash(title);

      let context = '';
      const candidates = [parentTopic, section, major];
      for (let i = 0; i < candidates.length; i++) {
        const cand = candidates[i];
        const candClean = stripLeadingDash(cand);
        if (candClean && candClean !== displayTitle && cand !== title) {
          context = candClean;
          break;
        }
      }

      const label = context ? `${context} › ${displayTitle}` : displayTitle;

      catalog[tid] = {
        id: tid,
        title: title,
        display_title: displayTitle,
        level: level,
        page: page,
        major: major,
        section: section,
        parent_topic: parentTopic,
        label: label,
      };
    });

    return catalog;
  }

  function disambiguateLabels(topicsById) {
    const counts = Object.create(null);
    const ids = Object.keys(topicsById);
    for (let i = 0; i < ids.length; i++) {
      const lbl = topicsById[ids[i]].label;
      counts[lbl] = (counts[lbl] || 0) + 1;
    }
    for (let i = 0; i < ids.length; i++) {
      const topic = topicsById[ids[i]];
      if (counts[topic.label] > 1) {
        const pdfPage = topic.page;
        const printedPage = (typeof pdfPage === 'number' && pdfPage > 1) ? (pdfPage - 1) : pdfPage;
        if (printedPage != null) {
          topic.label = `${topic.label} — ص ${intToAr(printedPage)}`;
        }
      }
    }
  }

  // Builds a lightweight { topics, ayahs } index directly from raw quran_topics.json
  // topics array, matching export_ayah_statistics.py's ID contract and dedup rules.
  function buildAyahTagIndex(rawTopics, maxAyahsMap) {
    const fullCatalog = buildTopicCatalog(rawTopics);
    const tripleIsRange = new Map();
    const citingIds = new Set();

    (rawTopics || []).forEach((item, idx) => {
      const tid = idx + 1;
      const refs = item.references || [];
      for (let r = 0; r < refs.length; r++) {
        const ref = refs[r];
        const sNum = Number(ref.surah_number);
        const maxA = (maxAyahsMap && (maxAyahsMap[sNum] || maxAyahsMap[String(sNum)])) || 0;
        const ayahs = ref.ayahs || [];
        for (let a = 0; a < ayahs.length; a++) {
          const spec = ayahs[a];
          let fromA, toA, isRange;
          if (Array.isArray(spec) && spec.length === 2) {
            fromA = Number(spec[0]);
            toA = Number(spec[1]);
            isRange = true;
          } else {
            fromA = toA = Number(spec);
            isRange = false;
          }
          for (let n = fromA; n <= toA; n++) {
            if (maxA > 0 && n > maxA) continue;
            const tripleKey = `${tid}|${sNum}:${n}`;
            if (tripleIsRange.has(tripleKey)) {
              tripleIsRange.set(tripleKey, tripleIsRange.get(tripleKey) && isRange);
            } else {
              tripleIsRange.set(tripleKey, isRange);
            }
            citingIds.add(tid);
          }
        }
      }
    });

    const citingTopics = {};
    Array.from(citingIds).sort((a, b) => a - b).forEach(tid => {
      citingTopics[String(tid)] = Object.assign({}, fullCatalog[tid]);
    });
    disambiguateLabels(citingTopics);

    const ayahs = {};
    tripleIsRange.forEach((isRange, tripleKey) => {
      const sep = tripleKey.indexOf('|');
      const tid = Number(tripleKey.slice(0, sep));
      const ayahKey = tripleKey.slice(sep + 1);
      if (!ayahs[ayahKey]) ayahs[ayahKey] = [];
      ayahs[ayahKey].push(tid);
    });

    Object.keys(ayahs).forEach(key => {
      ayahs[key].sort((a, b) => {
        const ta = citingTopics[String(a)];
        const tb = citingTopics[String(b)];
        const pa = (ta && ta.page) || 0;
        const pb = (tb && tb.page) || 0;
        return pa !== pb ? pa - pb : a - b;
      });
    });

    return { topics: citingTopics, ayahs: ayahs };
  }

  // Returns display_title unless another tag on the same Ayah shares that
  // display_title, in which case falls back to the unique label.
  function getChipDisplayText(topic, ayahTopics) {
    if (!topic) return '';
    const dt = topic.display_title || stripLeadingDash(topic.title);
    if (!Array.isArray(ayahTopics) || ayahTopics.length <= 1) return dt;
    let sameCount = 0;
    for (let i = 0; i < ayahTopics.length; i++) {
      const other = ayahTopics[i];
      if (!other) continue;
      const otherDt = other.display_title || stripLeadingDash(other.title);
      if (otherDt === dt) {
        sameCount++;
        if (sameCount > 1) return topic.label || dt;
      }
    }
    return dt;
  }

  function formatTopicTooltip(topic, isEnglish) {
    if (!topic) return '';
    const parts = [];
    const seen = new Set();
    const candidates = [topic.major, topic.section, topic.parent_topic, topic.display_title || topic.title];
    for (let i = 0; i < candidates.length; i++) {
      const c = stripLeadingDash(candidates[i]);
      if (c && !seen.has(c)) {
        seen.add(c);
        parts.push(c);
      }
    }
    const hierarchy = parts.join(' › ');
    if (topic.page != null) {
      const printed = (typeof topic.page === 'number' && topic.page > 1) ? (topic.page - 1) : topic.page;
      return isEnglish
        ? `${hierarchy} — p. ${printed} (PDF ${topic.page})`
        : `${hierarchy} — ص ${intToAr(printed)}`;
    }
    return hierarchy;
  }

  const api = {
    intToAr,
    stripLeadingDash,
    buildTopicCatalog,
    disambiguateLabels,
    buildAyahTagIndex,
    getChipDisplayText,
    formatTopicTooltip,
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  root.TopicLabels = api;
})(typeof window !== 'undefined' ? window : globalThis);
