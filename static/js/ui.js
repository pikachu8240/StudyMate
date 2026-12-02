/* Count-up numbers, progress rings and bars of the home page; the date in the interface language. */
(function () {
  // every card / KPI of every page fades in one after the other
  var i = 1;
  document.querySelectorAll('main .card, main .kpi, main .result').forEach(function (el) {
    if (el.classList.contains('fade') || el.closest('.fade') || el.classList.contains('center-box')) return;
    el.classList.add('fade'); el.style.setProperty('--i', Math.min(i++, 6));
  });
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('[data-count]').forEach(function (el) {
    var to = parseInt(el.dataset.count, 10) || 0, t0 = null;
    if (reduce || to === 0) { el.textContent = to; return; }
    function step(ts) { if (!t0) t0 = ts; var k = Math.min(1, (ts - t0) / 900); el.textContent = Math.round(to * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(step); }
    requestAnimationFrame(step);
  });
  setTimeout(function () {
    document.querySelectorAll('.ring[data-p]').forEach(function (r) { r.style.setProperty('--p', r.dataset.p); });
    document.querySelectorAll('.fill[data-w]').forEach(function (f) { f.style.width = f.dataset.w + '%'; });
    document.querySelectorAll('.bar i[data-h]').forEach(function (f) { f.style.height = f.dataset.h + '%'; });
  }, 120);
  var d = document.getElementById('today');
  if (d) {
    var loc = document.documentElement.lang === 'ar' ? 'ar-EG' : 'en-GB';
    var tick = function () {
      try {
        var n = new Date();
        d.textContent = n.toLocaleDateString(loc, {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'}) + ' · ' +
                        n.toLocaleTimeString(loc === 'ar-EG' ? 'ar-EG' : 'en-US', {hour: 'numeric', minute: '2-digit', second: '2-digit', hour12: (function () { try { return (JSON.parse(localStorage.getItem('studymate-prefs') || '{}').clock || '12') !== '24'; } catch (e) { return true; } })()});
      } catch (e) {}
    };
    tick(); setInterval(tick, 1000);
  }
})();


/* course dropdown */
(function () {
  document.querySelectorAll('[data-cmenu]').forEach(function (m) {
    var btn = m.querySelector('.cmenu-btn'), panel = m.querySelector('.cmenu-panel'), q = m.querySelector('.cmenu-search');
    function set(open) { panel.hidden = !open; m.classList.toggle('open', open); btn.setAttribute('aria-expanded', open ? 'true' : 'false'); if (open && q) q.focus(); }
    btn.addEventListener('click', function (e) { e.stopPropagation(); set(panel.hidden); });
    document.addEventListener('click', function (e) { if (!m.contains(e.target)) set(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') set(false); });
    if (q) q.addEventListener('input', function () {
      var v = q.value.trim().toLowerCase();
      m.querySelectorAll('.cmenu-item').forEach(function (a) { a.style.display = (!v || a.dataset.name.indexOf(v) > -1) ? '' : 'none'; });
    });
  });
})();


/* upload progress: every form with a file field shows a progress bar, then "reading the file" while the server works */
(function () {
  var L = document.documentElement.lang === 'ar'
    ? {up: 'جاري رفع الملف…', read: 'اكتمل الرفع، جاري قراءة الملف…', keep: 'من فضلك متقفلش الصفحة.', err: 'فشل الرفع. جرّب تاني.', file: 'ملف'}
    : {up: 'Uploading…', read: 'Upload finished, reading the file…', keep: 'Please keep this page open.', err: 'Upload failed. Please try again.', file: 'file'};
  document.querySelectorAll('form[enctype="multipart/form-data"]').forEach(function (f) {
    if (f.hasAttribute('data-noprogress') || !window.XMLHttpRequest || !window.FormData) return;
    f.addEventListener('submit', function (e) {
      var files = f.querySelectorAll('input[type=file]'), has = false;
      files.forEach(function (i) { if (i.files && i.files.length) has = true; });
      if (!has || (f.checkValidity && !f.checkValidity())) return;
      e.preventDefault();
      var box = document.createElement('div'); box.className = 'up-overlay'; box.setAttribute('role', 'status');
      box.innerHTML = '<div class="up-card"><div class="up-spin"></div><b class="up-t"></b><div class="up-bar"><i></i></div><small class="up-p"></small><small>' + L.keep + '</small></div>';
      document.body.appendChild(box);
      var t = box.querySelector('.up-t'), bar = box.querySelector('i'), pct = box.querySelector('.up-p');
      t.textContent = L.up;
      f.querySelectorAll('button[type=submit]').forEach(function (b) { b.disabled = true; });
      var fd = new FormData(f);
      if (e.submitter && e.submitter.name) fd.append(e.submitter.name, e.submitter.value);
      var x = new XMLHttpRequest();
      x.open((f.getAttribute('method') || 'post').toUpperCase(), f.getAttribute('action') || location.href);   // not f.action: a field named "action" shadows it
      x.upload.onprogress = function (ev) {
        if (!ev.lengthComputable) return;
        var p = Math.round(ev.loaded / ev.total * 100); bar.style.width = p + '%';
        pct.textContent = p + '%  (' + (ev.loaded / 1048576).toFixed(1) + ' / ' + (ev.total / 1048576).toFixed(1) + ' MB)';
        if (p >= 100) t.textContent = L.read;
      };
      x.onload = function () {
        try { history.replaceState(null, '', x.responseURL || location.href); } catch (er) {}
        document.open(); document.write(x.responseText); document.close();
      };
      x.onerror = function () { box.remove(); f.querySelectorAll('button[type=submit]').forEach(function (b) { b.disabled = false; }); alert(L.err); };
      x.send(fd);
    });
  });
})();


/* quick search: Ctrl K, "/" or the magnifier opens a box that jumps to any page or section of the site */
(function () {
  var box = document.getElementById('qs'), data = document.getElementById('qsData');
  if (!box || !data) return;
  var items = [], input = document.getElementById('qsInput'), list = document.getElementById('qsList'), btn = document.getElementById('qsBtn'), cur = 0, shown = [];
  try { items = JSON.parse(data.textContent); } catch (e) {}
  var NONE = document.documentElement.lang === 'ar' ? 'مفيش نتايج.' : 'Nothing found.';
  function norm(s) { return (s || '').toLowerCase().replace(/[\u064b-\u065f]/g, '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه'); }
  function render() {
    var q = norm(input.value).trim().split(/\s+/).filter(Boolean);
    shown = items.map(function (it) {
      var hay = norm(it.t + ' ' + it.k), title = norm(it.t), score = 0;
      for (var i = 0; i < q.length; i++) { if (hay.indexOf(q[i]) < 0) return null; score += title.indexOf(q[i]) === 0 ? 3 : title.indexOf(q[i]) > -1 ? 2 : 1; }
      return {it: it, score: score};
    }).filter(Boolean).sort(function (a, b) { return b.score - a.score; }).slice(0, 9).map(function (x) { return x.it; });
    cur = 0; list.innerHTML = '';
    if (!shown.length) { var li = document.createElement('li'); li.className = 'qs-none'; li.textContent = NONE; list.appendChild(li); return; }
    shown.forEach(function (it, n) {
      var li = document.createElement('li'), a = document.createElement('a');
      li.setAttribute('role', 'option'); if (n === 0) li.className = 'on';
      a.href = it.u; a.innerHTML = '<span class="qs-ic"></span><span class="qs-t"></span>';
      a.firstChild.innerHTML = it.i; a.lastChild.textContent = it.t;
      li.appendChild(a); list.appendChild(li);
    });
  }
  function mark() { list.querySelectorAll('li').forEach(function (li, n) { li.classList.toggle('on', n === cur); }); var on = list.querySelector('li.on'); if (on && on.scrollIntoView) on.scrollIntoView({block: 'nearest'}); }
  function open() { box.hidden = false; input.value = ''; render(); input.focus(); }
  function close() { box.hidden = true; }
  if (btn) btn.addEventListener('click', open);
  box.addEventListener('mousedown', function (e) { if (e.target === box) close(); });
  input.addEventListener('input', render);
  input.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') { e.preventDefault(); cur = Math.min(shown.length - 1, cur + 1); mark(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); cur = Math.max(0, cur - 1); mark(); }
    else if (e.key === 'Enter' && shown[cur]) { e.preventDefault(); location.href = shown[cur].u; }
    else if (e.key === 'Escape') close();
  });
  document.addEventListener('keydown', function (e) {
    var tag = (document.activeElement && document.activeElement.tagName) || '';
    if ((e.key === 'k' && (e.ctrlKey || e.metaKey)) || (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(tag) && !(document.activeElement && document.activeElement.isContentEditable))) { e.preventDefault(); box.hidden ? open() : close(); }
    else if (e.key === 'Escape' && !box.hidden) close();
  });
})();

/* ---- tabs: show one panel at a time (.tabbar buttons [data-tab] + panels [data-tabpanel]); remembers the choice in the address (#id) ---- */
(function () {
  var bar = document.querySelector('.tabbar'); if (!bar) return;
  var btns = [].slice.call(bar.querySelectorAll('[data-tab]')), panels = [].slice.call(document.querySelectorAll('[data-tabpanel]'));
  function show(id, keep) {
    if (!panels.some(function (p) { return p.dataset.tabpanel === id; })) id = btns[0] && btns[0].dataset.tab;
    panels.forEach(function (p) { p.hidden = p.dataset.tabpanel !== id; });
    btns.forEach(function (b) { var on = b.dataset.tab === id; b.setAttribute('aria-selected', on ? 'true' : 'false'); b.classList.toggle('on', on); });
    if (!keep && history.replaceState) history.replaceState(null, '', '#' + id);
  }
  btns.forEach(function (b) { b.addEventListener('click', function () { show(b.dataset.tab); }); });
  window.addEventListener('hashchange', function () { show(location.hash.slice(1), true); });
  show(location.hash.slice(1), true);
})();

/* ---- themed dropdown: replaces the browser's own select list with one that matches the site.
   data-search adds a search box (long lists); data-add="LABEL" adds a last item with value "__add__";
   dispatch 'fsel:refresh' on the select after changing its options. ---- */
(function () {
  var CH = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';
  document.querySelectorAll('select[data-fancy], .st-wrap select').forEach(function (sel) {
    if (sel.dataset.done) return; sel.dataset.done = '1';
    var w = document.createElement('div'); w.className = 'fsel';
    var b = document.createElement('button'); b.type = 'button'; b.className = 'fsel-b'; b.setAttribute('aria-haspopup', 'listbox');
    var ul = document.createElement('ul'); ul.className = 'fsel-p'; ul.setAttribute('role', 'listbox'); ul.hidden = true;
    sel.parentNode.insertBefore(w, sel); w.appendChild(sel); w.appendChild(b); w.appendChild(ul); sel.classList.add('fsel-native'); sel.tabIndex = -1;
    var q = null;
    function paint() {
      var o = sel.options[sel.selectedIndex]; b.innerHTML = '<span></span>' + CH; b.firstChild.textContent = o ? o.text : '';
      [].forEach.call(ul.querySelectorAll('li[data-i]'), function (li) { li.classList.toggle('on', +li.dataset.i === sel.selectedIndex); });
    }
    function build() {
      ul.innerHTML = ''; q = null;
      if (sel.dataset.search && sel.options.length > 8) {
        var qi = document.createElement('li'); qi.className = 'fsel-q'; q = document.createElement('input'); q.type = 'search'; q.placeholder = sel.dataset.search; q.setAttribute('aria-label', sel.dataset.search);
        qi.appendChild(q); ul.appendChild(qi);
        q.addEventListener('click', function (e) { e.stopPropagation(); });
        q.addEventListener('input', function () { var v = q.value.trim().toLowerCase(); [].forEach.call(ul.querySelectorAll('li[data-i]'), function (li) { li.hidden = !!v && li.textContent.toLowerCase().indexOf(v) < 0 && !li.classList.contains('fsel-add'); }); });
      }
      [].forEach.call(sel.options, function (o, i) {
        var li = document.createElement('li'); li.setAttribute('role', 'option'); li.dataset.i = i; li.textContent = o.text; if (o.value === '__add__') li.className = 'fsel-add';
        li.addEventListener('click', function () { sel.selectedIndex = i; sel.dispatchEvent(new Event('change', {bubbles: true})); ul.hidden = true; paint(); });
        ul.appendChild(li);
      });
      paint();
    }
    b.addEventListener('click', function (e) { e.stopPropagation(); var open = ul.hidden; document.querySelectorAll('.fsel-p').forEach(function (x) { x.hidden = true; }); ul.hidden = !open; if (!ul.hidden && q) { q.value = ''; q.dispatchEvent(new Event('input')); setTimeout(function () { q.focus(); }, 30); } });
    document.addEventListener('click', function () { ul.hidden = true; });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') ul.hidden = true; });
    sel.addEventListener('fsel:refresh', build); sel.addEventListener('change', paint);
    build();
  });
})();

/* ---- chart bars: the number shows on the bar itself (no black browser tooltip) ---- */
(function () {
  function lift(el, bar) { var t = el.getAttribute('title'); if (!t) return; bar.setAttribute('data-val', t); el.removeAttribute('title'); }
  document.querySelectorAll('.chart .bar i[title]').forEach(function (i) { lift(i, i); });
  document.querySelectorAll('.vis-hours > div[title]').forEach(function (d) { var i = d.querySelector('i'); if (i) lift(d, i); });
})();
