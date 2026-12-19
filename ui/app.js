'use strict';

const $ = (s) => document.querySelector(s);
const $$ = (s) => Array.from(document.querySelectorAll(s));
const KEINE_BEWEGUNG = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const ICONS = {
  ring: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z',
  wave: 'M4 11v2M8 8v8M12 5v14M16 8v8M20 11v2',
  home: 'M3 11l9-8 9 8M5 10v10h14V10',
  spark: 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z',
  wifi: 'M5 12.5a10 10 0 0 1 14 0M8 15.5a6 6 0 0 1 8 0M12 19h.01',
  bulb: 'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.4 10.9c.6.5.9 1.2.9 2.1h5c0-.9.3-1.6.9-2.1A6 6 0 0 0 12 3z',
  plug: 'M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0V8zM12 17v4',
  lamp: 'M6 21h8M10 21v-6l6-9M13 5l5 3.5-3 4.5-5-3.5z',
  therm: 'M14 14.8V5a2 2 0 1 0-4 0v9.8a4 4 0 1 0 4 0z',
  cloud: 'M7 18a4 4 0 0 1-.5-7.97A5.5 5.5 0 0 1 17 8.5a4.5 4.5 0 0 1 .5 9.5H7z',
  sun: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4',
  rain: 'M7 14a4 4 0 0 1-.5-7.97A5.5 5.5 0 0 1 17 4.5a4.5 4.5 0 0 1 .5 9.5H7zM8 17l-1 3M12 17l-1 3M16 17l-1 3',
  snow: 'M7 14a4 4 0 0 1-.5-7.97A5.5 5.5 0 0 1 17 4.5a4.5 4.5 0 0 1 .5 9.5H7zM8 18h.01M12 18h.01M16 18h.01M10 21h.01M14 21h.01',
  wind: 'M3 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h7',
  drop: 'M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z',
  bolt: 'M13 2L4 14h7l-1 8 9-12h-7z',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  send: 'M4 12h15M13 6l6 6-6 6',
  keys: 'M3 6h18v12H3zM7 10h.01M11 10h.01M15 10h.01M7 14h10',
  ring2: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z',
};

const GERAETE_ANZEIGE = {
  licht: { tag: 'DECKE', icon: 'bulb' },
  lampe: { tag: 'SCHREIBTISCH', icon: 'lamp' },
  monitor: { tag: 'STECKDOSE', icon: 'plug' },
  ring: { tag: 'ARES', icon: 'ring2' },
};
const AUFRUF_NAMEN = {
  wetter_abfragen: 'Wetter',
  aktuelle_zeit: 'Uhrzeit',
  geraet_schalten: 'Haus',
  geraete_status: 'Haus',
};

const state = { view: 'bereit', geraete: {}, wetter: null, busy: false };
let api = null;
let gestartet = false;
let tippTimer = null;

/* ------------------------------------------------------------ Aufbau */
function icon(svg, name) {
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.6');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.innerHTML = '<path d="' + (ICONS[name] || '') + '"></path>';
}

function mount() {
  $$('[data-ico]').forEach((s) => icon(s, s.getAttribute('data-ico')));

  const tpl = $('#ring-tpl');
  $$('.ringbox').forEach((box) => {
    const mitte = box.querySelector('.mid, .bars');
    box.insertBefore(tpl.content.cloneNode(true), mitte);
  });

  const hoehen = [0.25, 0.4, 0.55, 0.35, 0.7, 0.9, 0.6, 1, 0.6, 0.9, 0.7, 0.35, 0.55, 0.4, 0.25];
  $('#bars').innerHTML = hoehen
    .map((h, i) => '<span style="--h:' + (h * 0.5).toFixed(2) + ';animation-delay:-' + ((i * 0.37) % 1.1).toFixed(2) + 's"></span>')
    .join('');

  const grid = $('#grid');
  const vorn = grid.firstChild;
  Object.keys(GERAETE_ANZEIGE).forEach((id) => {
    const z = GERAETE_ANZEIGE[id];
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'card';
    b.id = 'k-' + id;
    b.setAttribute('data-geraet', id);
    b.setAttribute('aria-pressed', 'false');
    b.innerHTML =
      '<span class="tag">' + z.tag + '</span>' +
      '<span class="sym"><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="56" stroke-opacity=".5" stroke-width="1.5"></circle><circle class="spin" cx="60" cy="60" r="48" stroke-width="3" stroke-dasharray="2 6.38"></circle></svg>' +
      '<span class="ic"><svg width="44" height="44"></svg></span></span>' +
      '<span class="foot"><span class="name"></span><span class="sw"><i></i></span></span>';
    icon(b.querySelector('.ic svg'), z.icon);
    grid.insertBefore(b, vorn);
  });
}

/* ------------------------------------------------------------ Ansichten */
function setView(v) {
  state.view = v;
  $('#v-bereit').classList.toggle('active', v === 'bereit');
  $('#v-chat').classList.toggle('active', v === 'chat');
  $('#v-haus').classList.toggle('active', v === 'haus');
  document.body.classList.toggle('is-chat', v === 'chat');
  $$('.nav button').forEach((b) => {
    if (b.getAttribute('data-view') === v) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  });
  if (v === 'chat') setTimeout(() => $('#in').focus(), 30);
}

function anpassen() {
  const s = Math.min(window.innerWidth / 1280, window.innerHeight / 800);
  const x = (window.innerWidth - 1280 * s) / 2;
  const y = (window.innerHeight - 800 * s) / 2;
  $('#stage').style.transform = 'translate(' + x + 'px,' + y + 'px) scale(' + s + ')';
}

/* ------------------------------------------------------------ Uhr */
function uhr() {
  const d = new Date();
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  $('#uhr').textContent = hh + ':' + mm;
  const tage = ['SO', 'MO', 'DI', 'MI', 'DO', 'FR', 'SA'];
  $('#datum').textContent = tage[d.getDay()] + ' · ' + String(d.getDate()).padStart(2, '0') + '.' + String(d.getMonth() + 1).padStart(2, '0') + '.';
  const h = d.getHours();
  const gruss = h >= 5 && h < 11 ? 'Guten Morgen' : h >= 11 && h < 18 ? 'Guten Tag' : 'Guten Abend';
  $('#gruss').textContent = gruss + ', Sir.';
}

/* ------------------------------------------------------------ Haus */
function renderGeraete() {
  const g = state.geraete;
  Object.keys(GERAETE_ANZEIGE).forEach((id) => {
    const k = $('#k-' + id);
    if (!k || !g[id]) return;
    const an = !!g[id].an;
    k.classList.toggle('on', an);
    k.setAttribute('aria-pressed', String(an));
    k.querySelector('.name').textContent = g[id].name;
    k.setAttribute('aria-label', g[id].name + (an ? ', an' : ', aus'));
  });
  $('#b-licht').textContent = g.licht && g.licht.an ? 'AN' : 'AUS';
  $('#b-monitor').textContent = g.monitor && g.monitor.an ? 'AN' : 'AUS';
}

async function umschalten(id) {
  if (!state.geraete[id]) return;
  state.geraete[id].an = !state.geraete[id].an; // sofort zeigen
  renderGeraete();
  try {
    state.geraete = await api.schalten(id);
  } catch (e) {
    state.geraete = await api.geraete();
  }
  renderGeraete();
}

/* ------------------------------------------------------------ Wetter */
function wetterIcon(code) {
  if (code === undefined || code === null) return 'cloud';
  if (code <= 1) return 'sun';
  if (code <= 48) return 'cloud';
  if (code >= 70 && code <= 79) return 'snow';
  return 'rain';
}

function renderWetter() {
  const w = state.wetter;
  const ok = w && !w.fehler;
  const t = ok ? Math.round(w.temperatur_grad_celsius) + '°' : '—';
  const ico = ok ? wetterIcon(w.wettercode) : 'cloud';
  $('#b-aussen').textContent = t;
  $('#b-wind').textContent = ok ? String(Math.round(w.wind_km_pro_stunde)) : '—';
  $('#b-feuchte').textContent = ok ? Math.round(w.luftfeuchte_prozent) + '%' : '—';
  $('#c-ort').textContent = ok ? w.ort : '—';
  $('#c-temp').textContent = t;
  $('#c-gef').textContent = ok ? Math.round(w.gefuehlt_grad_celsius) + '°' : '—';
  $('#c-wind').textContent = ok ? String(Math.round(w.wind_km_pro_stunde)) : '—';
  $('#h-aussen').textContent = t;
  ['#b-wico', '#c-ico', '#h-wico'].forEach((s) => icon($(s), ico));
}

async function wetterLaden() {
  try {
    state.wetter = await api.wetter();
  } catch (e) {
    state.wetter = null;
  }
  renderWetter();
}

/* ------------------------------------------------------------ Gespräch */
function antwortZeigen(text, klasse) {
  const el = $('#antwort');
  clearInterval(tippTimer);
  const laenge = text.length;
  el.className = 'antwort' + (klasse ? ' ' + klasse : '') + (laenge > 140 ? ' small' : laenge > 70 ? ' mid' : '');
  el.scrollTop = 0;
  if (KEINE_BEWEGUNG || klasse === 'leer') {
    el.textContent = text;
    return;
  }
  el.textContent = '';
  let i = 0;
  tippTimer = setInterval(() => {
    i += 2;
    el.textContent = text.slice(0, i);
    if (i >= laenge) clearInterval(tippTimer);
  }, 18);
}

function chipsZeigen(aufrufe) {
  const namen = [];
  (aufrufe || []).forEach((a) => {
    const n = AUFRUF_NAMEN[a] || a;
    if (namen.indexOf(n) < 0) namen.push(n);
  });
  $('#chips').innerHTML = namen
    .map((n) => '<div class="chip"><svg data-ico="bolt" width="20" height="20"></svg><span>' + n + '</span><svg class="ok" data-ico="check" width="18" height="18"></svg></div>')
    .join('');
  $$('#chips [data-ico]').forEach((s) => icon(s, s.getAttribute('data-ico')));
}

async function senden(text) {
  text = (text || '').trim();
  if (!text || state.busy) return;
  state.busy = true;
  $('#in').value = '';
  $('#senden').disabled = true;
  $('#frage').textContent = text;
  $('#chips').innerHTML = '';
  antwortZeigen('…', 'leer');
  $('#v-chat').classList.add('thinking');
  let res;
  try {
    res = await api.fragen(text);
  } catch (e) {
    res = { antwort: 'Verzeihung, Sir. Die Verbindung zur Anwendung ist gestört.', aufrufe: [], fehler: true };
  }
  $('#v-chat').classList.remove('thinking');
  chipsZeigen(res.aufrufe);
  antwortZeigen(res.antwort, res.fehler ? 'err' : '');
  if (res.geraete) {
    state.geraete = res.geraete;
    renderGeraete();
  }
  if ((res.aufrufe || []).indexOf('wetter_abfragen') >= 0) wetterLaden();
  state.busy = false;
  $('#senden').disabled = false;
  $('#in').focus();
}

/* ------------------------------------------------------------ Start */
async function init() {
  mount();
  anpassen();
  uhr();
  setInterval(uhr, 1000);
  window.addEventListener('resize', anpassen);

  $$('.nav button').forEach((b) => b.addEventListener('click', () => setView(b.getAttribute('data-view'))));
  $('#grid').addEventListener('click', (e) => {
    const k = e.target.closest('[data-geraet]');
    if (k) umschalten(k.getAttribute('data-geraet'));
  });
  $('#form').addEventListener('submit', (e) => {
    e.preventDefault();
    senden($('#in').value);
  });
  document.addEventListener('keydown', (e) => {
    const tag = document.activeElement ? document.activeElement.tagName : '';
    if (e.code === 'Space' && state.view === 'bereit' && tag !== 'INPUT') {
      e.preventDefault();
      setView('chat');
    }
  });

  try {
    const s = await api.status();
    state.geraete = s.geraete;
    $('#st-ki').classList.toggle('off', !s.ki_bereit);
    $('#st-ki').setAttribute('aria-label', s.ki_bereit ? 'KI verbunden' : 'KI nicht eingerichtet');
  } catch (e) {
    /* Oberfläche bleibt nutzbar */
  }
  renderGeraete();
  renderWetter();
  wetterLaden();
  setInterval(wetterLaden, 10 * 60 * 1000);
}

/* Vorschau im normalen Browser: index.html?demo */
const DEMO = {
  g: {
    licht: { name: 'Licht', an: false },
    lampe: { name: 'Lampe', an: false },
    monitor: { name: 'Monitor', an: false },
    ring: { name: 'Ring', an: true },
  },
  copy() { return JSON.parse(JSON.stringify(this.g)); },
  async status() { return { ki_bereit: true, ort: 'Demo', geraete: this.copy() }; },
  async geraete() { return this.copy(); },
  async schalten(id) { if (this.g[id]) this.g[id].an = !this.g[id].an; return this.copy(); },
  async wetter() {
    return { ort: 'Demo', temperatur_grad_celsius: 3, gefuehlt_grad_celsius: 0, wind_km_pro_stunde: 12, luftfeuchte_prozent: 81, wetterlage: 'bedeckt', wettercode: 3 };
  },
  async fragen(t) {
    await new Promise((r) => setTimeout(r, 1500));
    const wetter = /wetter/i.test(t);
    return {
      antwort: wetter ? 'Drei Grad, Sir. Ein Mantel wäre ratsam.' : 'Sehr wohl, Sir.',
      aufrufe: wetter ? ['wetter_abfragen'] : [],
      fehler: false,
      geraete: this.copy(),
    };
  },
};

function starten() {
  if (gestartet) return;
  gestartet = true;
  api = window.pywebview.api;
  init();
}

window.addEventListener('pywebviewready', starten);
if (location.search.indexOf('demo') >= 0) {
  window.pywebview = { api: DEMO };
  starten();
} else if (window.pywebview && window.pywebview.api) {
  starten();
}
