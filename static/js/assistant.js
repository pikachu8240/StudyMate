/* Chat assistant: sends one message to /assistant and shows the answer with buttons that open the page. */
(function () {
  var C = window.STUDYMATE_AS, fab = document.getElementById('asFab'), panel = document.getElementById('asPanel');
  if (!C || !fab || !panel) return;
  var log = document.getElementById('asLog'), form = document.getElementById('asForm'), input = document.getElementById('asInput'),
      chips = document.getElementById('asChips'), busy = false, lastQ = '';
  var AR = (document.documentElement.lang || '') === 'ar', FB = {url: C.fb || '/assistant/feedback', label: AR ? '👎 الرد ده غلط' : '👎 Wrong answer', thanks: AR ? 'شكرًا، هنراجعه' : 'Thanks, we will review it'};

  var loaded = false, hello = log.innerHTML;
  function load() {                                   // the saved conversation comes back after a reload or on another page
    if (loaded) return; loaded = true;
    fetch(C.hist, {credentials: 'same-origin'}).then(function (r) { return r.json(); }).then(function (j) {
      if (!j || !j.ok || !j.messages.length) return;
      chips.hidden = true;
      j.messages.forEach(function (m) { if (m.who === 'me') lastQ = m.text; add(m.text, m.who === 'me' ? 'me' : 'bot', m.actions); });
    }).catch(function () {});
  }
  function open(on) {
    panel.hidden = !on; fab.setAttribute('aria-expanded', on ? 'true' : 'false'); fab.classList.toggle('on', on);
    try { sessionStorage.setItem('as-open', on ? '1' : '0'); } catch (e) {}
    if (on) { load(); setTimeout(function () { input.focus(); log.scrollTop = log.scrollHeight; }, 50); }
  }
  document.getElementById('asNew').addEventListener('click', function () {
    if (!confirm(C.ask_clear)) return;
    fetch(C.clear, {method: 'POST', credentials: 'same-origin'}).finally(function () { log.innerHTML = hello; chips.hidden = false; input.focus(); });
  });
  fab.addEventListener('click', function () { open(panel.hidden); });
  document.getElementById('asClose').addEventListener('click', function () { open(false); fab.focus(); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !panel.hidden) { open(false); fab.focus(); } });

  function add(text, who, actions) {
    var m = document.createElement('div'); m.className = 'as-msg ' + who; m.textContent = text;     // text only: never HTML
    if (actions && actions.length) {
      var row = document.createElement('div'); row.className = 'as-acts';
      actions.forEach(function (a) {
        var el;
        if (a.post) {                                                     // Monitor: approve / drop a prepared reminder
          el = document.createElement('button'); el.type = 'button';
          el.addEventListener('click', function () {
            row.querySelectorAll('button').forEach(function (b) { b.disabled = true; });
            fetch(a.post, {method: 'POST', credentials: 'same-origin'}).then(function (r) { return r.json(); })
              .then(function (j) { add((j && j.answer) || C.err, 'bot'); }).catch(function () { add(C.err, 'bot'); });
          });
          el.classList.add('post');
        } else if (a.say) {                                               // a button that sends a ready sentence
          el = document.createElement('button'); el.type = 'button';
          el.addEventListener('click', function () { send(a.say); });
        } else if (a.url) { el = document.createElement('a'); el.href = a.url; }
        else {
          if (a.click && !document.querySelector(a.click)) return;           // the button does not exist for this person
          el = document.createElement('button'); el.type = 'button';
          el.addEventListener('click', function () { var t = document.querySelector(a.click); if (t) { open(false); t.click(); } });
        }
        el.className = 'btn teal as-act' + (a.post ? ' post' : ''); el.textContent = a.label; row.appendChild(el);
      });
      if (row.childNodes.length) m.appendChild(row);
    }
    if (who === 'bot' && lastQ && text) {                                   // "this answer is wrong": anonymous, goes to the admin's care-model page
      var q0 = lastQ, fb = document.createElement('button'); fb.type = 'button'; fb.className = 'as-fb'; fb.textContent = FB.label;
      fb.addEventListener('click', function () {
        fb.disabled = true; fb.textContent = FB.thanks;
        fetch(FB.url, {method: 'POST', credentials: 'same-origin', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({q: q0, answer: text})}).catch(function () {});
      });
      m.appendChild(fb);
    }
    log.appendChild(m); log.scrollTop = log.scrollHeight; return m;
  }

  function steps(list) {                              // layer 2: what the agent did, one small card per step
    var box = document.createElement('div'); box.className = 'as-steps';
    list.forEach(function (s, i) {
      var c = document.createElement('div'); c.className = 'as-step' + (s.ok ? '' : ' bad'); c.style.animationDelay = (i * 0.12) + 's';
      var n = document.createElement('i'); n.textContent = s.ok ? '✓' : '!';
      var t = document.createElement('span'), b = document.createElement('b'); b.textContent = s.label; t.appendChild(b);
      if (s.detail) { var sm = document.createElement('small'); sm.textContent = s.detail; t.appendChild(sm); }
      c.appendChild(n); c.appendChild(t); box.appendChild(c);
    });
    log.appendChild(box); log.scrollTop = log.scrollHeight;
  }
  var photo = document.getElementById('asPhoto'), file = document.getElementById('asFile'), picked = null, attach = document.getElementById('asAttach');
  function grow() { input.style.height = 'auto'; input.style.height = Math.max(42, Math.min(input.scrollHeight, 160)) + 'px'; }    // the box grows with the text
  input.addEventListener('input', grow);
  input.addEventListener('keydown', function (e) { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(input.value); } });
  function showAttach() {
    if (!attach) return;
    attach.hidden = !picked; attach.textContent = '';
    if (picked) {
      var x = document.createElement('button'); x.type = 'button'; x.textContent = '×'; x.setAttribute('aria-label', 'remove');
      x.addEventListener('click', function () { picked = null; file.value = ''; photo.classList.remove('on'); showAttach(); });
      attach.appendChild(document.createTextNode('📎 ' + C.attach_on + ' ' + picked.name)); attach.appendChild(x);
    }
  }
  if (photo && file) {
    photo.addEventListener('click', function () { file.click(); });
    file.addEventListener('change', function () {
      picked = file.files && file.files[0] ? file.files[0] : null; photo.classList.toggle('on', !!picked); showAttach();
      if (picked) input.focus();
    });
  }
  function send(text) {
    text = (text || '').trim(); if ((!text && !picked) || busy) return;
    lastQ = text; busy = true; chips.hidden = true; add(text || ('📎 ' + (picked ? picked.name : '')), 'me'); input.value = ''; grow();
    var wait = add(picked ? C.think : C.wait, 'bot wait'), body, headers = {};
    if (picked) { body = new FormData(); body.append('q', text); body.append('page', location.pathname); body.append('image', picked); }
    else { body = JSON.stringify({q: text, page: location.pathname}); headers['Content-Type'] = 'application/json'; }
    var slow = setTimeout(function () { wait.textContent = C.think; wait.classList.remove('wait'); }, 1500);
    fetch(C.url, {method: 'POST', headers: headers, body: body, credentials: 'same-origin'})
      .then(function (r) { return r.json(); })
      .then(function (j) {
        wait.remove();
        if (j && j.ok) {
          if (j.steps && j.steps.length) steps(j.steps);
          add(j.answer, 'bot', j.actions);
          try { if (j.layer === 2 && JSON.parse(localStorage.getItem('studymate-prefs') || '{}').aiTag) { var tag = document.createElement('div'); tag.className = 'as-l2'; tag.textContent = C.smart; log.appendChild(tag); } } catch (e) {}
        } else add((j && j.error) || C.err, 'bot');
      })
      .catch(function () { wait.remove(); add(C.err, 'bot'); })
      .then(function () {
        clearTimeout(slow); busy = false; input.focus();
        if (picked) { picked = null; file.value = ''; photo.classList.remove('on'); showAttach(); }
      });
  }
  form.addEventListener('submit', function (e) { e.preventDefault(); send(input.value); });
  chips.addEventListener('click', function (e) { var b = e.target.closest('.as-chip'); if (b) send(b.textContent); });
  window.rafiqAsk = function (text) { open(true); if (text) send(text); else input.focus(); };     // other pages (Ask) hand a question to Rafiq
  try { if (sessionStorage.getItem('as-open') === '1') open(true); } catch (e) {}     // stays open while moving between pages
})();
