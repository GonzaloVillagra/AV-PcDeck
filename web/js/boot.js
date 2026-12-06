'use strict';
/* Startup. Loaded last: everything it calls is defined by then. */

// Server messages by type `t`
const handlers = {
  telemetry: renderTelemetry,
  audio: renderAudio,
  obs: renderObs,
  apps_running: (m) => { running = m.running || {}; paintRunning(); paintDeckState(); },
  desktops_changed: () => { if (!deckEditing && !sheetOpen) loadDesktops(); },
  apps_changed: () => loadApps(),
  ack(m) {
    const b = pending.get(m.id); pending.delete(m.id);
    if (b) flash(b, 'ok');
    if (m.msg) toast(m.msg);
  },
  error(m) {
    for (const [id, b] of pending) { flash(b, 'err'); pending.delete(id); }
    toast(m.msg, true);
    vibrate([30, 40, 30]);
  },
};

requestWake();
document.body.classList.add('offline');
setBars(localStorage.getItem('barsOff') === '1');
applyAppearance();
applyDeviceProfile();
wake();
paintMixView();
showView(localStorage.getItem('tab') || 'deck');
loadDesktops();
loadApps();
connect();
// First open on this device: measure it and let the user confirm the profile.
setTimeout(maybeOpenDeviceWizard, 4000);  // normally sooner: right after /api/config arrives

// update() every launch: the offline copy must be the latest one, it is what opens when the cable is out.
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').then((r) => r.update()).catch(() => {});
