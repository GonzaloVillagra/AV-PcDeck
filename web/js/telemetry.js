'use strict';
/* OBS status chip and the performance (FPS) view. */

/* ================= OBS ================= */
function renderObs(o) {
  $('st-obs').hidden = !o.connected;
  if (!o.connected) setChip('st-obs', '', 'OBS');
  else if (o.recording) setChip('st-obs', 'rec', (o.rec_time || 'REC').split('.')[0]);
  else if (o.streaming) setChip('st-obs', 'rec', 'Live');
  else setChip('st-obs', 'on', 'OBS');
  document.querySelectorAll('[data-act="obs:record_toggle"]').forEach((el) => el.classList.toggle('lit', !!o.recording));
}

/* ================= Telemetry ================= */
const fpsHist = [];

function setBar(id, valId, pct, text) {
  $(id).style.transform = `scaleX(${pct == null ? 0 : Math.min(100, pct) / 100})`;
  $(valId).textContent = text ?? (pct == null ? '--' : Math.round(pct) + '%');
}
function setTemp(el, v, hot) {
  el.innerHTML = v == null ? '--' : `${Math.round(v)}<small>°C</small>`;
  el.classList.toggle('hot', v != null && v >= hot);
}

function renderTelemetry(t) {
  if (t.fg_exe !== fgExe) detectDesktop(t.fg_exe);
  updateStats(t);
  const fpsEl = $('fps-value');
  if (t.fps != null) {
    fpsEl.textContent = Math.round(t.fps);
    fpsEl.className = 'fps-num' + (t.fps < 30 ? ' bad' : t.fps < 60 ? ' warn' : '');
    $('fps-ft').textContent = `${fmt(t.frametime, 1)} ms`;
    $('fps-app').textContent = t.fps_app || '';
  } else {
    fpsEl.textContent = '--';
    fpsEl.className = 'fps-num';
    $('fps-ft').textContent = '-- ms';
    $('fps-app').textContent = t.hw?.fps ? 'La ventana activa no está dibujando' : 'Captura de FPS no disponible (falta administrador)';
  }
  fpsHist.push(t.fps ?? 0);
  if (fpsHist.length > 120) fpsHist.shift();

  setTemp($('t-cpu-temp'), t.cpu_temp, 85);
  setTemp($('t-gpu-temp'), t.gpu_temp, 83);
  setBar('b-cpu', 'v-cpu', t.cpu);
  setBar('b-gpu', 'v-gpu', t.gpu_load);
  setBar('b-ram', 'v-ram', t.ram_pct, `${fmt(t.ram_used, 1)}G`);
  $('fps-foot').textContent = `↓ ${fmtRate(t.net_down)}   ↑ ${fmtRate(t.net_up)}` + (t.hw && !t.hw.cpu ? '   ·   Sin temperatura de CPU' : '');

  if ($('view-fps').classList.contains('active')) drawSpark();
}

function drawSpark() {
  const c = $('fps-spark');
  const w = c.clientWidth, hgt = c.clientHeight, dpr = devicePixelRatio || 1;
  if (!w) return;
  if (c.width !== Math.round(w * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(hgt * dpr); }
  const g = c.getContext('2d');
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, w, hgt);
  if (fpsHist.length < 2) return;
  const max = Math.max(60, ...fpsHist) * 1.1, step = w / 119;
  const pts = fpsHist.map((v, i) => [w - (fpsHist.length - 1 - i) * step, hgt - 2 - (v / max) * (hgt - 4)]);
  const grad = g.createLinearGradient(0, 0, 0, hgt);
  const acc = getComputedStyle(document.documentElement).getPropertyValue('--emerald').trim() || '#34d399';
  grad.addColorStop(0, acc + '47');
  grad.addColorStop(1, acc + '00');
  g.beginPath();
  pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
  g.lineTo(pts[pts.length - 1][0], hgt); g.lineTo(pts[0][0], hgt); g.closePath();
  g.fillStyle = grad; g.fill();
  g.beginPath();
  pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
  g.strokeStyle = acc; g.lineWidth = 1.5; g.lineJoin = 'round'; g.stroke();
}
