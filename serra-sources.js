/* =========================================================
   serra-sources.js — طبقة المصادر في «سِفر السيرة» (ملحق السيرة 1.0)
   1) يدمج إضافات المحاضرات (data/contrib.js) فوق البيانات الأساسية (data/*.js) دون تعديل نصها.
   2) يعطي كل فائدة معرّفًا ثابتًا من ترتيبها الأصلي (e1_b1 …) — والإضافات في آخر الحدث فقط.
   3) يحوّل الربط القديم (EV_LESSONS) إلى مواضع «غير مراجَعة» للدروس التي لم تُبنَ بعد،
      ويُسقطه للدروس المبنية (فمواضعها من contrib وحدها، مراجَعة).
   4) يرسم شارة «📚 ورد في (N)»: بالضغط تظهر السلاسل، وباختيار سلسلة تظهر محاضراتها روابطَ إلى القسم.
   يُحمَّل بعد data/*.js وقبل منطق التطبيق.
   ========================================================= */
(function () {
  'use strict';
  var S = window.SERRA_SOURCES || {}, CONTRIB = window.SERRA_CONTRIB || [];
  var EVI = {}, PI = {};
  PERIODS.forEach(function (p) { p.ev.forEach(function (e) { EVI[e.id] = e; }); });
  PEOPLE.forEach(function (p) { PI[p.id] = p; });

  /* 1) معرّفات ثابتة للفوائد الأصلية — قبل أي إضافة */
  PERIODS.forEach(function (p) { p.ev.forEach(function (e) {
    (e.ben || []).forEach(function (b, i) { if (!b.id) b.id = e.id + '_b' + (i + 1); });
    e.refs = e.refs || []; e.add = e.add || []; e.alt = e.alt || [];
  }); });
  PEOPLE.forEach(function (p) { p.facts = p.facts || []; p.alt = p.alt || []; p.refs = p.refs || []; });

  function ref(c, sec, v) { return { s: c.s, l: c.l, sec: sec || '', v: v == null ? 1 : v }; }
  var built = {};
  CONTRIB.forEach(function (c) { built[c.s + ':' + c.l] = 1; });

  /* 2) الربط القديم ← مواضع غير مراجَعة (للدروس غير المبنية فقط) */
  if (typeof EV_LESSONS !== 'undefined') Object.keys(EV_LESSONS).forEach(function (eid) {
    var e = EVI[eid]; if (!e) return;
    EV_LESSONS[eid].forEach(function (l) { if (!built['sergany:' + l]) e.refs.push({ s: 'sergany', l: l, sec: '', v: 0 }); });
  });

  /* 3) دمج الإضافات */
  CONTRIB.forEach(function (c) {
    (c.tags || []).forEach(function (t) { if (!TAGS.some(function (x) { return x.id === t.id; })) TAGS.push({ id: t.id, n: t.n, d: t.d }); });
    (c.kinds || []).forEach(function (k) { if (!KINDS[k.id]) KINDS[k.id] = { n: k.n, c: k.c }; });
    (c.people || []).forEach(function (p) {
      if (PI[p.id]) return;
      var np = { id: p.id, n: p.n, k: p.k, r: p.r, b: p.b || '', aka: p.aka || [], refs: [ref(c, p.sec)], alt: [],
        facts: (p.facts || []).map(function (f) { return { id: f.id, t: f.t, refs: [ref(c, f.sec)] }; }) };
      PEOPLE.push(np); PI[np.id] = np;
    });
    (c.facts || []).forEach(function (f) {
      var p = PI[f.p]; if (!p) return;
      var ex = p.facts.filter(function (x) { return x.id === f.id; })[0];
      if (ex) ex.refs.push(ref(c, f.sec)); else p.facts.push({ id: f.id, t: f.t, refs: [ref(c, f.sec)] });
    });
    (c.events || []).forEach(function (e) {
      if (EVI[e.id]) return;
      var per = PERIODS.filter(function (p) { return p.id === e.per; })[0]; if (!per) return;
      var ne = { id: e.id, t: e.t, d: e.d, s: e.s, n: e.n, g: e.g, src: e.src, ppl: e.ppl || [], refs: [ref(c, e.sec)], add: [], alt: [],
        ben: (e.ben || []).map(function (b) { return { id: b.id, t: b.t, tags: b.tags, refs: [ref(c, b.sec)] }; }) };
      var ids = per.ev.map(function (x) { return x.id; });
      var pos = e.before ? ids.indexOf(e.before) : (ids.indexOf(e.after) < 0 ? -1 : ids.indexOf(e.after) + 1);
      per.ev.splice(pos < 0 ? per.ev.length : pos, 0, ne); EVI[ne.id] = ne;
    });
    (c.evRefs || []).forEach(function (r) { var e = EVI[r.ev]; if (e) e.refs.push(ref(c, r.sec)); });
    (c.pRefs || []).forEach(function (r) { var p = PI[r.p]; if (p) p.refs.push(ref(c, r.sec)); });
    (c.evAdd || []).forEach(function (a) {
      var e = EVI[a.ev]; if (!e) return;
      var ex = e.add.filter(function (x) { return x.id === a.id; })[0];
      if (ex) ex.refs.push(ref(c, a.sec)); else e.add.push({ id: a.id, t: a.t, refs: [ref(c, a.sec)] });
    });
    (c.ben || []).forEach(function (b) {
      var e = EVI[b.ev]; if (!e) return;
      var ex = e.ben.filter(function (x) { return x.id === b.id; })[0];
      if (ex) { ex.refs = ex.refs || []; ex.refs.push(ref(c, b.sec)); }
      else e.ben.push({ id: b.id, t: b.t, tags: b.tags || [], refs: [ref(c, b.sec)] });
    });
    (c.benRefs || []).forEach(function (r) {
      Object.keys(EVI).forEach(function (k) { (EVI[k].ben || []).forEach(function (b) { if (b.id === r.ben) { b.refs = b.refs || []; b.refs.push(ref(c, r.sec)); } }); });
    });
    (c.alt || []).forEach(function (a) {
      var host = EVI[a.on] || PI[a.on]; if (!host) return;
      host.alt.push({ id: a.id, t: a.t, views: a.views.map(function (v) { return { t: v.t, refs: [ref(c, v.sec)] }; }) });
    });
  });

  /* ---------- الواجهة ---------- */
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var uid = 0;
  function group(refs) {
    var g = {};
    (refs || []).forEach(function (r) { (g[r.s] = g[r.s] || []).push(r); });
    return g;
  }
  function count(refs) {
    var seen = {}; (refs || []).forEach(function (r) { seen[r.s + ':' + r.l + ':' + r.sec] = 1; }); return Object.keys(seen).length;
  }
  function badge(refs) {
    refs = refs || []; if (!refs.length) return '';
    var id = 'rf' + (++uid), g = group(refs), keys = Object.keys(g);
    var series = keys.map(function (k) {
      var src = S[k] || { n: k, short: k, items: {} }, seen = {};
      var lect = g[k].filter(function (r) { var x = r.l + ':' + r.sec; if (seen[x]) return false; seen[x] = 1; return true; })
        .sort(function (a, b) { return a.l - b.l; }).map(function (r) {
          var it = (src.items || {})[r.l] || {}, href = it.f ? it.f + (r.sec ? '#' + r.sec : '') : '';
          var lab = 'المحاضرة ' + (r.l < 10 ? '0' + r.l : r.l) + (it.t ? ' — ' + it.t : '');
          return (href ? '<a class="rf-l" href="' + esc(href) + '">' + esc(lab) + '</a>' : '<span class="rf-l">' + esc(lab) + '</span>') +
            (r.v === 0 ? '<span class="rf-v" title="ربط قديم بالفترة، يُراجَع عند بناء المحاضرة">غير مراجَع</span>' : '');
        }).join('');
      var n = Object.keys(seen).length;
      return '<div class="rf-s"><button type="button" class="rf-sb" data-rf-s>' + esc(src.n) + ' <b>' + n + '</b></button><div class="rf-ls">' + lect + '</div></div>';
    }).join('');
    return '<span class="rf"><button type="button" class="rf-b" data-rf="' + id + '" title="أين ورد هذا في دروسك">📚 ورد في <b>' + count(refs) + '</b></button><span class="rf-pop" id="' + id + '" hidden>' + series + '</span></span>';
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-rf]');
    if (b) { e.preventDefault(); e.stopPropagation(); var p = document.getElementById(b.getAttribute('data-rf')); if (p) { p.hidden = !p.hidden; if (!p.hidden) { var ss = p.querySelectorAll('.rf-s'); if (ss.length === 1) ss[0].classList.add('on'); } } return; }
    var s = e.target.closest('[data-rf-s]');
    if (s) { e.preventDefault(); e.stopPropagation(); s.parentNode.classList.toggle('on'); }
  }, true);

  /* «ذُكر في» للشخصية: من مواضعها ومعلوماتها ومن الأحداث التي هي فيها */
  function personRefs(p) {
    var r = (p.refs || []).slice();
    (p.facts || []).forEach(function (f) { r = r.concat(f.refs || []); });
    PERIODS.forEach(function (pp) { pp.ev.forEach(function (e) { if ((e.ppl || []).indexOf(p.id) > -1) r = r.concat((e.refs || []).filter(function (x) { return x.v !== 0; })); }); });
    return r;
  }

  var css = document.createElement('style');
  css.textContent = [
    '.rf{display:inline-block;position:relative;vertical-align:middle;margin-inline-start:6px}',
    '.rf-b{font:inherit;font-size:12px;line-height:1.5;padding:1px 9px;border-radius:999px;border:1px solid var(--line);background:transparent;color:var(--gold);cursor:pointer;white-space:nowrap}',
    '.rf-b b{font-weight:800}',
    '.rf-pop{display:block;margin-top:6px;min-width:240px;max-width:min(92vw,420px);padding:8px;border:1px solid var(--line);border-radius:12px;background:var(--lapis-800);box-shadow:0 8px 24px rgba(0,0,0,.25);text-align:right;white-space:normal}',
    '.rf-pop[hidden]{display:none}',
    '.rf-sb{display:flex;justify-content:space-between;gap:8px;width:100%;font:inherit;font-size:13px;font-weight:700;padding:5px 8px;border:0;border-radius:8px;background:var(--lapis-850);color:var(--ivory);cursor:pointer;text-align:right}',
    '.rf-ls{display:none;padding:4px 6px 2px}.rf-s.on .rf-ls{display:block}',
    '.rf-l{display:block;font-size:13px;line-height:1.8;color:var(--ivory);text-decoration:underline;text-decoration-color:var(--gold-dim)}',
    '.rf-v{display:inline-block;font-size:11px;color:var(--muted);border:1px dashed var(--line);border-radius:999px;padding:0 7px;margin:0 4px 4px}',
    '.addl{list-style:none;margin:10px 0 0;padding:0}.addl li{position:relative;padding:8px 12px;margin:6px 0;border-inline-start:3px solid var(--gold-dim);background:var(--lapis-850);border-radius:8px;line-height:1.9}',
    '.altbox{margin-top:10px;padding:10px 12px;border:1px dashed var(--amber);border-radius:10px}.altbox h6{margin:0 0 6px;font-size:13px;color:var(--amber)}'
  ].join('\n');
  document.head.appendChild(css);

  window.SerraRefs = { badge: badge, count: count, personRefs: personRefs, esc: esc,
    addList: function (items) { return items && items.length ? '<ul class="addl">' + items.map(function (a) { return '<li>' + esc(a.t) + ' ' + badge(a.refs) + '</li>'; }).join('') + '</ul>' : ''; },
    altList: function (alts) { return (alts || []).map(function (a) { return '<div class="altbox"><h6>اختلاف بين المصادر: ' + esc(a.t) + '</h6>' + a.views.map(function (v) { return '<div>• ' + esc(v.t) + ' ' + badge(v.refs) + '</div>'; }).join('') + '</div>'; }).join(''); }
  };
})();
