/* Looks at one finished slide like a strict colleague. slides.py runs it, and measures the contrast on the picture itself. */
(() => {
  const S = document.getElementById('stage'), W = deck.width, H = deck.height, tall = H > W;
  const slide = i => S.querySelectorAll(':scope>.slide')[i], short = t => t.trim().replace(/\s+/g, ' ').slice(0, 46);
  const seen = e => { let o = 1; for (let x = e; x && x !== S; x = x.parentElement) { const c = getComputedStyle(x); if (c.display === 'none' || c.visibility === 'hidden') return 0; o *= +c.opacity; } return o; };
  function texts(s) {                                        // every visible run of text with its place, size and colour
    const out = [], walk = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      const e = n.parentElement; if (!n.data.trim() || e.closest('style,script,.plus,.tip-box')) continue; const alpha = seen(e); if (alpha < .05) continue;
      const g = document.createRange(); g.selectNodeContents(n); const r = g.getBoundingClientRect(); if (r.width < 2) continue;
      const c = getComputedStyle(e), svg = e instanceof SVGElement, k = svg ? Math.abs(e.getScreenCTM()?.a || 1) : 1;
      const calm = e.closest('.option,[data-dim],[data-mark]') ? 1 : alpha;            // dimmed on purpose: judged at full strength
      out.push({ e, text: short(n.data), x: r.left, y: r.top, r: r.right, b: r.bottom, size: parseFloat(c.fontSize) * k, bold: +c.fontWeight >= 600, colour: svg ? c.fill : c.color, alpha: calm });
    }
    return out;
  }
  window.audit = i => {
    const s = slide(i), t = texts(s), bad = [], say = (level, what) => bad.push([level, what]), X = W * .05 - 1, Y = tall ? H * .1 : H * .05 - 1;
    const free = s.matches('.photo');
    for (const a of t) {
      const box = `"${a.text}"`, shot = a.e.closest('.shot,.cam');
      if (shot) { const r = shot.getBoundingClientRect(); if (a.r > r.left && a.x < r.right && a.b > r.top && a.y < r.bottom && (a.x < r.left + 2 || a.r > r.right - 2 || a.y < r.top + 2 || a.b > r.bottom - 2)) say('fix', `${box} is cut off at the edge of the recording`); continue; }
      if (!free && (a.x < X || a.r > W - X || a.y < Y || a.b > H - Y)) say('fix', `${box} is too close to the edge or outside the picture`);
      else if (!a.e.closest('.cite,.caption') && a.b > H * (tall ? .78 : .915)) say('look', `${box} is so low that captions or player buttons can cover it`);
      if (tall && a.r > W * .9 && a.y > H * .45) say('look', `${box}: apps draw their buttons over this corner of an upright video`);
      if (a.size < 23.5) say('fix', `${box} is ${a.size.toFixed(0)} px high. Nobody reads that on a phone, use 28 or more`); else if (a.size < 27.5 && !a.e.closest('.cite,.bar,small,.win')) say('look', `${box} is only ${a.size.toFixed(0)} px high`);
      const w = a.e.closest('.win,.card,.node,.option,.zoom'); if (w) { const r = w.getBoundingClientRect(), m = w.matches('.win') ? 12 : 0; if (a.r > r.right - m + 1 || a.b > r.bottom + 1 || a.x < r.left - 1) say('fix', `${box} is cut off or sticks out of its box`); }
    }
    const lines = t.filter(a => !a.e.closest('.shot,.cam')), block = e => e.closest('p,li,h1,h2,h3,td,th,text,b,.node,.option,.packet') || e;
    for (let a = 0; a < lines.length; a++) for (let b = a + 1; b < lines.length; b++) { const p = lines[a], q = lines[b], A = block(p.e), B = block(q.e); if (A === B || A.contains(B) || B.contains(A)) continue; if (Math.min(p.r, q.r) - Math.max(p.x, q.x) > 5 && Math.min(p.b, q.b) - Math.max(p.y, q.y) > 7) say('fix', `"${p.text}" and "${q.text}" lie on top of each other`); }
    const solid = [...s.querySelectorAll('.node,.card,.win,.option,.shot,.cam')].filter(e => seen(e) > .05); for (const a of t) for (const e of solid) { if (e.contains(a.e) || a.e.closest('.packet,.tag') || [...solid].some(x => x !== e && x.contains(a.e) && e.contains(x))) continue; const r = e.getBoundingClientRect(); if (Math.min(a.r, r.right) - Math.max(a.x, r.left) > 6 && Math.min(a.b, r.bottom) - Math.max(a.y, r.top) > 6) say('fix', `"${a.text}" runs into the box "${short(e.textContent) || e.className}"`); }
    for (let a = 0; a < solid.length; a++) for (let b = a + 1; b < solid.length; b++) { const p = solid[a], q = solid[b]; if (p.contains(q) || q.contains(p) || p.matches('.cam') || q.matches('.cam')) continue; const x = p.getBoundingClientRect(), y = q.getBoundingClientRect(); if (Math.min(x.right, y.right) - Math.max(x.left, y.left) > 6 && Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top) > 6) say('fix', `the boxes "${short(p.textContent)}" and "${short(q.textContent)}" overlap`); }
    for (const e of solid) { const r = e.getBoundingClientRect(); if (r.left < 20 || r.right > W - 20 || r.top < 20 || r.bottom > H - 20) say('fix', `the box "${short(e.textContent) || e.className}" leaves the picture`); }
    for (const w of s.querySelectorAll('.win>.body,.win>pre')) { const n = [...w.children].filter(e => e.textContent.trim()).length; if (n > 16) say('look', `${n} lines in one window. Show the part you talk about`); const cut = [...w.querySelectorAll('.out')].filter(e => e.offsetHeight > parseFloat(getComputedStyle(e).lineHeight) * 1.5 && !e.textContent.includes('\n')).length; if (cut) say('look', `${cut} line(s) of output are longer than the window and go on below, as in a real terminal. Leave out what nobody needs, or run the command in a narrower window`); if (w.scrollWidth > w.clientWidth + 2) say('fix', `a line in the window is ${w.scrollWidth - w.clientWidth} px too long`); }
    for (const e of s.querySelectorAll('img:not(.zoom img)')) { if (!e.hasAttribute('alt')) say('look', 'a picture has no alt text. Say in one line what it shows, or write alt="" for decoration'); if (e.naturalWidth && e.getBoundingClientRect().width > e.naturalWidth * 1.4) say('look', `a picture of ${e.naturalWidth} px is stretched to ${e.getBoundingClientRect().width.toFixed(0)} px`); }
    const words = t.filter(a => !a.e.closest('.win,.shot,table,.cite')).map(a => a.e.isConnected && a.text).length && [...new Set(t.filter(a => !a.e.closest('.win,.shot,table,.cite')).map(a => block(a.e)))].map(e => e.textContent.trim().split(/\s+/).length).reduce((a, b) => a + b, 0);
    if (words > 65) say('look', `${words} words. People cannot read and listen at the same time: keep what the voice does not say`);
    return { bad, texts: t.map(({ e, ...a }) => ({ ...a, large: a.size >= 60 })), blocks: s.matches('.title,.recap,.quiz') ? [] : [...new Set(lines.map(a => block(a.e)))].filter(e => !e.closest('.win,table')).map(e => e.textContent.trim().replace(/\s+/g, ' ')) };
  };
  window.covered = (i, top) => { deck.finish(i, 1e5); return [...new Set(texts(slide(i)).filter(a => a.b > top + 2 && !a.e.closest('.zoom')).map(a => a.text))]; };       // what lies where the captions are drawn
  window.visible = i => {                                    // for thumbnails: does a word run into a drawing?
    const s = slide(i), drawn = [...s.querySelectorAll('svg.ico')].map(g => [...g.querySelectorAll('path,circle,rect,ellipse')].map(p => p.getBoundingClientRect()).filter(r => r.width || r.height)).filter(r => r.length).map(r => ({ x: Math.min(...r.map(k => k.left)), r: Math.max(...r.map(k => k.right)), y: Math.min(...r.map(k => k.top)), b: Math.max(...r.map(k => k.bottom)) }));
    return texts(s).map(({ e, ...a }) => ({ ...a, large: a.size >= 60, code: !!e.closest('.win,code'), touch: drawn.some(d => a.r > d.x - 14 && a.x < d.r + 14 && Math.min(a.b, d.b) - Math.max(a.y, d.y) > a.size * .4) }));
  };
  window.early = i => {                                      // what can be seen before its step begins
    const out = []; for (const k of deck.stops(i)) { if (k < 2) continue; deck.finish(i, (k - 1) * 1000 - 1); for (const e of slide(i).querySelectorAll(`[data-step="${k}"]:not(.timer):not(mark)`)) { const c = getComputedStyle(e), r = e.getBoundingClientRect(); if (e.matches('.link,.bars>p,.count,svg.ico,.wires g')) continue; if (seen(e) > .05 && r.width > 2 && r.height > 2 && !c.clipPath.includes('100%') && !(parseFloat(c.strokeDashoffset) >= .99)) out.push(`"${short(e.textContent) || e.getAttribute('class')}" is visible before step ${k}`); } } return [...new Set(out)];
  };
  window.late = (i, long) => { deck.finish(i, 0); let end = 0; slide(i).getAnimations({ subtree: true }).forEach(a => { end = Math.max(end, a.effect.getComputedTiming().endTime / 1000); }); return end - long; };
})();
