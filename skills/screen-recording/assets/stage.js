/* Runs inside the recorded page: one clock for all movement, the pointer, rings, covers, and a search for elements by selector or by the words on them.
   In a page inside the page (iframe) only the covers are at work. */
(() => {
  if (window.__demo) return;
  const main = window.top === window; let changed = true, sheet;
  const mine = n => n.nodeType === 1 && (n.getAttribute('id') || '').startsWith('demo-');                    // not n.id: a form with a field called "id" answers with the field
  const all = function* (root) { for (const e of root.querySelectorAll('*')) { yield e; if (e.shadowRoot) yield* all(e.shadowRoot); } };
  const tidy = t => (t || '').replace(/\s+/g, ' ').trim().toLowerCase();

  // Covers. The browser applies the rules by itself, so that nothing can be seen before them. Words in quotes are marked in the moment in which they appear.
  const rules = [], hit = new Set(), shadows = new Set(), attach = Element.prototype.attachShadow; let marked = new Set(), common, typed = '';
  const GREY = 'color:transparent!important;-webkit-text-fill-color:transparent!important;fill:transparent!important;stroke:transparent!important;text-shadow:none!important;background:#8b93a1!important;border-radius:4px!important;filter:contrast(0) brightness(1.15)!important';      // the filter makes one colour of pictures, films and embedded pages
  const looks = () => (main ? '*{scroll-behavior:auto!important;caret-color:transparent!important}' : '') + rules.map(r => { const s = r.text ? '[data-demo-hide]' : r.css; return r.hide ? `:is(${s}){${GREY}}:is(${s}) *,:is(${s})::before,:is(${s})::after{visibility:hidden!important}` : `:is(${s}){display:none!important}`; }).join('');
  const tight = t => (t || '').normalize('NFC').toLowerCase().replace(/[\s\u00ad\u200b-\u200d\u2060]+/g, '');      // "Ada  Lovelace" and "Ada</b> Lovelace" are the same
  const fields = place => [...place.querySelectorAll('input,textarea')], met = i => { if (!hit.has(i)) { hit.add(i); if (!main) window.top.postMessage({ demoCover: i }, '*'); } };
  const values = () => rules.some(r => r.text) ? [document, ...shadows].flatMap(fields).map(e => e.value).join('\n') : '';
  function holders(place, out) {                              // the smallest elements that hold the words, also when these stand in two or three of them
    const nodes = [], starts = []; let text = '';
    for (let w = document.createTreeWalker(place, 4), n; (n = w.nextNode());) { if (/^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|TITLE)$/.test(n.parentNode.tagName)) continue; const t = tight(n.data); if (t) { nodes.push(n); starts.push(text.length); text += t; } }
    const at = k => { let a = 0, b = nodes.length - 1; while (a < b) { const m = (a + b + 1) >> 1; if (starts[m] <= k) a = m; else b = m - 1; } return nodes[a]; };
    rules.forEach((r, i) => { const want = tight(r.text); if (want) for (let k = text.indexOf(want); k >= 0; k = text.indexOf(want, k + 1)) { const end = at(k + want.length - 1); let e = at(k).parentNode; while (!e.contains(end)) e = e.parentNode; met(i); out.add(e.nodeType === 1 ? e.closest('select') || e : e.host); } });
  }
  function cover() {
    if (!document.documentElement) return; const text = looks();
    if (!sheet || !sheet.isConnected) { sheet = document.createElement('style'); sheet.id = 'demo-covers'; (document.head || document.documentElement).append(sheet); } if (sheet.textContent !== text) sheet.textContent = text;
    if (!rules.length) return; if (!common) common = new CSSStyleSheet(); if (common.said !== text) { common.replaceSync(text); common.said = text; }
    for (const e of all(document)) if (e.shadowRoot && !shadows.has(e.shadowRoot)) { shadows.add(e.shadowRoot); watch(e.shadowRoot); }
    const places = [document, ...shadows], now = new Set(); for (const s of shadows) try { if (!s.adoptedStyleSheets.includes(common)) s.adoptedStyleSheets = [...s.adoptedStyleSheets, common]; } catch (e) { /* it has moved to another document */ }
    rules.forEach((r, i) => { if (r.css && !hit.has(i) && places.some(p => p.querySelector(r.css))) met(i); }); if (!rules.some(r => r.text)) return;
    for (const p of places) { holders(p, now); for (const e of fields(p)) rules.forEach((r, i) => { const want = tight(r.text); if (want && [e.value, e.placeholder].some(t => tight(t).includes(want))) { met(i); now.add(e); } }); }
    for (const e of marked) if (!now.has(e)) e.removeAttribute('data-demo-hide'); for (const e of now) if (!e.hasAttribute('data-demo-hide')) e.setAttribute('data-demo-hide', ''); marked = now;
  }
  const observer = new MutationObserver(l => { if (l.some(m => !mine(m.target))) { changed = true; if (rules.length) cover(); } }), watch = place => observer.observe(place, { subtree: true, childList: true, attributes: true, characterData: true });
  const hide = q => { rules.push({ ...q, hide: true }); cover(); }, remove = q => { rules.push({ ...q }); cover(); };
  Element.prototype.attachShadow = function (o) { const r = attach.call(this, o); shadows.add(r); watch(r); return r; };
  for (const k of ['load', 'scroll', 'input', 'focusin']) addEventListener(k, () => { changed = true; if (!main && rules.length) cover(); }, true);
  watch(document); if (!main) { window.__demo = { hide, remove }; return; }
  addEventListener('message', e => { if (e.data && 'demoCover' in Object(e.data)) { hit.add(e.data.demoCover); e.stopImmediatePropagation(); } }, true);

  let queue = [], number = 0, clock = 0, first = true, pointer, ripple, ring; const known = new Map(), timers = new Map(), T = Date, base = T.now(), clear = window.clearTimeout.bind(window);
  // The page sees this clock only. It stands still while a picture is taken, so every movement is smooth however long that takes.
  performance.now = () => clock;
  window.Date = new Proxy(T, { construct: (D, a, N) => Reflect.construct(D, a.length ? a : [base + clock], N), apply: () => new T(base + clock).toString(), get: (D, k) => k === 'now' ? () => base + clock : Reflect.get(D, k) });
  const later = every => (f, ms = 0, ...a) => { const wait = Math.max(every ? 4 : 0, +ms || 0); timers.set(++number, { at: clock + wait, every: every && wait, run: typeof f === 'function' ? () => f(...a) : () => (0, eval)(f) }); return number; };
  window.setTimeout = later(false); window.setInterval = later(true); window.clearTimeout = window.clearInterval = i => { if (!timers.delete(i)) clear(i); };
  window.requestAnimationFrame = f => { queue.push([++number, f]); return number; };
  window.cancelAnimationFrame = i => { queue = queue.filter(x => x[0] !== i); };
  const guarded = f => { try { f(); } catch (e) { console.error(e && e.stack || String(e)); } };
  const seen = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 1 && r.height > 1 && c.visibility !== 'hidden' && +c.opacity > .05; };
  function find(q) {                                          // {css} or {text, nth}
    if (q.css) { const e = document.querySelector(q.css); if (e) return e; for (const x of all(document)) if (x.matches(q.css)) return x; return null; }
    const want = tidy(q.text), found = [];
    for (const e of all(document)) {
      if (/^(SCRIPT|STYLE|NOSCRIPT|TITLE|OPTION)$/.test(e.tagName) || mine(e)) continue;
      const own = [e.getAttribute('aria-label'), e.placeholder, e.title, e.alt, /^(INPUT|BUTTON)$/.test(e.tagName) && /^(submit|button|reset)$/.test(e.type) ? e.value : '', [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join(' '), e.children.length < 4 ? e.textContent : ''].map(tidy), exact = own.includes(want), part = !exact && own.some(t => t.includes(want) && t.length < want.length * 6 + 40);
      if ((!exact && !part) || !seen(e)) continue;
      const act = e.closest('a,button,input,textarea,select,label,summary,[role=button],[role=link],[role=tab],[role=menuitem],[role=option],[onclick]'), r = e.getBoundingClientRect(); found.push([(exact ? 0 : 2) + (act ? 0 : 1), r.width * r.height, act || e]);
    }
    const best = Math.min(...found.map(f => f[0])), rows = []; found.filter(f => f[0] === best).sort((a, b) => a[1] - b[1]).forEach(f => { if (!rows.some(e => e.contains(f[2]) || f[2].contains(e))) rows.push(f[2]); });
    rows.sort((a, b) => a.compareDocumentPosition(b) & 4 ? -1 : 1); return rows[(q.nth || 1) - 1] || null;
  }
  const field = e => e.tagName === 'LABEL' && e.control ? e.control : e;
  const box = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; };
  function layer(id, css, inside = '') { let e = document.getElementById(id); if (!e) { e = document.createElement('div'); e.id = id; e.innerHTML = inside; Object.assign(e.style, { position: 'fixed', left: 0, top: 0, zIndex: 2147483647, pointerEvents: 'none', ...css }); document.documentElement.append(e); } return e; }
  let path = null;
  window.__demo = {
    find: q => { const e = find(q); return e ? box(field(e)) : null; },
    wait: q => !!find(q) && seen(find(q)),
    words: () => [...new Set([...all(document)].filter(e => e.matches('a,button,input,textarea,select,label,summary,[role=button],[role=link],[role=tab],[role=menuitem]') && seen(e)).map(e => (e.getAttribute('aria-label') || e.placeholder || e.textContent || e.value || '').replace(/\s+/g, ' ').trim()).filter(t => t && t.length < 50))].slice(0, 200),
    reach(q) {                                                // where the page has to scroll to, so that the element is in view
      const e = find(q); if (!e) return false; const r = e.getBoundingClientRect(); if (r.top > 60 && r.bottom < innerHeight - 60 && r.left >= 0 && r.right <= innerWidth) return false;
      const up = []; for (let x = e.parentNode; x; x = x.parentNode || x.host) if (x.scrollHeight > x.clientHeight + 1 || x.scrollWidth > x.clientWidth + 1) up.push([x, x.scrollLeft, x.scrollTop]); const s = document.scrollingElement; if (!up.some(u => u[0] === s)) up.push([s, s.scrollLeft, s.scrollTop]);
      e.scrollIntoView({ block: r.height > innerHeight * .8 ? 'start' : 'center', inline: 'nearest', behavior: 'instant' }); path = up.map(([x, l, t]) => [x, l, t, x.scrollLeft, x.scrollTop]).filter(p => p[1] !== p[3] || p[2] !== p[4]); this.scroll(0); return path.length > 0;
    },
    by(y) { const s = document.scrollingElement, to = y === 'top' ? 0 : y === 'bottom' ? s.scrollHeight : s.scrollTop + y, end = Math.max(0, Math.min(to, s.scrollHeight - innerHeight)); path = [[s, s.scrollLeft, s.scrollTop, s.scrollLeft, end]]; return Math.abs(end - s.scrollTop); },
    scroll(p) { for (const [x, l, t, L, T] of path || []) x.scrollTo({ left: l + (L - l) * p, top: t + (T - t) * p, behavior: 'instant' }); changed = true; },
    hide, remove, hits: () => [...hit],                                     // which of these rules have found something on this page
    show(x, y, big, press, frame) {                           // the pointer, the ring of a click (press 0 to 1) and a frame around something
      pointer = layer('demo-pointer', { width: big + 'px', height: big + 'px', filter: 'drop-shadow(0 2px 3px rgba(0,0,0,.35))' }, '<svg viewBox="0 0 24 24" width="100%" height="100%"><path d="M5 2.5v17l4.6-4.3 3 6.6 3-1.4-3-6.4h6.2z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>'); if (this.finger && !pointer.dataset.finger) { pointer.dataset.finger = 1; pointer.innerHTML = ''; Object.assign(pointer.style, { width: '46px', height: '46px', margin: '-23px 0 0 -23px', borderRadius: '50%', background: 'rgba(40,40,48,.35)', border: '2px solid rgba(255,255,255,.9)', boxSizing: 'border-box' }); } pointer.style.display = x === null ? 'none' : 'block'; pointer.style.transform = `translate(${x - big * .2}px,${y - big * .1}px) scale(${press !== null && press < .4 ? .88 : 1})`;
      ripple = layer('demo-ripple', { width: '64px', height: '64px', border: '4px solid #2f6fed', borderRadius: '50%', boxSizing: 'border-box' }); ripple.style.opacity = press === null ? 0 : 1 - press; ripple.style.transform = `translate(${x - 32}px,${y - 32}px) scale(${.3 + (press || 0) * .9})`;
      ring = layer('demo-ring', { border: '4px solid #f2a71b', borderRadius: '12px', boxSizing: 'border-box' }); ring.style.opacity = frame ? frame[4] : 0; if (frame) Object.assign(ring.style, { left: frame[0] - 9 + 'px', top: frame[1] - 9 + 'px', width: frame[2] + 18 + 'px', height: frame[3] + 18 + 'px' });
    },
    tick(ms) {                                                // one picture later: scripts, then CSS animations and transitions. Returns whether the picture can have changed
      clock += ms;
      for (let n = 0; n < 500; n++) { const due = [...timers].filter(([, x]) => x.at <= clock).sort((a, b) => a[1].at - b[1].at)[0]; if (!due) break; const [i, x] = due; if (x.every) x.at = Math.max(x.at + x.every, clock - 1000); else timers.delete(i); guarded(x.run); }
      const now = queue; queue = []; now.forEach(([, f]) => guarded(() => f(clock)));
      let moving = 0; const alive = new Set(document.getAnimations());
      for (const a of alive) { if (!known.has(a)) { if (a.playState !== 'running') continue; a.pause(); known.set(a, first ? +a.currentTime || 0 : 0); } const end = a.effect ? a.effect.getComputedTiming().endTime : 0, at = known.get(a) + ms * (a.playbackRate || 1); known.set(a, at); moving++; if (at >= end) { known.delete(a); a.finish(); } else a.currentTime = at; }
      for (const a of known.keys()) if (!alive.has(a)) known.delete(a);
      first = false; const words = values(); if (changed || words !== typed || !sheet || !sheet.isConnected) { cover(); typed = words; } const c = changed || moving > 0 || (now.length > 0 && [...document.querySelectorAll('canvas')].some(c => c.getClientRects().length)); changed = false; return c;
    },
    ready: () => document.readyState === 'complete' && (!document.fonts || document.fonts.status === 'loaded'),
  };
})();
