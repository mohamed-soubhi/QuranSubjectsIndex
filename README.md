# قاعدة بيانات فهارس مواضيع القرآن الكريم

[![الإصدار](https://img.shields.io/github/v/release/mohamed-soubhi/QuranSubjectsIndex?label=%D8%A7%D9%84%D8%A5%D8%B5%D8%AF%D8%A7%D8%B1&color=1e40af)](https://github.com/mohamed-soubhi/QuranSubjectsIndex/releases/latest)
[![معايير مرقوم القياسية](https://img.shields.io/badge/%D9%85%D8%B9%D8%A7%D9%8A%D9%8A%D8%B1-%D9%85%D8%B1%D9%82%D9%88%D9%85-0d9488.svg)](https://github.com/marqoom-specs/quranic-terminology-lint)
[![تغطية مدمجة](https://img.shields.io/badge/%D8%A7%D9%84%D8%AA%D8%BA%D8%B7%D9%8A%D8%A9_%D8%A7%D9%84%D9%85%D8%AF%D9%85%D8%AC%D8%A9-6230%2F6236%20(99.90%25)-16a34a.svg)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/combined_stats.html)
[![مجتمع إتقان](https://img.shields.io/badge/%D9%85%D8%AC%D8%AA%D9%85%D8%B9_%D8%A5%D8%AA%D9%82%D8%A7%D9%86-%D8%B5%D9%81%D8%AD%D8%A9_%D8%A7%D9%84%D9%86%D9%82%D8%A7%D8%B4-0f5c4c.svg)](https://community.itqan.dev/d/1040)
[![تغطية السور](https://img.shields.io/badge/%D8%A7%D9%84%D8%B3%D9%88%D8%B1-114%2F114-blue.svg)](#مقارنة-الكتابين-والتغطية-المدمجة)
[![الترخيص](https://img.shields.io/badge/%D8%A7%D9%84%D9%83%D9%88%D8%AF-MIT-lightgrey.svg)](LICENSE)
[![ترخيص البيانات](https://img.shields.io/badge/%D8%A7%D9%84%D8%A8%D9%8A%D8%A7%D9%86%D8%A7%D8%AA-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

مشروع علمي مفتوح المصدر لرقمنة وتدقيق وتوحيد **كتابين مطبوعين في التبويب الموضوعي للقرآن الكريم** في بوابة تفاعلية واحدة وقاعدة بيانات معيارية متعددة الكتب (**JSON** و **SQLite**) وفق رواية **حفص عن عاصم** (العد الكوفي: **١١٤ سورة / ٦,٢٣٦ آية**) وبالتزام كامل بمعايير **مرقوم**:

1. **📘 الكتاب الأول — فهرس مواضيع القرآن الكريم (`fahras_book.html`):** ملحق المصحف المفهرس موضوعياً (٤٨ صفحة مطبوعة، `BOOK_27464_1.pdf`) — **١,٢٩٢ موضوعاً**، **١٨,٥٢١ ارتباطاً**، **٥,٥٣٤ آية مغطاة (٨٨.٧٤٪)**.
2. **📗 الكتاب الثاني — معجم مواضيع القرآن الكريم (`mujam_book.html`):** إعداد **محمد فايز كامل** ومراجعة وتقديم **الدكتور علي أبو الخير** (٣٢ صفحة مطبوعة ملحقة بمصحف «معلم التجويد») — **٨٦٨ موضوعاً**، **١٧,٦٧٦ ارتباطاً**، **٦,١٨٧ آية مغطاة (٩٩.٢١٪)** مع توثيق بصري كامل لـ **٣٠ استدراكاً مطبعياً** و**١٢ تصحيح قراءة آلية**.
3. **🔗 التغطية المدمجة للكتابين معاً (`combined_stats.html`):** **٦,٢٣٠ / ٦,٢٣٦ آية مغطاة (٩٩.٩٠٪)** عبر **٣٦,١٩٧ ارتباطاً موضوعياً** و**١١٠ / ١١٤ سورة بتغطية ١٠٠٪**، ولم يتبقَّ سوى **٦ آيات فقط** غير مفهرسة في كلا الكتابين (`4:67`, `5:113`, `34:20`, `38:46`, `38:47`, `38:48`).

> 💬 **صفحة المشروع والنقاش على مجتمع إتقان:** [https://community.itqan.dev/d/1040](https://community.itqan.dev/d/1040)
> 📦 **أحدث إصدار للتحميل المباشر:** [صفحة الإصدار وملفات البيانات المرفقة](https://github.com/mohamed-soubhi/QuranSubjectsIndex/releases/latest)

### روابط البوابة الحية
- **البوابة والمستعرض الموحد للكتابين:** [العربية (`index.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/) • [الإنجليزية (`index_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/index_en.html) • [دليل المشروع بالإنجليزية (`README_EN.md`)](README_EN.md)
- **الكتاب الأول — الفهرس:** [قارئ الكتاب (`fahras_book.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/fahras_book.html) • [القارئ بالإنجليزية (`fahras_book_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/fahras_book_en.html) • [الإحصائيات المستقلة (`stats.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/stats.html) • [تقرير التدقيق (`report.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/report.html)
- **الكتاب الثاني — المعجم:** [قارئ الكتاب (`mujam_book.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book.html) • [القارئ بالإنجليزية (`mujam_book_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_book_en.html) • [الإحصائيات المستقلة (`mujam_stats.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_stats.html) • [الإحصائيات بالإنجليزية (`mujam_stats_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/mujam_stats_en.html) • [تقرير الاستدراكات الـ ٣٠ (`reports/mujam_errata.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/reports/mujam_errata.html) • [تقرير المقارنة والتدقيق (`reports/mujam_audit.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/reports/mujam_audit.html)
- **التحليل المدمج:** [لوحة الإحصائيات المدمجة (`combined_stats.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/combined_stats.html) • [النسخة الإنجليزية (`combined_stats_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/combined_stats_en.html)
- **للمطورين والباحثين:** [البيانات المفتوحة وقاعدة SQLite وتقارير التدقيق (`developers.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/developers.html) • [النسخة الإنجليزية (`developers_en.html`)](https://mohamed-soubhi.github.io/QuranSubjectsIndex/developers_en.html)

### أبرز مزايا المنصة (`v3.5.0`)
- **تجربة جوّال متكاملة:** لوحة سفلية تفاعلية لنصوص الآيات والوسوم مع دعم السحب للإغلاق، وقارئان بعمود واحد على الهواتف بشريط علوي مضغوط (`54–64px`) وشريط اختصارات سفلي، وأشرطة إحصائية أفقية.
- **خطوط محلية بالكامل ووضع داكن:** استضافة ذاتية لخطوط **Amiri** و**Cairo** و**Inter** بصيغة `woff2` دون أي طلبات خارجية، مع وضع داكن فوري يحافظ على ورقة الكتاب المطبوعة بدرجة الكريمية الدافئة المريحة للعين.
- **قاعدة بيانات مدمجة وسريعة (`13.69 MB`) وبناء قابل لإعادة الإنتاج:** جدول `topic_ayahs` خفيف للروابط مع عرض `v_topic_ayahs` وفهارس FTS5، وفحص مطابقة تلقائي عبر `scripts/rebuild_all.py --check` مع **221 اختباراً آلياً** ومدققات **مرقوم** في CI.

---

## مقارنة الكتابين والتغطية المدمجة

| المؤشر | 📘 الكتاب الأول (الفهرس) | 📗 الكتاب الثاني (المعجم) | 🔗 المدمج (الكتابان معاً) |
| :--- | :---: | :---: | :---: |
| **ملف القارئ الرقمي** | [`fahras_book.html`](fahras_book.html) | [`mujam_book.html`](mujam_book.html) | المستعرض الموحد [`index.html`](index.html) |
| **لوحة الإحصائيات المستقلة** | [`stats.html`](stats.html) | [`mujam_stats.html`](mujam_stats.html) | [`combined_stats.html`](combined_stats.html) |
| **المؤلف / المشرف** | ملحق المصحف المفهرس (٤٨ ص) | محمد فايز كامل / د. علي أبو الخير (٣٢ ص) | كتابان مدقّقان |
| **إجمالي العقد / المواضيع** | **١,٢٩٢** (١,١٢٦ محيلاً) | **٨٦٨** (٧٤٤ محيلاً) | **٢,١٦٠** (١,٨٧٠ محيلاً) |
| **الأبواب الرئيسية** | ١٥ باباً | ١٤ باباً | ٢٩ باباً |
| **ارتباطات الآيات (بدون تكرار)** | **١٨,٥٢١** | **١٧,٦٧٦** | **٣٦,١٩٧** |
| **الآيات الفريدة المغطاة (`/ ٦,٢٣٦`)** | **٥,٥٣٤** (٨٨.٧٤٪) | **٦,١٨٧** (٩٩.٢١٪) | **٦,٢٣٠** (**٩٩.٩٠٪**) |
| **الآيات غير المفهرسة** | ٧٠٢ آية | ٤٩ آية | **٦ آيات فقط** |
| **السور بتغطية ١٠٠٪ (`/ ١١٤`)** | ٥٢ سورة | ١٠٦ سور | **١١٠ سور** |
| **أكثر آية ارتباطاً بالمواضيع** | البقرة `2:177` (٢٣ وسماً) | البقرة `2:177` (١٧ وسماً) | البقرة `2:177` (**٤٠ وسماً**) |
| **الاستدراكات المطبعية الموثّقة** | ١ (`77:78`) | ٣٠ موضوعاً (٣٩ إحالة) | **٣١ استدراكاً** |
| **تصحيحات القراءة الآلية المراجَعة** | — | **١٢ موضوعاً** (مراجَعة بصرياً) | **١٢ تصحيحاً** |

- **تقاطع التغطية على الآيات الـ ٦,٢٣٦:** `5,491` مشتركة في الكتابين • `696` انفرد بها المعجم • `43` انفرد بها الفهرس • `6` غير مفهرسة في كلا الكتابين (`4:67`, `5:113`, `34:20`, `38:46`, `38:47`, `38:48`).

---

## استعراض متحرك للواجهة التفاعلية (GIF)

### 1. البوابة الموحدة للكتابين والمستعرض التفاعلي (`index.html`)
![استعراض متحرك للبوابة الرئيسية والمستعرض الموحد للكتابين](screenshots/01_home_explorer.gif)

### 2. لوحات الإحصائيات الثلاثية: المدمجة والمعجم والفهرس (`combined_stats.html` • `mujam_stats.html` • `stats.html`)
![استعراض متحرك للوحات الإحصائيات المدمجة والمستقلة للكتابين](screenshots/02_stats_suite.gif)

### 3. القارئان الرقميان المطابقان للكتابين مع نوافذ نصوص الآيات والوسوم (`mujam_book.html` • `fahras_book.html`)
![استعراض متحرك لقارئي الكتابين مع نافذة نص الآية بالرسم العثماني ووسوم المواضيع](screenshots/03_books_popover.gif)

---

## قاعدة البيانات الموحدة متعددة الكتب (`data/quran_topics.db`)

تضم قاعدة بيانات SQLite ([`data/quran_topics.db`](data/quran_topics.db)) الكتابين معاً في مخطط علائقي واحد مع قيود مفاتيح أجنبية صارمة وفهارس بحث بالنص الكامل **FTS5 (trigram)**:

- **`books`**: سجل الكتب المفهرسة (`book_1`: `fahras_mawadi`، `book_2`: `mujam_mawadi`) مع بيانات المؤلفين والروابط وسياسة التحرير.
- **`surahs`** (١١٤ سورة) و **`ayahs`** (٦,٢٣٦ آية بالرسم العثماني `text_rasmUthmani` + عمود البحث الموحّد `text_search`).
- **`topics`** (٢,١٦٠ موضوعاً بعمود `book_id` و `source_topic_id`، مع الحفاظ على معرفات الكتاب الأول `1..1292` دون تغيير).
- **`topic_references`** (١٣,٨٧٨) و **`reference_ayahs`** (٢٣,٢٨٠، مع وسم `is_erratum`) و **`topic_ayahs`** (٣٦,١٩٧ ارتباطاً بدون تكرار؛ يحفظ المعرّفات فقط، والعرض **`v_topic_ayahs`** يعيد كل صف كاملاً بنص الآية وعنوان الموضوع).
- **`errata`** (٣١ استدراكاً مطبعياً موثّقاً) و **`extraction_fixes`** (١٢ تصحيحاً ضوئياً مراجَعاً بصرياً).
- **فهارس FTS5:** `ayahs_fts` و `topics_fts` (ابحث بنص موحّد عبر `src.arabic.normalize_arabic`).
- **العروض التحليلية:** `v_books_summary`, `v_topics_summary`, `v_topic_citations`, `v_topic_ayahs`, `v_ayah_topic_stats`, `v_ayah_topic_stats_by_book`, `v_ayah_topic_stats_combined`.

```python
from src.db import get_books, search_topics, get_topics_by_ayah, get_combined_coverage_summary

print(get_books())
print(search_topics("الصلاة", limit=20))            # يبحث في الكتابين معاً (55 موضوعاً)
print(search_topics("الصلاة", book_id="book_2"))    # يبحث في المعجم فقط (26 موضوعاً)
print(get_topics_by_ayah(2, 255))                   # مواضيع آية الكرسي في الكتابين
print(get_combined_coverage_summary()["overlap"])   # 5491 مشتركة، 696 للمعجم، 43 للفهرس، 6 غير مفهرسة
```

---

## ملفات البيانات والمخرجات

| الملف | الوصف |
| :--- | :--- |
| [`data/quran_topics.db`](data/quran_topics.db) | قاعدة بيانات SQLite الموحدة للكتابين (١٣.٦٩ ميجابايت عبر Git LFS، ومتاحة أيضاً في [ملفات أحدث إصدار](https://github.com/mohamed-soubhi/QuranSubjectsIndex/releases/latest)). |
| [`data/quran_topics.json`](data/quran_topics.json) | بيانات الكتاب الأول (الفهرس) المعيارية وفق مرقوم. |
| [`data/quran_topics_with_ayahs.json`](data/quran_topics_with_ayahs.json) | الكتاب الأول مدمجاً معه نصوص الآيات الكاملة بالرسم العثماني. |
| [`data/quran_topics_book.json`](data/quran_topics_book.json) | الكتاب الأول مهيكلاً حسب الصفحات والأعمدة. |
| [`data/quran_ayah_statistics.json`](data/quran_ayah_statistics.json) | إحصائيات ووسوم آيات الكتاب الأول المستقلة. |
| [`data/mujam_curated.json`](data/mujam_curated.json) | بيانات الكتاب الثاني (المعجم) المدقّقة مع الاستدراكات والتصحيحات. |
| [`data/mujam_ayah_statistics.json`](data/mujam_ayah_statistics.json) | إحصائيات ووسوم آيات الكتاب الثاني المستقلة. |
| [`data/quran_topics_index.md`](data/quran_topics_index.md) | النسخة النصية الكاملة (Markdown) للكتاب الأول (الفهرس). |
| [`data/mujam_curated.md`](data/mujam_curated.md) | نسخة نصية منظمة (Markdown) كاملة ومدقّقة للكتاب الثاني. |
| [`reports/COMPARISON_REPORT.md`](reports/COMPARISON_REPORT.md) | تقرير المقارنة الثلاثية بين نماذج الاستخراج للكتاب الأول. |
| [`data/combined_ayah_statistics.json`](data/combined_ayah_statistics.json) | بيانات الإحصائيات المدمجة وتقاطع التغطية بين الكتابين. |
| [`data/quran_text_hafs.json`](data/quran_text_hafs.json) | النص القرآني الكامل برواية حفص عن عاصم (٦,٢٣٦ آية). |
| [`BOOK_27464_1.pdf`](BOOK_27464_1.pdf) | النسخة المصوّرة للكتاب الأول (١٥ ميجابايت). |
| [`mujam_mawadi_alquran/muallim-tajwid معجم مواضيع القرأن.pdf`](mujam_mawadi_alquran/muallim-tajwid%20%D9%85%D8%B9%D8%AC%D9%85%20%D9%85%D9%88%D8%A7%D8%B6%D9%8A%D8%B9%20%D8%A7%D9%84%D9%82%D8%B1%D8%A3%D9%86.pdf) | النسخة المصوّرة للكتاب الثاني (٦ ميجابايت). |
| [`mujam_mawadi_alquran/muallim-tajwid.pdf`](https://github.com/mohamed-soubhi/QuranSubjectsIndex/releases/latest/download/muallim-tajwid.pdf) | مصحف «معلم التجويد» الكامل (١٤٠ ميجابايت، مرفق في إصدارات GitHub). |

---

## التشغيل والتحقق محلياً

```bash
# 1. تثبيت اعتماديات التطوير وسحب ملفات LFS (مع استثناء المصحف الكامل 140MB اختيارياً)
pip install -r requirements-dev.txt
git lfs pull --exclude=mujam_mawadi_alquran/muallim-tajwid.pdf

# 2. إعادة بناء جميع الملفات المولّدة وقاعدة البيانات والتحقق من مطابقتها
PYTHONIOENCODING=utf-8 python scripts/rebuild_all.py --check

# 3. تشغيل خادم محلي لتصفح الموقع
python -m http.server 8000

# 4. بناء نسخة النشر النظيفة (_site/) وتشغيل الاختبارات والمدققات
python scripts/build_site.py
pytest -q
pre-commit run --all-files
```

راجع دليل البناء الكامل خطوة بخطوة في [`docs/PIPELINE.md`](docs/PIPELINE.md)، ومهارة إضافة كتاب ثالث في [`.claude/skills/add-index-book/SKILL.md`](.claude/skills/add-index-book/SKILL.md) (سكربتات البناء في `scripts/`، وأدوات استخراج الكتاب الأول في `tools/`).

---

## الحقوق والأمانة العلمية والتواصل

- **السياسة التحريرية:** يُحفظ النص المطبوع في كل كتاب بحرفيته دون تعديل صامت؛ وتُوثَّق تصحيحات القراءة الآلية في سجل شفاف (`extraction_fixes`)، كما تُوثَّق الأخطاء المطبعية المؤكدة في الأصل المطبوع بشارات استدراكية وحواشٍ علمية (`errata`).
- **نسبة الحقوق والتواصل مع المؤلفين:**
  - **الكتاب الأول (*فهرس مواضيع القرآن الكريم*):** المطبوع الملحق بالمصحف (`BOOK_27464_1.pdf`، ٤٨ صفحة).
  - **الكتاب الثاني (*معجم مواضيع القرآن الكريم*):** إعداد **محمد فايز كامل** ومراجعة وتقديم **الدكتور علي أبو الخير** (ملحق بمصحف «معلم التجويد»).
  - نُشر هذا العمل المفتوح لخدمة القرآن الكريم وباحثي علومه بعد تعذر الوصول إلى مؤلفي الكتابين؛ ونرحب ترحيباً حاراً بتواصل المؤلفين وأصحاب الحقوق والباحثين والقراء عبر [صفحة الملاحظات والبلاغات](https://github.com/mohamed-soubhi/QuranSubjectsIndex/issues).
- **الترخيص:** الكود البرمجي مرخّص بموجب [رخصة MIT](LICENSE)، والبيانات المهيكلة والتوثيق بموجب [رخصة المشاع الإبداعي CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
