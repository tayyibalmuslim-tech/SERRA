/* ===== واجهة البطاقات: العرض والتصدير من ilm-anki.js وحدها (9-ص) ===== */
(function(){
  var SEC = __SEC__;
  var filter = '', idx = 0, ak = document.getElementById('ak');
  function view(){ return filter ? CARDS_DATA.filter(function(c){ return c.sectionId === filter; }) : CARDS_DATA; }
  function render(){
    var v = view(); if(!v.length) return;
    if(idx >= v.length) idx = 0; if(idx < 0) idx = v.length - 1;
    var c = v[idx];
    ak.classList.remove('on');
    document.getElementById('ak-deck').textContent = 'الرزمة: ' + ILM_ANKI.deck(c) + ' · ' + ILM_ANKI.tags(c);
    document.getElementById('ak-front').innerHTML = ILM_ANKI.front(c);
    document.getElementById('ak-back').innerHTML = ILM_ANKI.back(c);
    document.getElementById('ak-counter').textContent = (idx + 1) + ' / ' + v.length;
  }
  function go(d){ idx += d; render(); }
  var fb = document.getElementById('filters');
  function mk(key, label){
    var b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.dataset.f = key;
    b.addEventListener('click', function(){ filter = key; idx = 0; fb.querySelectorAll('button').forEach(function(x){ x.classList.toggle('on', x.dataset.f === key); }); render(); });
    fb.appendChild(b); return b;
  }
  mk('', 'الكل (' + CARDS_DATA.length + ')').classList.add('on');
  Object.keys(SEC).forEach(function(k){ mk(k, SEC[k] + ' (' + CARDS_DATA.filter(function(c){ return c.sectionId === k; }).length + ')'); });
  ak.addEventListener('click', function(e){ if(e.target.closest('a')) return; ak.classList.toggle('on'); });
  ak.addEventListener('keydown', function(e){ if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); ak.classList.toggle('on'); } });
  document.getElementById('ak-next').addEventListener('click', function(){ go(1); });
  document.getElementById('ak-prev').addEventListener('click', function(){ go(-1); });
  document.getElementById('ak-dl').addEventListener('click', function(){
    try { ILM_ANKI.download(CARDS_DATA); } catch(err){ alert(err.message); }
  });
  document.addEventListener('keydown', function(e){
    var t = e.target && e.target.tagName; if(t === 'INPUT' || t === 'TEXTAREA' || t === 'SELECT') return;
    if(e.key === 'ArrowLeft') go(1); if(e.key === 'ArrowRight') go(-1);
  });
  document.getElementById('cards-count').textContent = CARDS_DATA.length + ' بطاقة مراجعة';
  render();
})();
