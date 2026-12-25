/* SCORM 1.2 for one video: remembers the place, counts the seconds that were really watched, and reports "completed" at 90 percent. */
(() => {
  const search = w => { for (let n = 0; w && n < 12; n++) { try { if (w.API) return w.API; } catch (e) { return null; } if (w.parent === w) break; w = w.parent; } return null; };
  let opener = null; try { opener = window.top.opener || window.opener; } catch (e) { /* another website */ }
  const api = search(window) || search(opener), v = document.getElementById('v'); if (!api || !v) return;
  if (String(api.LMSInitialize('')) === 'false') return;
  const get = k => String(api.LMSGetValue(k) || ''), set = (k, x) => api.LMSSetValue(k, String(x)), began = Date.now(), two = n => String(n).padStart(2, '0');
  let done = /completed|passed/.test(get('cmi.core.lesson_status')), closed = false, saved = 0, last = -1; const seen = new Set();
  get('cmi.suspend_data').split(',').forEach(r => { const [a, b] = r.split('-').map(Number); if (b >= a) for (let i = a; i <= b; i++) seen.add(i); });
  const ranges = () => { const s = [...seen].sort((a, b) => a - b), out = []; s.forEach(i => { const l = out[out.length - 1]; if (l && i === l[1] + 1) l[1] = i; else out.push([i, i]); }); return out.map(r => r.join('-')).join(',').slice(0, 4000); };
  if (!done) set('cmi.core.lesson_status', 'incomplete');
  const place = parseFloat(get('cmi.core.lesson_location')) || 0; const jump = () => { if (place > 3 && place < v.duration - 5) v.currentTime = place; }; v.readyState ? jump() : v.addEventListener('loadedmetadata', jump, { once: true });
  const save = () => { set('cmi.core.lesson_location', v.ended ? 0 : Math.floor(v.currentTime)); set('cmi.suspend_data', ranges()); api.LMSCommit(''); saved = Date.now(); };
  v.addEventListener('seeking', () => { last = -1; });
  v.addEventListener('timeupdate', () => {
    const t = v.currentTime; if (!v.seeking && (!v.paused || v.ended)) { const near = last >= 0 && t >= last && t - last < 1 + v.playbackRate; for (let i = Math.floor(near ? last : t); i <= t; i++) seen.add(i); last = t; }
    if (!done && v.duration && seen.size >= v.duration * .9) { done = true; set('cmi.core.lesson_status', 'completed'); save(); } else if (Date.now() - saved > 30000) save();
  });
  v.addEventListener('pause', save);
  const close = () => { if (closed) return; closed = true; const s = Math.round((Date.now() - began) / 1000); set('cmi.core.session_time', `${String(Math.floor(s / 3600)).padStart(4, '0')}:${two(Math.floor(s / 60) % 60)}:${two(s % 60)}`); set('cmi.core.exit', done ? '' : 'suspend'); save(); api.LMSFinish(''); };
  addEventListener('pagehide', close); addEventListener('beforeunload', close);
})();
