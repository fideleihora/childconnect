/* =====================================================================
   ChildSafeConnect — front-end interactions (vanilla JavaScript)
   ===================================================================== */
(function () {
  'use strict';

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const CSC = window.CSC || {};
  const store = {
    get(k, fallback = null) { try { const v = localStorage.getItem(k); return v === null ? fallback : JSON.parse(v); } catch (e) { return fallback; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage unavailable */ } },
    remove(k) { try { localStorage.removeItem(k); } catch (e) { /* ignore */ } },
  };

  // icons are defined in templates/_icons.html
  const icon = name => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;

  function csrfToken() {
    const input = $('input[name="csrfmiddlewaretoken"]');
    if (input) return input.value;
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? m[1] : '';
  }

  function postJSON(url, data) {
    return fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
      body: JSON.stringify(data),
      credentials: 'same-origin',
    }).then(r => r.json());
  }

  function escapeHTML(str) {
    return String(str).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  /* ------------------------------------------------------------ toasts */
  const toastStack = $('#toast-stack');
  function dismissToast(t) {
    if (!t || t.classList.contains('leaving')) return;
    t.classList.add('leaving');
    setTimeout(() => t.remove(), 260);
  }
  function wireToast(t) {
    $('.toast-x', t)?.addEventListener('click', () => dismissToast(t));
    setTimeout(() => dismissToast(t), 4500);
  }
  function showToast(message, type = 'info') {
    const t = document.createElement('div');
    t.className = `toast toast-${type}`;
    t.innerHTML = `<span class="toast-dot"></span><span class="toast-text">${escapeHTML(message)}</span><button type="button" class="toast-x" aria-label="Dismiss">${icon('x')}</button>`;
    toastStack.appendChild(t);
    wireToast(t);
  }
  $$('.toast', toastStack).forEach(wireToast);
  window.showToast = showToast;

  /* ------------------------------------------------------------ navbar */
  const navbar = $('#navbar');
  const onScroll = () => navbar.classList.toggle('scrolled', window.scrollY > 4);
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // dark mode
  $('#theme-btn')?.addEventListener('click', () => {
    const dark = document.documentElement.classList.toggle('dark');
    try { localStorage.setItem('csc-theme', dark ? 'dark' : 'light'); } catch (e) { /* ignore */ }
  });

  // user dropdown
  const userBtn = $('#user-btn');
  const userDrop = $('#user-dropdown');
  if (userBtn && userDrop) {
    userBtn.addEventListener('click', e => {
      e.stopPropagation();
      userDrop.hidden = !userDrop.hidden;
      userBtn.setAttribute('aria-expanded', String(!userDrop.hidden));
    });
    document.addEventListener('click', e => { if (!userDrop.contains(e.target)) userDrop.hidden = true; });
  }

  // mobile drawer
  const drawer = $('#drawer');
  const drawerOverlay = $('#drawer-overlay');
  const drawerBtn = $('#drawer-btn');
  function setDrawer(open) {
    drawer.classList.toggle('open', open);
    drawerOverlay.hidden = !open;
    drawerBtn?.setAttribute('aria-expanded', String(open));
  }
  drawerBtn?.addEventListener('click', () => setDrawer(!drawer.classList.contains('open')));
  drawerOverlay?.addEventListener('click', () => setDrawer(false));

  /* ------------------------------------------------------------ modals & sheets */
  let lastFocus = null;
  function openLayer(el) {
    if (!el) return;
    $$('.sheet-backdrop:not([hidden])').forEach(s => { if (s !== el) s.hidden = true; });
    lastFocus = document.activeElement;
    el.hidden = false;
    document.body.style.overflow = 'hidden';
    const focusable = $('input:not([type=hidden]):not([disabled]), select, textarea, button', el);
    setTimeout(() => focusable?.focus({ preventScroll: true }), 50);
  }
  function closeLayer(el) {
    if (!el) return;
    el.hidden = true;
    if (!$('.sheet-backdrop:not([hidden]), .modal-backdrop:not([hidden])')) document.body.style.overflow = '';
    lastFocus?.focus?.({ preventScroll: true });
  }

  document.addEventListener('click', e => {
    const opener = e.target.closest('[data-open-sheet]');
    if (opener) {
      // A card is clickable, but buttons/links inside it keep their own behaviour
      const inner = e.target.closest('button, a, input, label, select, textarea');
      if (inner && inner !== opener && !inner.hasAttribute('data-open-sheet')) return;
      e.preventDefault();
      openLayer(document.getElementById(opener.dataset.openSheet));
      return;
    }
    const modalOpener = e.target.closest('[data-open-modal]');
    if (modalOpener) { openLayer(document.getElementById(modalOpener.dataset.openModal)); return; }

    if (e.target.closest('[data-close-sheet]')) { closeLayer(e.target.closest('.sheet-backdrop')); return; }
    if (e.target.closest('[data-close-modal]')) { closeLayer(e.target.closest('.modal-backdrop')); return; }
    // click on the dark backdrop itself
    if (e.target.classList.contains('sheet-backdrop') || e.target.classList.contains('modal-backdrop')) closeLayer(e.target);
  });

  // keyboard: Enter/Space on clickable cards, Escape closes everything
  document.addEventListener('keydown', e => {
    if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('article[data-open-sheet]')) {
      e.preventDefault();
      openLayer(document.getElementById(e.target.dataset.openSheet));
    }
    if (e.key === 'Escape') {
      $$('.sheet-backdrop:not([hidden]), .modal-backdrop:not([hidden])').forEach(closeLayer);
      setDrawer(false);
      closeNotifs();
      if (chatPanel && !chatPanel.hidden) toggleChat(false);
    }
  });

  /* ------------------------------------------------------------ auth modal */
  const authModal = $('#auth-modal');
  const authCopy = {
    login: ['Welcome Back', 'Sign in to your account'],
    register: ['Join ChildSafeConnect', 'Create your free account'],
    forgot: ['Reset Password', "We'll send you a reset link"],
  };
  function setAuthTab(tab) {
    if (!authModal) return;
    $$('[data-auth-pane]', authModal).forEach(p => { p.hidden = p.dataset.authPane !== tab; });
    $$('.tab[data-auth-tab]', authModal).forEach(t => t.classList.toggle('active', t.dataset.authTab === tab));
    $('[data-auth-tabs]', authModal).hidden = tab === 'forgot';
    $('[data-auth-title]', authModal).textContent = authCopy[tab][0];
    $('[data-auth-sub]', authModal).textContent = authCopy[tab][1];
    $('[data-auth-pane]:not([hidden]) input:not([type=hidden])', authModal)?.focus();
  }
  document.addEventListener('click', e => {
    const o = e.target.closest('[data-open-auth]');
    if (o) {
      if (!authModal) { window.location.href = '/accounts/login/'; return; }
      setDrawer(false);
      openLayer(authModal);
      setAuthTab(o.dataset.openAuth);
      return;
    }
    const t = e.target.closest('[data-auth-tab]');
    if (t && authModal?.contains(t)) setAuthTab(t.dataset.authTab);
  });

  /* ------------------------------------------------------------ client-side form validation */
  function fieldWrap(input) { return input.closest('.field'); }
  function setFieldError(input, msg) {
    const wrap = fieldWrap(input);
    if (!wrap) return;
    wrap.classList.toggle('invalid', !!msg);
    let em = $('.field-error', wrap);
    if (!em) { em = document.createElement('em'); em.className = 'field-error'; wrap.appendChild(em); }
    em.textContent = msg || '';
  }
  function validateInputs(inputs) {
    let ok = true;
    inputs.forEach(input => {
      let msg = '';
      const v = (input.value || '').trim();
      if (input.required && !v) msg = 'This field is required';
      else if (input.type === 'email' && v && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) msg = 'Enter a valid email';
      else if (input.minLength > 0 && v && v.length < input.minLength) msg = `Min ${input.minLength} characters`;
      else if (input.type === 'number' && v && input.max && Number(v) > Number(input.max)) msg = `Must be ${input.max} or less`;
      else if (input.dataset.match) {
        const other = input.form.querySelector(`[name="${input.dataset.match}"]`);
        if (other && other.value !== input.value) msg = 'Passwords do not match';
      }
      setFieldError(input, msg);
      if (msg) ok = false;
    });
    return ok;
  }
  $$('form[novalidate]').forEach(form => {
    if (form.id === 'report-form') return; // the wizard validates step by step
    form.addEventListener('submit', e => {
      const inputs = $$('input, select, textarea', form).filter(i => i.type !== 'hidden' && !i.disabled);
      if (!validateInputs(inputs)) {
        e.preventDefault();
        $('.field.invalid input, .field.invalid select', form)?.focus();
      } else {
        const btn = $('button[type=submit]', form);
        if (btn) { btn.disabled = true; btn.dataset.label = btn.innerHTML; btn.textContent = 'Please wait…'; }
      }
    });
  });
  // re-enable submit buttons when the page is restored from back/forward cache
  window.addEventListener('pageshow', () => $$('button[data-label]').forEach(b => { b.disabled = false; b.innerHTML = b.dataset.label; }));

  /* ------------------------------------------------------------ share & copy */
  document.addEventListener('click', e => {
    const s = e.target.closest('[data-share]');
    if (s) {
      e.stopPropagation();
      const text = s.dataset.share;
      if (navigator.share) {
        navigator.share({ title: 'ChildSafeConnect', text, url: window.location.href }).catch(() => {});
      } else if (navigator.clipboard) {
        navigator.clipboard.writeText(`${text} ${window.location.href}`).then(() => showToast('Copied to clipboard — paste it to share.', 'success'));
      } else {
        showToast('Sharing is not supported in this browser.', 'error');
      }
      return;
    }
    const c = e.target.closest('[data-copy]');
    if (c && navigator.clipboard) navigator.clipboard.writeText(c.dataset.copy).then(() => showToast('Reference copied', 'success'));
  });

  /* ------------------------------------------------------------ language buttons */
  $$('.lang-switch button').forEach(b => b.addEventListener('click', () => {
    $$('.lang-switch button').forEach(x => x.classList.toggle('active', x === b));
    if (b.dataset.lang !== 'en') showToast(`${b.textContent} translation is coming soon.`, 'info');
  }));

  /* ------------------------------------------------------------ filter forms (auto-submit) */
  $$('form[data-autosubmit]').forEach(form => {
    let timer;
    const submit = () => {
      const active = document.activeElement;
      if (active && active.name && form.contains(active) && active.type === 'search') {
        sessionStorage.setItem('csc-refocus', JSON.stringify({ name: active.name, pos: active.selectionStart }));
      }
      form.requestSubmit ? form.requestSubmit() : form.submit();
    };
    form.addEventListener('change', e => {
      const chip = e.target.closest('.chip');
      if (chip && e.target.type === 'radio') $$(`input[name="${e.target.name}"]`, form).forEach(r => r.closest('.chip')?.classList.toggle('active', r.checked));
      if (chip && e.target.type === 'checkbox') chip.classList.toggle('active', e.target.checked);
      if (e.target.type !== 'search') submit();
    });
    form.addEventListener('input', e => {
      if (e.target.type === 'search') { clearTimeout(timer); timer = setTimeout(submit, 450); }
    });
  });
  try {
    const rf = JSON.parse(sessionStorage.getItem('csc-refocus') || 'null');
    if (rf) {
      sessionStorage.removeItem('csc-refocus');
      const el = $(`form[data-autosubmit] [name="${rf.name}"]`);
      if (el) { el.focus({ preventScroll: true }); el.setSelectionRange(rf.pos, rf.pos); }
    }
  } catch (e) { /* ignore */ }

  // dashboard status dropdown saves as soon as it changes
  $$('select[data-autosave]').forEach(sel => sel.addEventListener('change', () => sel.form.submit()));

  /* ------------------------------------------------------------ home: counters, reveal, carousel */
  const counters = $$('[data-count]');
  if (counters.length && 'IntersectionObserver' in window) {
    const run = el => {
      const target = Number(el.dataset.count), suffix = el.dataset.suffix || '';
      const steps = 60; let cur = 0;
      const t = setInterval(() => {
        cur = Math.min(cur + target / steps, target);
        el.textContent = Math.floor(cur).toLocaleString() + suffix;
        if (cur >= target) clearInterval(t);
      }, 1800 / steps);
    };
    const obs = new IntersectionObserver(entries => entries.forEach(en => {
      if (en.isIntersecting) { run(en.target); obs.unobserve(en.target); }
    }), { threshold: .3 });
    counters.forEach(c => obs.observe(c));
  } else {
    counters.forEach(el => { el.textContent = Number(el.dataset.count).toLocaleString() + (el.dataset.suffix || ''); });
  }

  const reveals = $$('.reveal');
  if (reveals.length && 'IntersectionObserver' in window) {
    const ro = new IntersectionObserver(entries => entries.forEach(en => {
      if (en.isIntersecting) { en.target.classList.add('visible'); ro.unobserve(en.target); }
    }), { threshold: .12 });
    reveals.forEach((r, i) => { r.style.transitionDelay = `${(i % 3) * 60}ms`; ro.observe(r); });
  } else {
    reveals.forEach(r => r.classList.add('visible'));
  }

  const slides = $$('#testimonials .testimonial');
  const dots = $$('#testimonial-dots button');
  if (slides.length > 1) {
    let idx = 0, timer;
    const show = i => {
      idx = i;
      slides.forEach((s, j) => s.classList.toggle('active', j === i));
      dots.forEach((d, j) => d.classList.toggle('active', j === i));
    };
    const start = () => { clearInterval(timer); timer = setInterval(() => show((idx + 1) % slides.length), 5000); };
    dots.forEach((d, i) => d.addEventListener('click', () => { show(i); start(); }));
    start();
  }

  /* ------------------------------------------------------------ donate / sponsor amount pickers */
  $$('.amount-form').forEach(form => {
    const hidden = $('input[name="amount"]', form);
    const label = $('[data-amount-label]', form);
    const period = $('[data-period]', form);
    const custom = $('.custom-amount', form);
    const min = Number(form.dataset.min || 0);
    const update = v => { hidden.value = v; label.textContent = (Number(v) || 0).toLocaleString(); };
    $$('.amount-btn', form).forEach(btn => btn.addEventListener('click', () => {
      $$('.amount-btn', form).forEach(b => b.classList.toggle('active', b === btn));
      if (custom) custom.value = '';
      update(btn.dataset.amount);
    }));
    custom?.addEventListener('input', () => {
      custom.value = custom.value.replace(/\D/g, '');
      $$('.amount-btn', form).forEach(b => b.classList.toggle('active', !custom.value && b.dataset.amount === hidden.value));
      if (custom.value) update(custom.value);
    });
    $$('.toggle-opt input', form).forEach(r => r.addEventListener('change', () => {
      $$('.toggle-opt', form).forEach(o => o.classList.toggle('active', $('input', o).checked));
      if (period) period.textContent = r.value === 'monthly' && r.checked ? '/month' : '';
    }));
    form.addEventListener('submit', e => {
      if (Number(hidden.value) < min) { e.preventDefault(); showToast(`Minimum amount is RWF ${min.toLocaleString()}`, 'error'); }
    });
  });

  /* ------------------------------------------------------------ report-a-case wizard */
  const rForm = $('#report-form');
  if (rForm) {
    const steps = $$('.step', rForm);
    const prev = $('#prev-btn'), next = $('#next-btn'), submitBtn = $('#submit-btn'), draftBtn = $('#draft-btn');
    const fileInput = $('#file-input'), chips = $('#file-chips'), dz = $('#dropzone');
    const anon = $('#anon'), reporterFields = $('[data-reporter-fields]');
    let current = 0;
    let files = [];
    const DRAFT_KEY = 'csc-report-draft';

    const show = i => {
      current = i;
      steps.forEach((s, j) => s.classList.toggle('current', j === i));
      $$('[data-step-dot]').forEach((d, j) => { d.classList.toggle('current', j === i); d.classList.toggle('done', j < i); $('.stepper-dot', d).innerHTML = j < i ? icon('check') : j + 1; });
      $$('[data-step-line]').forEach((l, j) => l.classList.toggle('done', j < i));
      prev.hidden = i === 0;
      next.hidden = i === steps.length - 1;
      submitBtn.hidden = i !== steps.length - 1;
      draftBtn.hidden = i === steps.length - 1;
      if (i === steps.length - 1) buildReview();
      rForm.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };

    const validateStep = i => {
      const step = steps[i];
      if (i === 0) {
        const chosen = $('input[name="case_type"]:checked', rForm);
        $('[data-error-for="case_type"]').textContent = chosen ? '' : 'Please select a case type';
        return !!chosen;
      }
      let inputs = $$('input, select, textarea', step).filter(x => x.type !== 'file' && x.type !== 'checkbox');
      if (i === 2) {
        const needed = !anon.checked;
        $$('input', reporterFields).forEach(x => { x.required = needed && x.name !== 'reporter_email'; });
        if (!needed) { inputs.forEach(x => setFieldError(x, '')); return true; }
      }
      return validateInputs(inputs);
    };

    next.addEventListener('click', () => {
      if (validateStep(current)) show(current + 1);
      else showToast('Please fill the required fields', 'error');
    });
    prev.addEventListener('click', () => show(current - 1));

    // radio tiles + emergency warning
    rForm.addEventListener('change', e => {
      if (e.target.name === 'case_type') { $('[data-type-warning]').hidden = false; $('[data-error-for="case_type"]').textContent = ''; }
    });

    const syncAnon = () => { reporterFields.hidden = anon.checked; };
    anon.addEventListener('change', syncAnon);
    syncAnon();

    // GPS location
    $('#gps-btn').addEventListener('click', function () {
      if (!navigator.geolocation) { showToast('Geolocation is not supported on this device', 'error'); return; }
      const btn = this; btn.disabled = true; btn.textContent = 'Locating…';
      navigator.geolocation.getCurrentPosition(pos => {
        $('#location-input').value = `${pos.coords.latitude.toFixed(5)}, ${pos.coords.longitude.toFixed(5)} (GPS)`;
        setFieldError($('#location-input'), '');
        btn.disabled = false; btn.innerHTML = `${icon('crosshair')} GPS`;
        showToast('Location captured!', 'success');
      }, () => {
        btn.disabled = false; btn.innerHTML = `${icon('crosshair')} GPS`;
        showToast('Could not get location — please enter it manually', 'error');
      }, { timeout: 8000 });
    });

    // file uploads (kept in the real <input type=file> so Django receives them)
    const syncFiles = () => {
      try {
        const dt = new DataTransfer();
        files.forEach(f => dt.items.add(f));
        fileInput.files = dt.files;
      } catch (e) { /* very old browsers keep the last native selection */ }
      chips.innerHTML = files.map((f, i) => `<div class="file-chip"><span title="${escapeHTML(f.name)}">${escapeHTML(f.name)}</span><button type="button" data-remove-file="${i}" aria-label="Remove ${escapeHTML(f.name)}">${icon('x')}</button></div>`).join('');
    };
    const addFiles = list => {
      Array.from(list).forEach(f => {
        if (!/\.(jpe?g|png|gif|webp|pdf)$/i.test(f.name)) showToast(`${f.name}: only images and PDFs are allowed`, 'error');
        else if (f.size > 10 * 1024 * 1024) showToast(`${f.name} is larger than 10 MB`, 'error');
        else files.push(f);
      });
      syncFiles();
    };
    fileInput.addEventListener('change', () => addFiles(fileInput.files));
    chips.addEventListener('click', e => {
      const b = e.target.closest('[data-remove-file]');
      if (b) { files.splice(Number(b.dataset.removeFile), 1); syncFiles(); }
    });
    ['dragover', 'dragenter'].forEach(ev => dz.addEventListener(ev, e => { e.preventDefault(); dz.classList.add('drag'); }));
    ['dragleave', 'drop'].forEach(ev => dz.addEventListener(ev, () => dz.classList.remove('drag')));
    dz.addEventListener('drop', e => { e.preventDefault(); addFiles(e.dataTransfer.files); });

    // review step
    function val(name) { const el = rForm.elements[name]; return el ? (el.value || '').trim() : ''; }
    function buildReview() {
      const typeEl = $('input[name="case_type"]:checked', rForm);
      const typeLabel = typeEl ? $('.type-label', typeEl.closest('.type-tile')).textContent : '—';
      const urgencySel = rForm.elements.urgency;
      const rows = [
        ['Case Type', typeLabel],
        ['Child', val('child_name') ? `${val('child_name')}, ${val('child_age')} yrs, ${val('child_gender')}` : '—'],
        ['Parent', val('parent_name') ? `${val('parent_name')}${val('parent_phone') ? ' · ' + val('parent_phone') : ''}` : '—'],
        ['Reporter', anon.checked ? 'Anonymous' : (val('reporter_name') || '—')],
        ['Date', val('incident_date') || '—'],
        ['Location', [val('location'), val('province')].filter(Boolean).join(', ') || '—'],
        ['Urgency', urgencySel.options[urgencySel.selectedIndex].text],
        ['Description', val('description') || '—'],
        ['Attachments', files.length ? files.map(f => f.name).join(', ') : 'None'],
      ];
      $('#review-list').innerHTML = rows.map(([l, v]) => `<div class="review-row"><b>${l}</b><span>${escapeHTML(v)}</span></div>`).join('');
    }

    // drafts (saved in this browser only — files are not stored)
    const draftFields = ['child_name', 'child_age', 'child_gender', 'child_description', 'parent_name', 'parent_phone', 'parent_relation', 'reporter_name', 'reporter_phone', 'reporter_email', 'incident_date', 'urgency', 'province', 'location', 'description'];
    draftBtn.addEventListener('click', () => {
      const d = { step: current, anonymous: anon.checked, case_type: $('input[name="case_type"]:checked', rForm)?.value || '' };
      draftFields.forEach(n => { d[n] = rForm.elements[n].value; });
      store.set(DRAFT_KEY, d);
      showToast('Draft saved on this device', 'info');
    });

    const serverErrors = rForm.dataset.hasErrors === '1';
    const draft = store.get(DRAFT_KEY);
    if (!serverErrors && draft) {
      draftFields.forEach(n => { if (draft[n] !== undefined && !rForm.elements[n].value) rForm.elements[n].value = draft[n]; });
      if (draft.case_type && !$('input[name="case_type"]:checked', rForm)) {
        const r = $(`input[name="case_type"][value="${draft.case_type}"]`, rForm); if (r) r.checked = true;
      }
      anon.checked = !!draft.anonymous; syncAnon();
      showToast('Your saved draft was restored', 'info');
    }

    rForm.addEventListener('submit', e => {
      for (let i = 0; i < steps.length - 1; i++) {
        if (!validateStep(i)) { e.preventDefault(); show(i); showToast('Please fill the required fields', 'error'); return; }
      }
      submitBtn.disabled = true; submitBtn.textContent = 'Submitting…';
    });

    // if Django sent errors back, open the first step that has one
    let start = 0;
    if (serverErrors) {
      const firstErr = $$('.field-error', rForm).find(em => em.textContent.trim());
      if (firstErr) start = steps.indexOf(firstErr.closest('.step'));
      $$('.field-error', rForm).forEach(em => { if (em.textContent.trim()) em.closest('.field')?.classList.add('invalid'); });
    } else if (draft && draft.step) {
      start = Math.min(draft.step, steps.length - 1);
    }
    if ($('input[name="case_type"]:checked', rForm)) $('[data-type-warning]').hidden = false;
    show(Math.max(0, start));
    window.scrollTo(0, 0);
  }

  /* ------------------------------------------------------------ chat widget */
  const chatFab = $('#chat-fab');
  const chatPanel = $('#chat-panel');
  const chatMsgs = $('#chat-msgs');
  const chatForm = $('#chat-form');
  const chatText = $('#chat-text');
  const nowTime = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  function addMsg(role, text, time) {
    const div = document.createElement('div');
    div.className = `msg ${role}`;
    div.innerHTML = (role === 'bot' ? `<div class="msg-avatar">${icon('shield-check')}</div>` : '') +
      `<div class="msg-wrap"><div class="msg-bubble">${escapeHTML(text)}</div><div class="msg-time">${time || nowTime()}</div></div>`;
    chatMsgs.appendChild(div);
    chatMsgs.scrollTop = chatMsgs.scrollHeight;
    return div;
  }
  function toggleChat(open) {
    chatPanel.hidden = !open;
    chatFab.classList.toggle('open', open);
    chatFab.setAttribute('aria-expanded', String(open));
    if (open) {
      if (!chatMsgs.children.length) addMsg('bot', "Muraho! I'm the ChildSafeConnect assistant. How can I help protect a child today?");
      chatText.focus();
    }
  }
  function sendChat(text) {
    text = (text || '').trim();
    if (!text) return;
    addMsg('user', text);
    chatText.value = '';
    const typing = document.createElement('div');
    typing.className = 'msg bot';
    typing.innerHTML = `<div class="msg-avatar">${icon('shield-check')}</div><div class="msg-bubble typing"><span></span><span></span><span></span></div>`;
    chatMsgs.appendChild(typing);
    chatMsgs.scrollTop = chatMsgs.scrollHeight;
    const delay = new Promise(r => setTimeout(r, 700 + Math.random() * 500));
    Promise.all([postJSON(CSC.chatUrl, { message: text }), delay])
      .then(([data]) => { typing.remove(); addMsg('bot', data.reply || 'Sorry, something went wrong.', data.time); })
      .catch(() => { typing.remove(); addMsg('bot', 'I could not connect right now. For urgent help call 116.'); });
  }
  if (chatFab) {
    chatFab.addEventListener('click', () => toggleChat(chatPanel.hidden));
    $('#chat-x').addEventListener('click', () => toggleChat(false));
    chatForm.addEventListener('submit', e => { e.preventDefault(); sendChat(chatText.value); });
    $$('[data-quick]').forEach(b => b.addEventListener('click', () => sendChat(b.dataset.quick)));
  }

  /* ------------------------------------------------------------ notifications panel */
  const notifBtn = $('#notif-btn');
  const notifPanel = $('#notif-panel');
  const notifBackdrop = $('#notif-backdrop');
  const notifList = $('#notif-list');
  const notifCount = $('#notif-count');
  const notifDot = $('#notif-dot');
  let notifs = [];
  let nFilter = 'all';
  // signed-out visitors: read/dismissed state lives in this browser
  const LOCAL_READ = 'csc-notif-read', LOCAL_DISMISSED = 'csc-notif-dismissed';

  function renderNotifs() {
    const unread = notifs.filter(n => n.unread).length;
    notifCount.hidden = !unread;
    notifCount.textContent = unread;
    notifDot.classList.toggle('show', unread > 0);
    $('[data-nfilter="unread"]').textContent = `Unread (${unread})`;
    $('#notif-readall').hidden = !unread;
    const list = nFilter === 'unread' ? notifs.filter(n => n.unread) : notifs;
    if (!list.length) {
      notifList.innerHTML = `<div class="empty-state small-empty"><div class="empty-icon">${icon('bell')}</div><p class="body">No ${nFilter === 'unread' ? 'unread ' : ''}notifications</p></div>`;
      return;
    }
    notifList.innerHTML = list.map(n => `
      <div class="notif-item ${n.unread ? 'unread' : ''}" data-nid="${n.id}">
        <div class="grow">
          <div class="notif-item-title"><strong>${escapeHTML(n.title)}</strong><span class="badge kind-badge kind-${n.kind}">${escapeHTML(n.label)}</span></div>
          <p>${escapeHTML(n.body)}</p>
          <div class="notif-item-foot"><span>${escapeHTML(n.time)}</span><button type="button" data-dismiss="${n.id}">Dismiss</button></div>
        </div>
        ${n.unread ? '<i class="unread-dot"></i>' : ''}
      </div>`).join('');
  }

  function loadNotifs() {
    return fetch(CSC.notifUrl, { credentials: 'same-origin' }).then(r => r.json()).then(data => {
      notifs = data.notifications;
      if (!CSC.authenticated) {
        const read = store.get(LOCAL_READ, []), dismissed = store.get(LOCAL_DISMISSED, []);
        notifs = notifs.filter(n => !dismissed.includes(n.id)).map(n => ({ ...n, unread: !read.includes(n.id) }));
      }
      renderNotifs();
    }).catch(() => { notifList.innerHTML = '<p class="small center" style="padding:20px">Could not load notifications.</p>'; });
  }

  function notifAction(action, id) {
    if (CSC.authenticated) return postJSON(CSC.notifActionUrl, { action, id });
    if (action === 'read_all') store.set(LOCAL_READ, notifs.map(n => n.id));
    if (action === 'read') store.set(LOCAL_READ, [...new Set([...store.get(LOCAL_READ, []), id])]);
    if (action === 'dismiss') store.set(LOCAL_DISMISSED, [...new Set([...store.get(LOCAL_DISMISSED, []), id])]);
    return Promise.resolve();
  }

  function openNotifs() { notifPanel.hidden = false; notifBackdrop.hidden = false; loadNotifs(); }
  function closeNotifs() { if (notifPanel) { notifPanel.hidden = true; notifBackdrop.hidden = true; } }

  if (notifBtn) {
    notifBtn.addEventListener('click', () => (notifPanel.hidden ? openNotifs() : closeNotifs()));
    notifBackdrop.addEventListener('click', closeNotifs);
    $('#notif-close').addEventListener('click', closeNotifs);
    $$('[data-nfilter]').forEach(b => b.addEventListener('click', () => {
      nFilter = b.dataset.nfilter;
      $$('[data-nfilter]').forEach(x => x.classList.toggle('active', x === b));
      renderNotifs();
    }));
    $('#notif-readall').addEventListener('click', () => {
      notifs.forEach(n => { n.unread = false; });
      renderNotifs();
      notifAction('read_all');
    });
    notifList.addEventListener('click', e => {
      const dis = e.target.closest('[data-dismiss]');
      if (dis) {
        const id = Number(dis.dataset.dismiss);
        notifs = notifs.filter(n => n.id !== id);
        renderNotifs();
        notifAction('dismiss', id);
        return;
      }
      const item = e.target.closest('[data-nid]');
      if (item) {
        const n = notifs.find(x => x.id === Number(item.dataset.nid));
        if (n && n.unread) { n.unread = false; renderNotifs(); notifAction('read', n.id); }
      }
    });
    // signed-out visitors see the red dot only while there are alerts they haven't read
    if (!CSC.authenticated) loadNotifs();
  }

  // dashboard notifications tab
  $('[data-notif-readall-page]')?.addEventListener('click', () => notifAction('read_all').then(() => window.location.reload()));
  $$('.notif-card.unread[data-notif-id]').forEach(card => card.addEventListener('click', () => {
    card.classList.remove('unread');
    $('.unread-dot', card)?.remove();
    notifAction('read', Number(card.dataset.notifId));
  }));

  /* ------------------------------------------------------------ dashboard sidebar */
  const sidebar = $('#dash-sidebar');
  if (sidebar) {
    const overlay = $('#dash-overlay');
    if (store.get('csc-sidebar-collapsed', false)) sidebar.classList.add('collapsed');
    $('#dash-collapse')?.addEventListener('click', () => {
      sidebar.classList.toggle('collapsed');
      store.set('csc-sidebar-collapsed', sidebar.classList.contains('collapsed'));
    });
    const setMobile = open => { sidebar.classList.toggle('open', open); overlay.hidden = !open; };
    $('#dash-open')?.addEventListener('click', () => setMobile(true));
    $('#dash-close')?.addEventListener('click', () => setMobile(false));
    overlay.addEventListener('click', () => setMobile(false));
  }
})();
