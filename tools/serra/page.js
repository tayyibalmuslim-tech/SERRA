/* ===== رسم خريطة التوجيه ===== */
(function(){
  var M = MAP_DATA[0], box = document.getElementById('mindmap'); if(!box) return;
  var c = document.createElement('div'); c.className = 'mm-center'; c.textContent = M.center; box.appendChild(c);
  var br = document.createElement('div'); br.className = 'mm-branches';
  M.nodes.forEach(function(n, i){
    var row = document.createElement('div'); row.className = 'mm-node mm-n' + (i + 1);
    row.style.borderRightColor = 'var(--c' + (i + 1) + ')';
    var a = document.createElement('a'); a.href = '#' + n.target; a.className = 'mm-main'; a.textContent = n.text; row.appendChild(a);
    (n.children || []).forEach(function(k){
      var s = document.createElement('a'); s.href = '#' + k.target; s.className = 'mm-kid'; s.textContent = k.text; row.appendChild(s);
    });
    br.appendChild(row);
  });
  box.appendChild(br);
})();

/* ===== الخريطة الختامية: التحريك على اللمس بعد الضغط ===== */
(function(){
  var f = document.getElementById('cm-frame'), t = document.getElementById('cm-touch');
  if(!f || !t) return;
  t.addEventListener('click', function(){ f.classList.add('live'); });
  document.addEventListener('touchstart', function(e){ if(!f.contains(e.target)) f.classList.remove('live'); }, {passive:true});
})();

/* ===== رسم الأسئلة (event delegation، بلا تخزين) ===== */
(function(){
  document.querySelectorAll('.qz[data-section]').forEach(function(box){
    var sec = box.getAttribute('data-section');
    var items = QUIZ_DATA.filter(function(q){ return q.sectionId === sec; });
    var head = document.createElement('div'); head.className = 'qz-head';
    var t = document.createElement('div'); t.className = 'qz-title'; t.textContent = '✦ تثبيت الفهم';
    var sc = document.createElement('div'); sc.className = 'qz-score'; sc.textContent = 'النتيجة: 0 / ' + items.length;
    head.appendChild(t); head.appendChild(sc); box.appendChild(head);
    items.forEach(function(q){
      var it = document.createElement('div'); it.className = 'qz-item'; it.dataset.id = q.id;
      var qq = document.createElement('div'); qq.className = 'qz-q'; qq.textContent = q.question; it.appendChild(qq);
      q.options.forEach(function(o, i){
        var b = document.createElement('button'); b.type = 'button'; b.className = 'qz-opt'; b.dataset.i = i; b.textContent = o; it.appendChild(b);
      });
      var ex = document.createElement('div'); ex.className = 'qz-exp'; ex.textContent = q.explanation; it.appendChild(ex);
      var rt = document.createElement('button'); rt.type = 'button'; rt.className = 'qz-retry'; rt.textContent = 'أعد المحاولة'; it.appendChild(rt);
      box.appendChild(it);
    });
    function score(){ sc.textContent = 'النتيجة: ' + box.querySelectorAll('.qz-item.right').length + ' / ' + items.length; }
    box.addEventListener('click', function(e){
      var el = e.target, it = el.closest('.qz-item'); if(!it) return;
      var q = QUIZ_DATA.find(function(x){ return x.id === it.dataset.id; });
      if(el.classList.contains('qz-opt') && !it.classList.contains('done')){
        var i = +el.dataset.i;
        el.classList.add(i === q.correctIndex ? 'ok' : 'no');
        if(i !== q.correctIndex) it.querySelectorAll('.qz-opt')[q.correctIndex].classList.add('ok');
        it.classList.add('done'); if(i === q.correctIndex) it.classList.add('right');
        score();
      } else if(el.classList.contains('qz-retry')){
        it.classList.remove('done', 'right');
        it.querySelectorAll('.qz-opt').forEach(function(b){ b.classList.remove('ok', 'no'); });
        score();
      }
    });
  });
})();

/* ===== شريط التقدم ===== */
window.addEventListener('scroll', function(){
  var h = document.documentElement;
  document.getElementById('prog').style.width = (h.scrollTop / (h.scrollHeight - h.clientHeight) * 100) + '%';
});

/* ===== زرّا «📝 اختبار» و«🧠 خريطة» خارج منطقة السحب في الشريط العلوي ===== */
(function(){
  function study(){var r=document.querySelector('.topbar .ilm-nav-top .ist-row'),dst=document.getElementById('tb-study');if(!r||!dst)return;dst.innerHTML='';dst.appendChild(r);}
  function run(){study();var tb=document.querySelector('.topbar');if(tb&&window.MutationObserver)new MutationObserver(study).observe(tb,{childList:true,subtree:true});}
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',run);else run();
})();
