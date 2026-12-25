/* The slide engine. One deck works as a live talk, as a page that plays with its narration, as a handout, and as the frames of a video.
   Every animation is paused and set to an exact moment, so the picture at second 12.4 is always the same picture. */
(() => {
  'use strict';
  const q = new URLSearchParams(location.search), mode = q.has('video') ? 'video' : q.has('print') ? 'print' : 'live', body = document.body;
  const L = window.LESSON || {}, scenes = L.scenes || [], stage = document.getElementById('stage'), slides = [...stage.querySelectorAll(':scope>.slide')];
  const SVG = 'http://www.w3.org/2000/svg', LEAD = .35, FAR = 1000, all = (e, s) => [...e.querySelectorAll(s)], missing = [];
  const make = (tag, set, parent, text) => { const e = document.createElementNS(SVG, tag); for (const k in set) if (set[k] != null) e.setAttribute(k, set[k]); if (text != null) e.textContent = text; parent?.append(e); return e; };
  const complain = t => { missing.push(t); console.error(t); }, where = e => `slide ${slides.indexOf(e.closest('.slide')) + 1}`;
  if (L.format && L.format !== 'wide') body.classList.add(L.format);
  const [W, H] = [stage.offsetWidth, stage.offsetHeight]; body.classList.add(mode);
  let timed = false;                                              // true: the times come from the narration. false: every step waits for a key

  // ---- answers: browsers centre what stands in a button, so it gets one block that begins at the top ----
  all(stage, 'button.option').forEach(e => { const inside = document.createElement('span'); inside.append(...e.childNodes); e.append(inside); });

  // ---- icons: <svg data-icon="lock">, or data-icon on a list item or box ----
  all(stage, '[data-icon]').forEach(e => {
    const art = window.ICONS[e.dataset.icon]; if (!art) return complain(`${where(e)}: there is no icon "${e.dataset.icon}"`);
    const v = e instanceof SVGElement ? e : make('svg', { 'aria-hidden': 'true' }); v.setAttribute('viewBox', '0 0 64 64'); v.classList.add('ico'); v.innerHTML = art;
    all(v, 'path,circle,rect,ellipse').forEach(p => p.setAttribute('pathLength', 1)); if (v !== e) e.prepend(v);
  });

  // ---- code: <pre class="code" data-lang="python"> gets colours and one element per line ----
  const KEYS = new Set('abstract and as assert async await bool boolean break case catch char class const continue def default defer del delete do double elif else enum except export extends extern false final finally float fn for from func function global go goto if impl implements import in include int interface is lambda let long loop match mod module mut namespace new nil none not null nonlocal or override package pass print private protected pub public raise readonly return self short signed sizeof static str string struct super switch template this throw throws trait true try type typedef typeof undefined union unsigned use using var virtual void volatile where while with yield SELECT FROM WHERE INSERT INTO VALUES UPDATE SET DELETE CREATE TABLE JOIN ON GROUP BY ORDER LIMIT AND OR NOT NULL PRIMARY KEY None True False'.split(' '));
  const HASH = /^(py|python|sh|bash|zsh|shell|yaml|yml|toml|ini|conf|ruby|rb|r|make|dockerfile|perl|env)$/, DASH = /^(sql|lua|haskell|ada)$/, MARKUP = /^(html|xml|svg|vue)$/;
  function colour(text, lang) {
    const note = MARKUP.test(lang) ? '<!--[\\s\\S]*?-->' : HASH.test(lang) ? '#[^\\n]*' : DASH.test(lang) ? '--[^\\n]*' : '\\/\\/[^\\n]*|\\/\\*[\\s\\S]*?\\*\\/';
    const find = new RegExp(`(${note})|("""[\\s\\S]*?"""|'''[\\s\\S]*?'''|"(?:\\\\.|[^"\\\\\\n])*"|'(?:\\\\.|[^'\\\\\\n])*'|\`(?:\\\\.|[^\`\\\\])*\`)|(\\b0x[\\da-fA-F]+\\b|\\b\\d[\\d_.]*(?:e[+-]?\\d+)?\\b)|([A-Za-z_$][\\w$]*)(?=(\\s*\\()?)`, 'g');
    const lines = [document.createElement('p')]; let at = 0;
    const add = (t, c) => t.split('\n').forEach((x, i) => { if (i) lines.push(document.createElement('p')); if (!x) return; if (!c) return lines.at(-1).append(x); const e = document.createElement('span'); e.className = c; e.textContent = x; lines.at(-1).append(e); });
    if (lang === 'text') { add(text); return lines; }
    for (const m of text.matchAll(find)) { add(text.slice(at, m.index)); add(m[0], m[1] ? 'c' : m[2] ? 's' : m[3] ? 'n' : KEYS.has(m[4]) ? 'k' : m[5] ? 'f' : ''); at = m.index + m[0].length; }
    add(text.slice(at)); return lines;
  }
  all(stage, 'pre.code').forEach(p => {
    const text = p.textContent.replace(/^\s*\n/, '').replace(/\s+$/, ''), first = +(p.dataset.first || 1), rows = colour(text, (p.dataset.lang || '').toLowerCase()); p.replaceChildren(...rows);
    if ('numbers' in p.dataset) rows.forEach((r, i) => { const n = document.createElement('span'); n.className = 'number'; n.textContent = first + i; r.prepend(n); });
  });

  // ---- terminal: a command types itself, its output follows, the next prompt waits for that output ----
  all(stage, '.win .body').forEach(b => {
    let k = '1', word = '', at = 0, before = null;
    all(b, 'p.cmd,p.out').forEach(p => {
      const cmd = p.classList.contains('cmd'), own = p.dataset.step || p.dataset.word; let t = p;
      if (own) { word = p.dataset.word || ''; k = p.dataset.step || (word ? '' : k); at = +(p.dataset.after || 0); } else if (cmd && before) at += .5;
      if (cmd) { t = document.createElement('b'); t.append(...p.childNodes); p.append(t); t.style.setProperty('--len', [...t.textContent].length); delete p.dataset.step; delete p.dataset.word; delete p.dataset.after; if (before) { p.classList.add('later'); p.wait = before; } }
      if (k) t.dataset.step = k; if (word) t.dataset.word = word; t.dataset.after = at.toFixed(2);
      const takes = cmd ? [...t.textContent].length * .04 + .35 : .09; before = { line: t, takes }; at += takes;
    });
  });

  // ---- what moves without being told how ----
  const OWN = '.link,.packet,.cmd>b,.out,.timer,.ring,mark,.bars>p,.count,svg.ico';
  all(stage, '[data-step],[data-word]').forEach(e => { if (!e.matches(OWN) && !/\b(rise|fade|pop|grow|up|draw|wipe|still)\b/.test(e.getAttribute('class') || '')) e.classList.add(e instanceof SVGElement || e.matches('tr,td,th,.win p,.win span,img') ? 'fade' : 'rise'); });
  all(stage, '.draw').forEach(e => { if (!e.hasAttribute('pathLength')) e.setAttribute('pathLength', 1); });
  all(stage, '.link[data-packet]').forEach(e => { const p = document.createElement('i'); p.className = 'packet'; p.textContent = e.dataset.packet; Object.assign(p.dataset, { ...e.dataset, after: (+(e.dataset.after || 0) + .6).toFixed(2) }); delete p.dataset.packet; delete p.dataset.label; if (!e.dataset.packet) p.classList.add('dot'); e.after(p); });

  // ---- recordings: <div class="shot" data-clip="name"> ----
  all(stage, '[data-clip]').forEach(e => {
    const c = (L.clips || {})[e.dataset.clip], z = document.createElement('div'); z.className = 'zoom'; z.append(...e.childNodes); e.append(z);
    if (!c) return complain(`${where(e)}: footage.json has no clip "${e.dataset.clip}"`);
    if (c.ratio && e.matches('.shot')) e.style.setProperty('--ratio', c.ratio);
    const m = document.createElement(mode === 'video' && c.frames ? 'img' : c.src ? 'video' : 'img'); if (m.tagName === 'VIDEO') { m.muted = true; m.playsInline = true; m.preload = 'auto'; m.src = c.src; } else m.src = c.poster || ''; m.setAttribute('alt', c.about || ''); z.prepend(m); e.media = m; e.clip = c;
  });

  // ---- when: the second at which a step or a spoken word begins, counted from the start of its slide ----
  const clean = w => w.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
  const parts = t => t.replace(/([\u3040-\u30ff\u3400-\u9fff])/g, ' $1 ').split(/\s+/);          // Chinese and Japanese: every sign is a word
  function place(i, e) {
    const steps = scenes[i]?.steps || [], asked = +e.dataset.step || 0;
    if (!e.dataset.word) return { k: asked || 1 };
    const [text, nth] = e.dataset.word.split('#'), want = parts(text).map(clean).filter(Boolean); let left = +nth || 1;
    for (let k = asked || 1; k <= (asked || steps.length); k++) { const w = steps[k - 1]?.words || parts(steps[k - 1]?.text || '').map(x => [x]); for (let a = 0; a + want.length <= w.length; a++) if (want.every((x, n) => clean(w[a + n][0]) === x) && !--left) return { k, t: w[a][1] }; }
    if (steps.length) complain(`slide ${i + 1}: "${text}" is not spoken in ${asked ? 'step ' + asked : 'this scene'}`); return { k: asked || 1 };
  }
  const start = (i, k) => { if (!timed) return (k - 1) * FAR; const s = scenes[i], x = s?.steps[Math.min(k, s.steps.length) - 1]; return x ? Math.max(0, x.start - s.start - LEAD) : 0; };
  const when = (i, e) => { const p = place(i, e), extra = +(e.dataset.after || 0); return (timed && p.t != null ? Math.max(0, p.t - scenes[i].start - .3) : start(i, p.k)) + extra; };

  // ---- size: few words may be large. Letters grow as long as no line breaks anew and everything stays on the slide ----
  function grow(s) {
    const r = s.getBoundingClientRect(), f = r.height / H, css = getComputedStyle(s), first = parseFloat(css.paddingTop) - 1, last = H - parseFloat(css.paddingBottom) + 1;
    const inside = e => { const b = e.getBoundingClientRect(); return (b.top - r.top) / f >= first && (b.bottom - r.top) / f <= last; }, thumb = s.matches('.thumb');
    all(s, '.win').forEach(w => {                                 // a window: as large as its longest line and its height allow
      const b = w.querySelector(':scope>.body,:scope>pre'); if (!b || b.style.getPropertyValue('--code') || w.style.getPropertyValue('--code')) return;
      const { alignSelf, height } = w.style; Object.assign(w.style, { alignSelf: 'stretch', height: '100%' }); b.style.display = 'none'; const bar = w.querySelector(':scope>.bar')?.offsetHeight || 0, tall = w.offsetHeight, room = tall > bar + 60 ? tall : 1e9; Object.assign(w.style, { alignSelf, height }); b.style.display = '';
      w.classList.add('sizing'); for (const n of thumb ? [200, 180, 160, 140, 124, 108, 92] : [56, 52, 48, 44, 40, 37, 34, 32, 30]) { w.style.setProperty('--code', n + 'px'); if (b.scrollWidth <= b.clientWidth && w.offsetHeight <= room + 1 && (inside(w) || room < 1e9)) break; } w.classList.remove('sizing');
    });
    const boxes = all(s, ':is(.points,.card,.steps .row,.options,.bars,table,.split .text) :is(h2,h3,p,li,td,th,b,span),.why').filter(e => !e.closest('.win,svg,.shot') && e.offsetHeight); if (!boxes.length || thumb || body.matches('.tall,.square')) return;
    const fits = () => all(s, ':scope>*,:scope>* *').every(e => e.closest('svg,.win,.shot,.cite,.flow,.map') || !e.offsetHeight || inside(e));
    const before = boxes.map(e => e.offsetHeight); if (fits()) for (const g of [1.3, 1.15]) { s.style.setProperty('--grow', g); if (fits() && boxes.every((e, i) => e.offsetHeight <= before[i] * g + 3 && e.scrollWidth <= (e.clientWidth || 1e9) + 1)) return; } s.style.removeProperty('--grow');
  }

  // ---- arrows and packets between boxes, measured on the finished layout ----
  function wires(s) {
    const items = all(s, '.link,.packet'); if (!items.length) return;
    const z = s.getBoundingClientRect(), f = z.width / W, v = make('svg', { class: 'wires', viewBox: `0 0 ${W} ${H}`, 'aria-hidden': 'true' }); s.prepend(v);
    const box = id => { const e = id && s.querySelector(`[data-id="${CSS.escape(id)}"]`); if (!e) return null; const r = e.getBoundingClientRect(); return { x: (r.left - z.left) / f, y: (r.top - z.top) / f, w: r.width / f, h: r.height / f }; };
    const out = (b, x, y, dx, dy, gap) => { const t = Math.min(dx ? ((dx > 0 ? b.x + b.w : b.x) - x) / dx : 1e9, dy ? ((dy > 0 ? b.y + b.h : b.y) - y) / dy : 1e9) + gap; return [x + dx * t, y + dy * t]; };
    items.forEach(e => {
      const a = box(e.dataset.from), b = box(e.dataset.to); if (!a || !b) return complain(`${where(e)}: an arrow needs data-from and data-to with the data-id of two boxes (${e.dataset.from} to ${e.dataset.to})`);
      let ax = a.x + a.w / 2, ay = a.y + a.h / 2, bx = b.x + b.w / 2, by = b.y + b.h / 2;
      const mid = (p, q, r, t) => { const lo = Math.max(p, r), hi = Math.min(q, t); return hi - lo > 30 ? (lo + hi) / 2 : null; };        // boxes that face each other get a straight arrow
      const my = mid(a.y, a.y + a.h, b.y, b.y + b.h), mx = mid(a.x, a.x + a.w, b.x, b.x + b.w); if (my != null) ay = by = my; else if (mx != null) ax = bx = mx;
      let n = Math.hypot(bx - ax, by - ay) || 1, dx = (bx - ax) / n, dy = (by - ay) / n; const shift = +(e.dataset.shift || 0), bend = +(e.dataset.bend || 0), way = document.documentElement.dir === 'rtl' ? -1 : 1, nx = dy * way, ny = -dx * way;          // the label of a forward arrow is above it, of an answer below
      ax += nx * shift; bx += nx * shift; ay += ny * shift; by += ny * shift;
      let path, tip = [dx, dy], p, r, m, half = 0;
      if (e.matches('.packet')) { half = Math.abs(dx) * e.offsetWidth / 2 + Math.abs(dy) * e.offsetHeight / 2; const free = n - Math.min(a.w, a.h) / 2 - Math.min(b.w, b.h) / 2; if (half * 2 > free * .8) half = 0; }   // a packet stops at the edge of the box, not on its icon
      if (bend) {
        const cx = (ax + bx) / 2 + nx * bend, cy = (ay + by) / 2 + ny * bend, u = Math.hypot(cx - ax, cy - ay), w = Math.hypot(bx - cx, by - cy);
        p = out(a, ax, ay, (cx - ax) / u, (cy - ay) / u, 10); tip = [(bx - cx) / w, (by - cy) / w]; r = out(b, bx, by, -tip[0], -tip[1], 14); path = `M${p[0]} ${p[1]}Q${cx} ${cy} ${r[0]} ${r[1]}`; m = [(p[0] + 2 * cx + r[0]) / 4, (p[1] + 2 * cy + r[1]) / 4];
      } else { p = out(a, ax, ay, dx, dy, 10 + half); r = out(b, bx, by, -dx, -dy, 14 + half); path = `M${p[0]} ${p[1]}L${r[0]} ${r[1]}`; m = [(p[0] + r[0]) / 2, (p[1] + r[1]) / 2]; }
      if (e.matches('.packet')) { e.style.offsetPath = `path("${path}")`; return; }
      const g = make('g', { class: [...e.classList].filter(c => c !== 'link').join(' ') }, v); for (const k of ['step', 'word', 'after', 'out', 'dim']) if (e.dataset[k] != null) g.dataset[k] = e.dataset[k];
      make('path', { class: 'line', d: path, pathLength: e.classList.contains('dashed') ? null : 1 }, g);
      const head = (x, y, tx, ty) => make('path', { class: 'tip', d: `M${x - tx * 20 + ty * 13} ${y - ty * 20 - tx * 13}L${x} ${y}L${x - tx * 20 - ty * 13} ${y - ty * 20 + tx * 13}` }, g);
      if (!e.classList.contains('plain')) head(r[0], r[1], ...tip); if (e.classList.contains('both')) head(p[0], p[1], -dx, -dy);
      if (e.dataset.label) { const flat = Math.abs(dx) >= Math.abs(dy) * .7; e.dataset.label.split('|').forEach((t, k, a) => {
        const back = /[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]/.test(t), l = make('text', { x: m[0] + (flat ? 0 : nx * 24), y: 0, direction: back ? 'rtl' : 'ltr', 'text-anchor': flat ? 'middle' : (nx > 0) !== back ? 'start' : 'end' }, g, t), size = l.getBBox(), line = Math.max(34, size.height * .92);
        l.setAttribute('y', m[1] + (flat ? (ny < 0 ? -17 - size.y - size.height - (a.length - 1 - k) * line : 17 - size.y + k * line) : 10 + (k - (a.length - 1) / 2) * line));
      }); }
    });
  }

  // ---- the timeline of one slide ----
  const mine = slides.map(() => []), ticks = slides.map(() => []), extra = slides.map(() => []);
  function plan(i) {
    const s = slides[i], sc = scenes[i]; mine[i].splice(0).forEach(a => a.cancel()); ticks[i] = []; extra[i] = [];
    const move = (e, frames, at, long, more) => { const a = e.animate(frames, { delay: at * 1000, duration: Math.max(1, long * 1000), fill: 'forwards', easing: 'ease', ...more }); a.pause(); mine[i].push(a); };
    all(s, '[data-step],[data-word],[data-after]').forEach(e => e.style.setProperty('--d', when(i, e).toFixed(3) + 's'));
    all(s, '[data-act]').forEach(e => (e.matches('.ico') ? e : e.querySelector('.ico'))?.style.setProperty('--da', start(i, +e.dataset.act).toFixed(3) + 's'));
    all(s, '.cmd.later').forEach(p => { const d = e => parseFloat(e.style.getPropertyValue('--d')) || 0; p.style.setProperty('--pd', Math.min(d(p.wait.line) + p.wait.takes, d(p.querySelector('b'))).toFixed(3) + 's'); });
    all(s, '[data-out]').forEach(e => move(e, [{ opacity: 1 }, { opacity: 0 }], start(i, +e.dataset.out), .3));
    all(s, '[data-dim]').forEach(e => move(e, [{ opacity: 1 }, { opacity: .35 }], start(i, +e.dataset.dim), .4));
    all(s, '[data-mark]').forEach(b => {                          // "2:3-5 3:8 4:all": step 2 points at lines 3 to 5
      const rows = all(b, 'p'), first = +(b.dataset.first || 1); let was = rows.map(() => -1);
      b.dataset.mark.trim().split(/\s+/).forEach(x => { const [k, which] = x.split(':'), on = rows.map((_, n) => which === 'all' || which.split(',').some(r => { const [a, z] = r.split('-').map(Number); return n + first >= a && n + first <= (z || a); }) ? 1 : 0), at = start(i, +k);
        rows.forEach((r, n) => { const hot = on[n] && which !== 'all'; if (was[n] !== on[n] || hot) move(r, [{ opacity: was[n] === 0 ? .38 : 1, boxShadow: 'inset 0 0 var(--mark)' }, { opacity: on[n] ? 1 : .38, boxShadow: `inset ${hot ? 8 : 0}px 0 var(--mark)` }], at, .35); }); was = on; });
    });
    if (s.matches('.quiz')) {
      const at = start(i, +(s.dataset.answer || Math.max(2, sc?.steps.length || 2)));
      all(s, '.option').forEach(o => 'right' in o.dataset ? move(o, [{ borderColor: 'var(--line)', backgroundColor: 'var(--card)' }, { borderColor: 'var(--good)', backgroundColor: 'var(--good-soft)' }], at, .35) : move(o, [{ opacity: 1 }, { opacity: .45 }], at, .35));
    }
    all(s, '.timer').forEach(e => { const k = +(e.dataset.step || s.dataset.answer || 2), b = timed && sc?.steps[k - 1], a = timed && sc?.steps[k - 2], from = a ? a.end - sc.start : start(i, Math.max(1, k - 1)) + 1.5, to = b && a ? b.start - sc.start - .1 : from + 5; if (to - from > .8) move(e, [{ transform: 'scaleX(1)' }, { transform: 'scaleX(0)' }], from, to - from, { easing: 'linear' }); });
    all(s, '.count').forEach(e => { const to = +e.dataset.to, from = +(e.dataset.from || 0), a = when(i, e), long = +(e.dataset.long || 1.2), n = (e.dataset.to.split('.')[1] || '').length, form = new Intl.NumberFormat(L.language || 'en', { minimumFractionDigits: n, maximumFractionDigits: n, useGrouping: !('plain' in e.dataset) }); ticks[i].push(t => { const p = Math.max(0, Math.min(1, (t - a) / long)); e.textContent = form.format(from + (to - from) * (1 - (1 - p) ** 3)); }); extra[i].push([a, a + long]); });
    all(s, '[data-clip]').forEach(e => { if (!e.clip) return; const as = v => `scale(${1 / v[2]}) translate(${-v[0] * 100}%,${-v[1] * 100}%)`, z = e.firstElementChild; let was = null; const parts = e.clip.parts || []; if (parts.some(p => p.view)) parts.forEach(p => { const to = as(p.view || [0, 0, 1]); if (to !== was) move(z, [{ transform: was || to }, { transform: to }], was ? start(i, p.step) : 0, was ? .9 : 0, { easing: 'cubic-bezier(.45,0,.2,1)' }); was = to; }); });
  }

  // ---- captions inside the picture, for videos that are watched without sound ----
  const cue = L.burn ? document.createElement('div') : null; if (cue) { cue.id = 'cue'; stage.append(cue); body.classList.add('burn'); }
  function caption(i, t) {
    const c = (scenes[i]?.cues || []).find(x => t >= x.from - .001 && t < x.to), id = c ? i + ':' + c.from : '';
    if (cue.now !== id) { cue.now = id; cue.replaceChildren(...(c ? c.lines : []).map(l => { const p = document.createElement('p'), thin = /^[\u2e80-\u9fff\uff00-\uff60]/, wide = /[\u3000-\u303f\uff00-\uff0f\uff1a-\uff20\uff3b-\uff40\uff5b-\uff65]/; p.dir = 'auto'; l.forEach(([w, at], k) => { const e = document.createElement('span'); e.textContent = w; e.at = at; if (k && !(thin.test(w) && thin.test(l[k - 1][0].at(-1)) || wide.test(w[0]) || wide.test(l[k - 1][0].at(-1)))) p.append(' '); p.append(e); }); return p; })); }
    let on = null; cue.querySelectorAll('span').forEach(e => { e.className = ''; if (e.at <= t + .001) on = e; }); if (on) on.className = 'on';
  }

  // ---- painting one moment ----
  let cur = -1;
  function show(i) { if (i === cur) return; slides.forEach((s, k) => s.classList.toggle('on', k === i)); cur = i; }
  function paint(i, t) { show(i); slides[i].getAnimations({ subtree: true }).forEach(a => { a.pause(); a.currentTime = t * 1000; }); ticks[i].forEach(f => f(t)); if (cue) caption(i, t); }
  const spot = t => { let i = scenes.length - 1; while (i > 0 && t < scenes[i].start) i--; return Math.min(i, slides.length - 1); };
  async function frames(i, t) {                                   // the right picture of every recording on this slide
    for (const e of all(slides[i], '[data-clip]')) { const c = e.clip; if (!c?.frames) continue; const at = c.sync ? scenes[i].start + t : t; let a = 0, z = c.frames.length - 1; while (a < z) { const m = (a + z + 1) >> 1; if (c.frames[m][0] <= at + .001) a = m; else z = m - 1; }
      const src = c.folder + c.frames[a][1]; if (e.now !== src) { e.now = src; e.media.src = src; await e.media.decode().catch(() => complain(`missing picture ${src}`)); } }
  }
  const stops = i => [...new Set([1, ...all(slides[i], '[data-step],[data-word]').map(e => place(i, e).k), ...all(slides[i], '[data-out],[data-dim]').map(e => +(e.dataset.out || e.dataset.dim)), ...all(slides[i], '[data-mark]').flatMap(e => e.dataset.mark.trim().split(/\s+/).map(parseFloat)), ...(slides[i].matches('.quiz') ? [+(slides[i].dataset.answer || Math.max(2, scenes[i]?.steps.length || 2))] : [])])].sort((a, b) => a - b);

  window.deck = {
    count: slides.length, width: W, height: H, missing, stops,
    timed(on) { timed = on && !!L.timed; slides.forEach((_, i) => plan(i)); return timed; },
    busy() {                                                      // for every slide: [from, to] of everything that moves, in seconds from its start
      return slides.map((s, i) => { const long = scenes[i]?.duration ?? 0, out = []; show(i); s.getAnimations({ subtree: true }).forEach(x => { const c = x.effect.getComputedTiming(); if (c.endTime > 0) out.push([c.delay / 1000, c.endTime / 1000]); }); out.push(...extra[i]); (scenes[i]?.cues || []).forEach(c => { out.push([c.from, c.from], [c.to, c.to], ...c.lines.flat().map(([, at]) => [at, at])); }); return out.filter(x => x[0] < long).map(x => [Math.max(0, x[0]), Math.min(long, x[1])]).sort((p, q) => p[0] - q[0]); });
    },
    async finish(i, at = 1e5) { paint(i, at); await frames(i, at); }                   // slide i as it looks after so many seconds
  };

  // ---- live: one key, one step ----
  function live() {
    const quiet = matchMedia('(prefers-reduced-motion:reduce)').matches, hud = document.createElement('div'); hud.id = 'hud'; body.append(hud); let i = 0, n = 0, raf = 0, sound = null, notes = null, began = Date.now(), typed = '';
    const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
    function tell() {
      hud.firstChild.textContent = `${i + 1} / ${slides.length}`; history.replaceState(null, '', '#' + (i + 1));
      if (notes && !notes.closed) { const d = notes.document, s = scenes[i], k = stops(i)[n]; d.getElementById('now').replaceChildren(...(s?.steps || []).map((x, j) => { const p = d.createElement('p'); p.textContent = x.text; if (j + 1 < k) p.className = 'past'; return p; })); d.getElementById('next').textContent = 'Next: ' + (scenes[i + 1]?.title || 'the end'); d.getElementById('no').textContent = `${i + 1} / ${slides.length}`; }
    }
    function go(a, b) {
      stop(); cancelAnimationFrame(raf); i = Math.max(0, Math.min(slides.length - 1, a)); const list = stops(i); n = Math.max(0, Math.min(list.length - 1, b)); if (timed) deck.timed(false); tips(); const base = (list[n] - 1) * FAR, t0 = performance.now(); all(stage, '.option').forEach(o => o.classList.remove('right', 'wrong'));
      const run = () => { const t = (performance.now() - t0) / 1000; paint(i, base + (quiet ? FAR - 1 : t)); if (t < 25 && !quiet) raf = requestAnimationFrame(run); }; run(); tell(); all(slides[i], 'video').forEach(v => { v.currentTime = 0; v.play().catch(() => 0); });
    }
    const forward = () => n < stops(i).length - 1 ? go(i, n + 1) : i < slides.length - 1 && go(i + 1, 0), back = () => n > 0 ? go(i, n - 1) : i > 0 && go(i - 1, 99);
    function stop() { if (!sound) return; sound.pause(); sound = null; all(stage, 'video').forEach(v => v.pause()); }
    function play() {
      if (sound) { const at = i; stop(); return go(at, 99); } if (!L.audio || !L.timed) return; cancelAnimationFrame(raf); deck.timed(true); sound = new Audio(L.audio); sound.currentTime = scenes[i].start; const me = sound;
      sound.play().then(() => { const run = () => { if (sound !== me) return; const t = me.currentTime, k = spot(t); if (k !== i) { i = k; tips(); tell(); } paint(i, t - scenes[i].start); all(slides[i], '[data-clip]').forEach(e => { if (e.media?.tagName !== 'VIDEO') return; const at = e.clip.sync ? t : t - scenes[i].start; if (Math.abs(e.media.currentTime - at) > .25) e.media.currentTime = at; if (e.media.paused) e.media.play().catch(() => 0); }); if (me.ended) return stop(); raf = requestAnimationFrame(run); }; run(); }, stop);
    }
    function menu() {
      const old = document.getElementById('menu'); if (old) return old.remove(); const m = document.createElement('nav'); m.id = 'menu'; m.innerHTML = '<h2 style="font-size:34px;margin-bottom:22px"></h2><ol></ol><table>' + [['→ or space', 'next step'], ['← ', 'one step back'], ['Page down / up', 'next / previous slide'], ['P', 'play with the narration'], ['N', 'notes in a second window'], ['F', 'full screen'], ['B', 'black screen'], ['3 Enter', 'go to slide 3'], ['M', 'this list']].map(([a, b]) => `<tr><td><kbd>${a}</kbd></td><td>${b}</td></tr>`).join('') + '</table>';
      m.querySelector('h2').textContent = L.title || document.title; slides.forEach((s, k) => { const li = document.createElement('li'), a = document.createElement('a'); a.href = '#' + (k + 1); a.textContent = s.querySelector('h1,h2')?.textContent || scenes[k]?.title || 'Slide ' + (k + 1); a.onclick = e => { e.preventDefault(); m.remove(); go(k, 0); }; li.append(a); m.querySelector('ol').append(li); }); body.append(m); m.querySelector('a').focus();
    }
    function speaker() {
      notes = open('', 'notes', 'width=960,height=720'); if (!notes) return; const d = notes.document; d.title = 'Notes'; began = Date.now(); d.body.innerHTML = '<style>body{font:26px/1.5 system-ui;margin:0;padding:28px 40px;background:#111;color:#eee}header{display:flex;justify-content:space-between;color:#aaa;font-size:22px}p.past{opacity:.35}#next{color:#aaa;font-size:22px;border-top:1px solid #444;padding-top:16px;margin-top:26px}</style><header><b id="no"></b><span id="time"></span></header><main id="now"></main><p id="next"></p>'; d.onkeydown = key; const t = setInterval(() => { if (notes.closed) return clearInterval(t); d.getElementById('time').textContent = clock((Date.now() - began) / 1000); }, 500); tell();
    }
    function tips() {                                              // data-more="One extra fact." opens behind a small plus sign, never in the video
      all(stage, '.plus,.tip-box').forEach(e => e.remove());
      all(slides[i], '[data-more]').forEach(e => { requestAnimationFrame(() => { const z = stage.getBoundingClientRect(), f = z.width / W, own = getComputedStyle(e), card = own.backgroundColor !== 'rgba(0, 0, 0, 0)' || parseFloat(own.borderTopWidth) > 0 || !e.textContent.trim(), words = document.createRange(), rtl = own.direction === 'rtl', b = document.createElement('button'); words.selectNodeContents(e);
        const r = (card ? e : words).getBoundingClientRect(), gap = card ? 0 : rtl ? -40 : 40, x = Math.max(40, Math.min(W - 40, ((rtl ? r.left : r.right) - z.left) / f + gap)), y = Math.max(40, (r.top - z.top) / f + (card ? 0 : 20)); b.className = 'plus'; b.textContent = '+'; b.setAttribute('aria-label', 'More about this'); b.style.cssText = `left:${x}px;top:${y}px`; slides[i].append(b);
        b.onclick = v => { v.stopPropagation(); const was = b.nextElementSibling?.matches('.tip-box'); all(stage, '.tip-box').forEach(t => t.remove()); if (was) return; const t = document.createElement('div'); t.className = 'tip-box'; t.setAttribute('role', 'status'); t.textContent = e.dataset.more; b.after(t); t.style.left = Math.max(40, Math.min(W - 520, x - 240)) + 'px'; t.style.top = (y + 34 + t.offsetHeight < H - 40 ? y + 34 : y - 34 - t.offsetHeight) + 'px'; }; }); });
    }
    function key(e) {
      if (e.ctrlKey || e.metaKey || e.altKey) return; const k = e.key.toLowerCase(), on = e.target.closest?.('button,a'), to = typed;
      if (k === ' ' && on || k === 'enter' && on) return; if (/^\d$/.test(k)) { typed += k; return; }
      const act = { arrowright: forward, ' ': forward, arrowleft: back, pagedown: () => go(i + 1, 0), pageup: () => go(i - 1, 0), arrowdown: () => go(i + 1, 0), arrowup: () => go(i - 1, 0), home: () => go(0, 0), end: () => go(slides.length - 1, 0), enter: () => to ? go(to - 1, 0) : forward(), f: () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(), b: () => body.classList.toggle('black'), p: play, n: speaker, m: menu, escape: () => document.getElementById('menu')?.remove() }[k];
      typed = ''; if (act) { e.preventDefault(); act(); }
    }
    hud.innerHTML = `<span></span><button type="button" title="Slides and keys (M)">Menu</button>${L.audio && L.timed ? '<button type="button" title="Play with the narration (P)">Play</button>' : ''}`; const b = hud.querySelectorAll('button'); b[0].onclick = menu; if (b[1]) b[1].onclick = play;
    addEventListener('keydown', key); let x0 = null, touched = null; addEventListener('pointerdown', e => { x0 = e.clientX; });
    addEventListener('touchstart', e => { touched = e.touches.length === 1 ? e.touches[0].clientX : null; }, { passive: true }); addEventListener('touchend', e => { const dx = touched == null ? 0 : e.changedTouches[0].clientX - touched; touched = null; if (Math.abs(dx) > 60) dx > 0 ? back() : forward(); });      // a finger that moves makes no click addEventListener('hashchange', () => go((+location.hash.slice(1) || 1) - 1, 0));
    stage.addEventListener('click', e => {
      const o = e.target.closest('.option'); if (o) { const s = o.closest('.slide'), right = 'right' in o.dataset; o.classList.add(right ? 'right' : 'wrong'); if (right) go(i, stops(i).length - 1); return; }
      if (e.target.closest('a,button,.tip-box')) return; const dx = x0 == null ? 0 : e.clientX - x0; dx > 60 ? back() : dx < -60 ? forward() : e.clientX < innerWidth * .25 ? back() : forward();
    });
    go((+location.hash.slice(1) || 1) - 1, 0);
  }

  function paper() {                                               // every slide finished, one per page
    body.classList.add('print'); slides.forEach((s, i) => { s.classList.add('on'); s.getAnimations({ subtree: true }).forEach(a => { a.pause(); a.currentTime = 1e8; }); ticks[i].forEach(f => f(1e5)); });
    const tall = q.has('notes'), page = document.createElement('style'); page.textContent = `@page{size:${W}px ${H + (tall ? 520 : 0)}px;margin:0}`; document.head.append(page);
    if (tall) { body.classList.add('with-notes'); slides.forEach((s, i) => { const n = document.createElement('div'); n.className = 'notes-page'; n.lang = L.language || 'en'; (scenes[i]?.steps || []).forEach(x => { const p = document.createElement('p'); p.textContent = x.text; n.append(p); }); s.after(n); for (let f = 29; n.scrollWidth > n.clientWidth + 4 && f > 16; f--) n.style.fontSize = f + 'px'; }); }
  }

  const fit = () => { if (mode === 'print') return; const k = Math.min(innerWidth / W, innerHeight / H); stage.style.transform = `scale(${k}) translate(-50%,-50%)`; };
  addEventListener('resize', fit); fit();
  document.fonts.ready.then(async () => {
    await Promise.all([...document.fonts].map(f => f.load().catch(() => 0))); stage.classList.add('measure'); slides.forEach(grow); slides.forEach(wires); stage.classList.remove('measure');
    deck.timed(mode === 'video'); if (mode === 'live') live(); if (mode === 'print') paper(); deck.ready = true;
  });
})();
