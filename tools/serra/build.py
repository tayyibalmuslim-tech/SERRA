#!/usr/bin/env python3
"""
tools/serra/build.py — مولّد سِفر السيرة (آلية العمل 5.13.1 + ملحق السيرة 1.0)

مصدر واحد لكل محاضرة: tools/serra/lectures/lNN.py (+ lNN_body.html)
ومنه يولّد:
  lessons/NN-….html      صفحة المحاضرة الكاملة (متن، أسئلة، خلاصات، بطاقات، خريطة ختامية)
  maps/seerah.js         الخرائط الختامية لكل المحاضرات (MOAD_MAPS)
  tests/seerah.js        اختبارات المحاضرات (MOAD_TESTS)
  data/sources.js        سجل المصادر (SERRA_SOURCES)
  data/contrib.js        إضافات المحاضرات إلى التطبيق (SERRA_CONTRIB)

التشغيل:  python3 tools/serra/build.py         (كل المحاضرات)
          python3 tools/serra/build.py 01      (محاضرة واحدة + إعادة توليد الملفات المجمّعة)
"""
import base64, html, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
LEC_DIR = os.path.join(HERE, 'lectures')
AI_NOTE = 'أُعدّ هذا المحتوى بمساعدة الذكاء الاصطناعي، وقد يحتوي أخطاء، ويُرجى مراجعته.'

# ------------------------------------------------------------------ أدوات عامة
def js(o):
    return json.dumps(o, ensure_ascii=False)

def load_lecture(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def lecture_files():
    return sorted(f for f in os.listdir(LEC_DIR) if re.match(r'l\d\d\.py$', f))

# ------------------------------------------------------------------ البطاقات (صيغة مختصرة ← CARDS_DATA)
def _bounds(a, cur, seg):
    """حدّا بلوك (s, e) كلمات من seg نفسها، تُحاكي slice() في ilm-anki.js بالضبط."""
    w = seg.split()
    for k in range(min(2, len(w)), len(w) + 1):
        s = ' '.join(w[:min(k, len(w))]); e = ' '.join(w[-min(k, len(w)):])
        i = a.find(s, cur)
        if i < 0: continue
        j = a.find(e, i)
        if j < 0: continue
        if a[i:j + len(e)] == seg:
            return s, e, j + len(e)
    raise ValueError('تعذّر تحديد حدود البلوك: ' + seg[:60])

def card(c, lid):
    """c = dict(id, sec, lvl, pat, anchor, q, parts, src, focus, marks, review)
    parts: [("ans", "نص", {opts}), ("cols", ["طرف1","طرف2"]), ("steps", True|False, ["عنوان", ("عنوان","شرح"), …])]"""
    texts = []
    for p in c['parts']:
        if p[0] == 'cols': texts += p[1]
        elif p[0] == 'steps':
            for it in p[2]:
                texts += list(it) if isinstance(it, tuple) else [it]
        else: texts.append(p[1])
    a = ' '.join(t.strip() for t in texts)
    cur, blocks, first = 0, [], True
    for p in c['parts']:
        if p[0] == 'cols':
            parts = []
            for t in p[1]:
                s, e, cur = _bounds(a, cur, t.strip()); parts.append({'s': s, 'e': e})
            blocks.append({'type': 'cols', 'parts': parts})
        elif p[0] == 'steps':
            items = []
            for it in p[2]:
                if isinstance(it, tuple):
                    s, e, cur = _bounds(a, cur, it[0].strip()); ds, de, cur = _bounds(a, cur, it[1].strip())
                    items.append({'s': s, 'e': e, 'ds': ds, 'de': de})
                else:
                    s, e, cur = _bounds(a, cur, it.strip()); items.append({'s': s, 'e': e})
            blocks.append({'type': 'steps', 'seq': bool(p[1]), 'items': items})
        else:
            opts = dict(p[2]) if len(p) > 2 else {}
            s, e, cur = _bounds(a, cur, p[1].strip())
            b = {'type': p[0], 's': s, 'e': e}
            if first and c['pat'] in ('calm', 'quran', 'method') and p[0] not in ('edit',) and opts.get('core', True):
                b['core'] = True
            opts.pop('core', None); b.update(opts); blocks.append(b)
        first = False
    marks = [{'t': 'focus', 'w': w} for w in c.get('focus', [])] + c.get('marks', [])
    for m in marks:
        if m['w'] not in c['q'] and m['w'] not in a:
            raise ValueError('علامة غير موجودة في نص البطاقة %s: %s' % (c['id'], m['w']))
    return {'id': c['id'], 'sectionId': c['sec'], 'level': c['lvl'], 'anchor': c['anchor'], 'pattern': c['pat'],
            'q': c['q'], 'a': a, 'blocks': blocks, 'marks': marks, 'review': c.get('review', ''), 'src': c['src']}

def C(id, sec, lvl, pat, anchor, q, parts, src, focus=(), marks=(), review=''):
    return dict(id=id, sec=sec, lvl=lvl, pat=pat, anchor=anchor, q=q, parts=parts, src=src,
                focus=list(focus), marks=list(marks), review=review)

def Q(sec, question, options, correct, explanation):
    return dict(sectionId=sec, question=question, options=options, correctIndex=correct, explanation=explanation)

def N(text, note='', ex='', target='', kids=()):
    d = {'text': text, 'note': note}
    if ex: d['ex'] = ex
    if target: d['target'] = target
    d['children'] = list(kids)
    return d

# ------------------------------------------------------------------ الطبقة الدلالية في المتن (5-ب) — نص فقط، خارج الوسوم و«»
AYA_RE = re.compile(r'﴿[^﴾]*﴾')
def colorize_html(h, names):
    allnames = []
    for k, cls in (('sahabi', 'sem-name sem-sahabi'), ('scholar', 'sem-name sem-scholar'), ('name', 'sem-name')):
        for n in names.get(k, []): allnames.append((n, cls))
    allnames.sort(key=lambda x: -len(x[0]))
    nre = re.compile(r'(?<![ء-ي])([وفبل]?)(' + '|'.join(re.escape(n) for n, _ in allnames) + r')(?![ء-ي])') if allnames else None
    cmap = {n: c for n, c in allnames}
    out, pos = [], 0
    # نقسم إلى وسوم ونصوص
    parts = re.split(r'(<[^>]+>)', h)
    depth_skip = 0   # داخل span.sem-* أو script/style أو عنصر data-nosem
    stack = []
    for p in parts:
        if p.startswith('<'):
            m = re.match(r'<(/?)([a-zA-Z0-9]+)', p)
            if m:
                closing, tag = m.group(1) == '/', m.group(2).lower()
                void = tag in ('br', 'img', 'hr', 'input', 'meta', 'link') or p.endswith('/>')
                if not closing and not void:
                    skip = ('sem-' in p) or tag in ('script', 'style') or 'data-nosem' in p
                    stack.append(skip); depth_skip += skip
                elif closing and stack:
                    depth_skip -= stack.pop()
            out.append(p); continue
        if depth_skip or not p:
            out.append(p); continue
        # الآيات أولًا
        segs, last = [], 0
        for m in AYA_RE.finditer(p):
            segs.append(('t', p[last:m.start()])); segs.append(('a', m.group(0))); last = m.end()
        segs.append(('t', p[last:]))
        buf = []
        for kind, t in segs:
            if kind == 'a':
                buf.append('<span class="sem-aya">' + t + '</span>'); continue
            # تخطّي ما بين « » (أسماء كتب وكلام الشيخ)
            sub = re.split(r'(«[^»]*»)', t)
            for s in sub:
                if s.startswith('«') or not nre:
                    buf.append(s); continue
                buf.append(nre.sub(lambda m: m.group(1) + '<span class="' + cmap[m.group(2)] + '">' + m.group(2) + '</span>', s))
        out.append(''.join(buf))
    return ''.join(out)

# ------------------------------------------------------------------ الصور
def embed_images(h, lec_dir):
    def rep(m):
        name = m.group(1)
        p = os.path.join(HERE, 'img', name)
        ext = 'jpeg' if name.lower().endswith(('jpg', 'jpeg')) else 'png'
        with open(p, 'rb') as f: b = base64.b64encode(f.read()).decode()
        return 'data:image/%s;base64,%s' % (ext, b)
    return re.sub(r'\{\{img:([^}]+)\}\}', rep, h)

# ------------------------------------------------------------------ صندوق «ما أضافته المحاضرة» (ملحق السيرة 9)
def base_titles():
    ev = dict(re.findall(r'\{id:"(e\d+)", t:"([^"]+)"', open(os.path.join(ROOT, 'data', 'periods.js'), encoding='utf-8').read()))
    pp = dict(re.findall(r'\{id:"(\w+)",n:"([^"]+)"', open(os.path.join(ROOT, 'data', 'people.js'), encoding='utf-8').read()))
    return ev, pp

def contrib_summary(L):
    c = L.CONTRIB; ev, pp = base_titles()
    for e in c.get('events', []): ev[e['id']] = e['t']
    for p in c.get('people', []): pp[p['id']] = p['n']
    A = lambda h, t: '<a href="../index.html#%s">%s</a>' % (h, html.escape(t))
    g = []
    if c.get('events'): g.append(('أحداث جديدة في الخط الزمني', [A('ev=' + e['id'], e['t']) for e in c['events']]))
    touched = []
    for k in ('evRefs', 'evAdd', 'ben'):
        for x in c.get(k, []):
            if x['ev'] not in touched and x['ev'] not in [e['id'] for e in c.get('events', [])]: touched.append(x['ev'])
    if touched: g.append(('أحداث قائمة أُضيف لها مصدر أو سطر أو فائدة', [A('ev=' + e, ev.get(e, e)) for e in touched]))
    if c.get('people'): g.append(('شخصيات جديدة', [A('p=' + p['id'], p['n']) for p in c['people']]))
    fp = []
    for f in c.get('facts', []):
        if f['p'] not in fp: fp.append(f['p'])
    if fp: g.append(('شخصيات أُضيفت لها معلومات', [A('p=' + p, pp.get(p, p)) for p in fp]))
    nb = sum(len(e.get('ben', [])) for e in c.get('events', [])) + len(c.get('ben', []))
    nt = [t['n'] for t in c.get('tags', [])]
    out = ''.join('<div class="ct-g"><b>%s</b><div>%s</div></div>' % (h, ''.join(x)) for h, x in g)
    out += '<div class="ct-n">فوائد جديدة: %d%s · كل إضافة تحمل شارة «📚 ورد في» تفتح موضعها في هذه المحاضرة.</div>' % (nb, (' · هاشتاج جديد: ' + '، '.join(nt)) if nt else '')
    return out

# ------------------------------------------------------------------ الصفحة
def page(L, nav):
    lid, num = L.LECTURE_ID, L.NUM
    body = open(os.path.join(LEC_DIR, 'l%s_body.html' % num), encoding='utf-8').read()
    body = colorize_html(body, L.NAMES)
    body = embed_images(body, LEC_DIR)
    cards = [card(c, lid) for c in L.CARDS]
    quiz = []
    for i, q in enumerate(L.QUIZ, 1):
        d = dict(id='q%02d' % i); d.update(q); quiz.append(d)
    base = open(os.path.join(HERE, 'base.css'), encoding='utf-8').read()
    sec_css = '\n'.join('.p%d .sec-head{background:linear-gradient(135deg,var(--c%d),var(--c%db,var(--c%d)))}\n.p%d h3{border-color:var(--c%d);color:var(--c%d)}' % (i, i, i, i, i, i, i) for i in range(1, 13))
    toc_links = ''.join('<a href="#%s">%s</a>' % (s, t) for s, t, _ in L.SECTIONS)
    toc = ''.join('<a class="l" href="#%s"><b style="background:var(--c%d)">%s</b>%s</a>' % (s, i + 1, n, full) + ''.join('<a class="s" href="#%s">%s</a>' % (a, b) for a, b in L.SUBTOC.get(s, []))
                  for i, (s, n, full) in enumerate((x[0], x[2], L.SECTION_TITLES[x[0]]) for x in L.SECTIONS))
    prev_a = ('<a class="inv-link" href="%s"><span class="inv-day">→ السابق</span><span class="inv-ttl">%s</span></a>' % nav['prev']) if nav.get('prev') else '<span class="inv-disabled">لا سابق</span>'
    next_a = ('<a class="inv-link" href="%s"><span class="inv-day">التالي ←</span><span class="inv-ttl">%s</span></a>' % nav['next']) if nav.get('next') else '<span class="inv-disabled">لا تالٍ</span>'
    navrow = '<div class="inv-row">%s<a class="inv-link" href="../index.html#lessons"><span class="inv-day">⌂</span><span class="inv-ttl">دروس السيرة</span></a>%s</div>' % (prev_a, next_a)
    sec_filters = js({s: t for s, t, _ in L.SECTIONS})
    contrib = contrib_summary(L)
    H = []
    H.append('<!DOCTYPE html>\n<html lang="ar" dir="rtl">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">')
    H.append('<title>%s | %s</title>' % (html.escape(L.TITLE), html.escape(L.SERIES_LINE)))
    H.append('<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link href="https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,400&family=Cairo:wght@400;600;700;800&family=Reem+Kufi:wght@500;700&display=swap" rel="stylesheet">\n<link rel="stylesheet" href="../anki/final.css">')
    H.append('<style>\n' + base + '\n' + sec_css + '\n' + open(os.path.join(HERE, 'extra.css'), encoding='utf-8').read() + '\n</style>')
    H.append('<style id="identity">\n' + L.THEME + '\n</style>')
    H.append('</head>\n<body data-lecture-id="%s">' % lid)
    H.append('<div class="ai-note" role="note">⚠️ %s</div>' % AI_NOTE)
    pn = ''.join(('<a class="tb-pn" href="%s" title="%s">%s</a>' % (nav[k][0], html.escape(nav[k][1]), lab)) for k, lab in (('prev', '→ السابق'), ('next', 'التالي ←')) if nav.get(k))
    H.append('<div class="topbar"><div class="topbar-in"><div class="tb-title">%s — المحاضرة %s</div><div class="tb-links"><a href="../index.html#lessons">⌂ الدروس</a><a href="#orient">التوجيه</a>%s<a href="#cmap">الخريطة</a><a href="#anki">البطاقات</a>%s</div><div id="tb-study"></div></div><div class="progress" id="prog"></div><div class="ilm-nav-bar ilm-nav-top" hidden></div></div>' % (L.SHORT, num, toc_links, pn))
    H.append('<header class="cover"><div class="kicker">%s</div><div class="series">%s</div><h1>%s</h1><div class="sub">%s</div><div class="orn"><i></i><b>✦</b><i></i></div></header>' % (L.KICKER, L.SERIES_LINE, L.TITLE, L.SUBTITLE))
    H.append('<div class="wrap">')
    H.append('<div class="srcbar"><span>نوع المادة: تفريغ محاضرة</span><span>المسار: محاضرات (إعادة تنظيم بلا حذف)</span><span id="cards-count">بطاقات المراجعة</span><span>استمع للمحاضرة أولًا، ثم اقرأ الملف</span></div>')
    H.append(L.ORIENT_HTML)
    H.append('<div class="toc"><div class="ttl">محتويات الملف</div>%s<a class="l" href="#cmap"><b style="background:var(--night2)">🧠</b>الخريطة الذهنية للمحاضرة</a><a class="l" href="#serra-contrib"><b style="background:var(--night2)">⊕</b>ما أضافته المحاضرة إلى التطبيق</a><a class="l" href="#anki"><b style="background:var(--night2)">❈</b>بطاقات المراجعة</a></div>' % toc)
    H.append('</div>')
    H.append('<main class="wrap" data-ilm-highlight-zone>\n' + body + '\n</main>')
    H.append('<!-- الخريطة الذهنية الختامية (7-هـ/ج-ب) — خارج منطقة الهايلايت -->')
    H.append('<div class="cmap" id="cmap"><div class="cm-h">الخريطة الذهنية للمحاضرة</div><div class="cm-sub">خريطة منطقية من اليمين إلى اليسار: اضغط على أي عنوان يظهر شرحه ومثاله، وعلى الرقم الذي بجواره لطيّ الفرع أو فتحه. للتكبير: Ctrl مع عجلة الماوس، أو إصبعان على الهاتف. جرّب أن تطوي الفروع وتتذكّر ما تحتها قبل أن تفتحها.</div><div class="cm-frame" id="cm-frame"><iframe src="../mindmap.html?id=%s&amp;embed=1" title="الخريطة الذهنية للمحاضرة" loading="lazy"></iframe><button type="button" class="cm-touch" id="cm-touch">👆 اضغط هنا لتحريك الخريطة</button></div><div class="cm-tools"><a class="cm-full" href="../mindmap.html?id=%s">⛶ افتح الخريطة بملء الشاشة</a></div></div>' % (lid, lid))
    H.append('<!-- إضافات المحاضرة إلى التطبيق (ملحق السيرة 9) — خارج منطقة الهايلايت -->')
    H.append('<div class="wrap"><div class="contrib" id="serra-contrib"><div class="ct-h">ما أضافته هذه المحاضرة إلى «سِفر السيرة»</div><div class="ct-body" id="ct-body">%s</div></div></div>' % contrib)
    H.append('<div id="anki"><div class="wrap"><div class="ah">بطاقات المراجعة</div><div class="asub">راجعها بعد يومين من دراسة الملف · اضغط البطاقة لإظهار الجواب · ← → للتنقل</div><div class="filters" id="filters"></div><div class="ak" id="ak" role="button" tabindex="0"><div class="deckcap" id="ak-deck"></div><div id="ak-front"></div><div class="ak-back" id="ak-back"></div><div class="hint">اضغط لإظهار الجواب</div></div><div class="ctrl"><button type="button" id="ak-next" aria-label="التالي">←</button><div class="counter" id="ak-counter"></div><button type="button" id="ak-prev" aria-label="السابق">→</button></div><button class="dl" type="button" id="ak-dl">⬇ تحميل ملف Anki (TSV)</button><div class="dl-note">عند الاستيراد: نوع الملاحظة «أساسي» فقط، واترك خانة «وسم كل الملحوظات» فارغة — لكل بطاقة رزمتها ووسمها.</div></div></div>')
    H.append('<div class="wrap"><div class="ilm-nav-bar ilm-nav-bottom">%s</div></div>' % navrow)
    H.append('<footer><b>%s — المحاضرة %s: %s</b><br>%s<br>ملف دراسي مبني على تفريغ المحاضرة — أُعدّ بمساعدة الذكاء الاصطناعي، ويُرجى مراجعته</footer>' % (L.SHORT, num, L.TITLE, L.SERIES_LINE))
    H.append('<script src="../maps/seerah.js"></script>')
    H.append('<script>\n/* MAP_DATA: خريطة التوجيه (7-هـ/ج) + إحالة إلى الخريطة الختامية (7-هـ/ج-ب) */\nconst MAP_DATA = [' + js(dict(id='map' + num, sectionId='orient', center=L.ORIENT_MAP['center'], nodes=L.ORIENT_MAP['nodes'])) + ', (window.MOAD_MAPS || {})["%s"] || null];\n' % lid)
    H.append('/* QUIZ_DATA — أسئلة تثبيت الفهم (7-ب) */\nconst QUIZ_DATA = ' + js(quiz) + ';\n')
    H.append('/* أعلام البطاقات (5-ب/6) */\nconst ANKI_NAMES = ' + js(L.NAMES) + ';\n')
    H.append('/* CARDS_DATA — بطاقات Anki (9-ط) · يولّدها ويصدّرها ilm-anki.js (9-ص) */\nconst CARDS_DATA = [\n' + ',\n'.join(' ' + js(c) for c in cards) + '\n];\n</script>')
    H.append('<script>\n' + open(os.path.join(HERE, 'page.js'), encoding='utf-8').read().replace('__SEC__', sec_filters) + '\n</script>')
    H.append('<script src="../ilm-anki.js" data-series="%s" data-lecture="%s"></script>' % (L.ANKI_SERIES, num))
    H.append('<script>\n' + open(os.path.join(HERE, 'cards.js'), encoding='utf-8').read().replace('__SEC__', sec_filters) + '\n</script>')
    H.append('<script src="../ilm-study.js"></script>\n<script>IlmStudy.mountLecture("%s","seerah");</script>' % lid)
    H.append('<script src="../ilm-highlight.js" data-lecture-id="%s"></script>' % lid)
    H.append(open(os.path.join(HERE, 'serra-done.html'), encoding='utf-8').read())
    H.append('</body>\n</html>\n')
    return '\n'.join(H), cards, quiz

# ------------------------------------------------------------------ الملفات المجمّعة
def write_maps(lects):
    out = ['/* الخرائط الذهنية الختامية لسلسلة السيرة (د. راغب السرجاني) — المصدر الوحيد لبياناتها (آلية 5.13.1 — 7-هـ/ج-ب).',
           ' * ⚠️ ' + AI_NOTE, ' * يولّده tools/serra/build.py — لا يُعدَّل يدويًّا. */', 'window.MOAD_MAPS = window.MOAD_MAPS || {};']
    for L in lects:
        m = dict(title='المحاضرة %s — %s' % (L.NUM, L.TITLE), book='seerah', lecture='lessons/' + L.FILE, center=L.CMAP['center'], nodes=L.CMAP['nodes'])
        out.append('window.MOAD_MAPS["%s"] = %s;' % (L.LECTURE_ID, json.dumps(m, ensure_ascii=False, indent=1)))
    open(os.path.join(ROOT, 'maps', 'seerah.js'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')

def write_tests(lects):
    out = ['/* اختبارات محاضرات السيرة (آلية 5.13.1 — 7-ب-ب): 10 صح وخطأ + 10 اختر لكل محاضرة.',
           ' * ⚠️ ' + AI_NOTE, ' * يولّده tools/serra/build.py — لا يُعدَّل يدويًّا. */', 'window.MOAD_TESTS = window.MOAD_TESTS || {};']
    for L in lects:
        qs = [dict(q=q, tf=v, e=e) for q, v, e in L.TEST_TF] + [dict(q=q, o=o, c=c, e=e) for q, o, c, e in L.TEST_MC]
        out.append('window.MOAD_TESTS["%s"] = %s;' % (L.LECTURE_ID, json.dumps(dict(title='المحاضرة %s — %s' % (L.NUM, L.TITLE), questions=qs), ensure_ascii=False, indent=1)))
    open(os.path.join(ROOT, 'tests', 'seerah.js'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')

def write_sources(lects):
    sys.path.insert(0, HERE)
    import sources
    S = sources.SOURCES
    for L in lects:
        S['sergany']['items'][int(L.NUM)].update({'t': L.TITLE, 'id': L.LECTURE_ID, 'built': True})
    hdr = '/* سجل المصادر (ملحق السيرة 1) — يولّده tools/serra/build.py من tools/serra/sources.py — لا يُعدَّل يدويًّا. */\n'
    open(os.path.join(ROOT, 'data', 'sources.js'), 'w', encoding='utf-8').write(hdr + 'window.SERRA_SOURCES = ' + json.dumps(S, ensure_ascii=False, indent=1) + ';\n')

def write_contrib(lects):
    hdr = ('/* إضافات المحاضرات إلى التطبيق (ملحق السيرة 4) — يولّده tools/serra/build.py من ملفات المحاضرات — لا يُعدَّل يدويًّا.\n'
           '   ⚠️ ' + AI_NOTE + ' */\n')
    arr = []
    for L in lects:
        c = dict(L.CONTRIB); c['s'] = 'sergany'; c['l'] = int(L.NUM)
        arr.append(c)
    open(os.path.join(ROOT, 'data', 'contrib.js'), 'w', encoding='utf-8').write(hdr + 'window.SERRA_CONTRIB = ' + json.dumps(arr, ensure_ascii=False, indent=1) + ';\n')

# ------------------------------------------------------------------ تشغيل
def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    lects = [load_lecture(os.path.join(LEC_DIR, f)) for f in lecture_files()]
    sys.path.insert(0, HERE); import sources
    files = sources.lesson_files()
    for L in lects:
        if only and L.NUM not in only: continue
        n = int(L.NUM)
        nav = {}
        if n - 1 in files: nav['prev'] = (files[n - 1], sources.title(n - 1))
        if n + 1 in files: nav['next'] = (files[n + 1], sources.title(n + 1))
        h, cards, quiz = page(L, nav)
        open(os.path.join(ROOT, 'lessons', L.FILE), 'w', encoding='utf-8').write(h)
        print('✓ lessons/%s | %d KB | بطاقات %d | أسئلة %d' % (L.FILE, len(h.encode()) // 1024, len(cards), len(quiz)))
    write_maps(lects); write_tests(lects); write_sources(lects); write_contrib(lects)
    print('✓ maps/seerah.js · tests/seerah.js · data/sources.js · data/contrib.js')

if __name__ == '__main__':
    main()
