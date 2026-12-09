"""Realistic Official FIA/F1-style Live Broadcast Circuit & Driver Tracker (CCv2)."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

import streamlit as st

_HTML = """
<div class="f1-broadcast-panel" id="broadcast-root">
  <div class="f1-panel-header">
    <div class="f1-header-left">
      <span class="f1-status-dot"></span>
      <span class="f1-session-label" id="session-label">FIA LIVE TRACKER · ABU DHABI GRAND PRIX</span>
    </div>
    <div class="circuit-tabs" role="tablist" aria-label="Grand Prix Circuit Selector">
      <button type="button" class="circuit-tab active" data-circuit="yas_marina">Yas Marina</button>
      <button type="button" class="circuit-tab" data-circuit="silverstone">Silverstone</button>
      <button type="button" class="circuit-tab" data-circuit="monza">Monza</button>
    </div>
  </div>

  <div class="f1-panel-body">
    <div class="f1-circuit-wrap">
      <canvas id="track-canvas" aria-label="Official Formula 1 circuit telemetry map"></canvas>
      <div class="circuit-corner-meta">
        <span class="meta-item" id="circuit-meta">5.281 KM · 16 CORNERS · NIGHT CIRCUIT</span>
        <span class="meta-hint">Click any driver or sector on map to query</span>
      </div>
      <div class="track-tooltip" id="track-tooltip" hidden></div>
    </div>

    <div class="f1-timing-panel">
      <div class="timing-head">
        <span>DRIVER TELEMETRY</span>
        <span class="timing-sub">2024 GRID</span>
      </div>
      <div class="timing-list" id="timing-list"></div>
      <div class="sector-strip">
        <button type="button" class="sec-btn" data-sector="0"><i class="dot s1"></i>S1 · Teams</button>
        <button type="button" class="sec-btn" data-sector="1"><i class="dot s2"></i>S2 · Circuits</button>
        <button type="button" class="sec-btn" data-sector="2"><i class="dot s3"></i>S3 · Records</button>
      </div>
    </div>
  </div>

  <div class="f1-ticker-bar">
    <span class="ticker-badge">RACE CONTROL</span>
    <span class="ticker-text" id="ticker-text">Live circuit telemetry synced. Click any driver on the timing tower or track to ask Apex Agent.</span>
  </div>
</div>
"""

_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

* {
  box-sizing: border-box;
}

.f1-broadcast-panel {
  background: linear-gradient(160deg, #0d1119 0%, #090c12 100%);
  border: 1px solid #222a3a;
  border-top: 2px solid #e10600;
  border-radius: 14px;
  padding: 10px 14px;
  color: #e2e8f0;
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.36);
}

.f1-panel-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.f1-header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.f1-status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #e10600;
  box-shadow: 0 0 8px rgba(225, 6, 0, 0.7);
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.f1-session-label {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.14em;
  color: #cbd5e1;
}

.circuit-tabs {
  display: inline-flex;
  background: #07090e;
  border: 1px solid #212938;
  border-radius: 8px;
  padding: 2px;
  gap: 2px;
}

.circuit-tab {
  border: none;
  background: transparent;
  color: #8f9bb0;
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}

.circuit-tab:hover {
  color: #f1f5f9;
}

.circuit-tab.active {
  background: #1a2130;
  color: #ffffff;
  box-shadow: inset 0 -2px 0 #e10600;
}

.f1-panel-body {
  display: grid;
  grid-template-columns: minmax(0, 1.9fr) minmax(240px, 1fr);
  gap: 12px;
  margin-top: 9px;
}

@media (max-width: 820px) {
  .f1-panel-body {
    grid-template-columns: 1fr;
  }
}

.f1-circuit-wrap {
  position: relative;
  background: radial-gradient(ellipse at center, #111724 0%, #090c12 100%);
  border: 1px solid #1e2636;
  border-radius: 10px;
  overflow: hidden;
}

#track-canvas {
  width: 100%;
  height: 195px;
  display: block;
  cursor: pointer;
}

.circuit-corner-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 5px 10px;
  background: rgba(7, 9, 14, 0.85);
  border-top: 1px solid #1b2231;
  font-size: 10px;
  letter-spacing: 0.08em;
  color: #8b98ae;
}

.meta-hint {
  color: #64748b;
}

.track-tooltip {
  position: absolute;
  pointer-events: none;
  background: rgba(10, 14, 22, 0.96);
  border: 1px solid #e10600;
  color: #f8fafc;
  padding: 5px 9px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
  z-index: 4;
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.55);
}

.f1-timing-panel {
  background: #0a0d14;
  border: 1px solid #1e2636;
  border-radius: 10px;
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 6px;
}

.timing-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: #94a3b8;
  padding-bottom: 4px;
  border-bottom: 1px solid #1a2130;
}

.timing-sub {
  color: #e10600;
}

.timing-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.drv-btn {
  display: grid;
  grid-template-columns: 18px 3px 40px 1fr auto;
  align-items: center;
  gap: 7px;
  padding: 5px 7px;
  background: #101521;
  border: 1px solid #1d2536;
  border-radius: 6px;
  color: #e2e8f0;
  font-size: 11.5px;
  cursor: pointer;
  text-align: left;
  transition: border-color 0.14s ease, background 0.14s ease;
}

.drv-btn:hover {
  border-color: #e10600;
  background: #161d2d;
}

.drv-pos {
  font-size: 10.5px;
  font-weight: 700;
  color: #8b98ae;
  font-variant-numeric: tabular-nums;
}

.drv-accent {
  height: 14px;
  border-radius: 2px;
}

.drv-code {
  font-weight: 800;
  letter-spacing: 0.04em;
}

.drv-team {
  font-size: 10.5px;
  color: #8b98ae;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.drv-gap {
  font-size: 10.5px;
  font-weight: 600;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
}

.sector-strip {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 5px;
}

.sec-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  border: 1px solid #232b3d;
  background: #101521;
  color: #cbd5e1;
  font-size: 10px;
  font-weight: 600;
  padding: 5px 4px;
  border-radius: 6px;
  cursor: pointer;
  transition: border-color 0.14s ease, color 0.14s ease;
}

.sec-btn:hover {
  border-color: #64748b;
  color: #ffffff;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  display: inline-block;
}
.dot.s1 { background: #e10600; }
.dot.s2 { background: #38bdf8; }
.dot.s3 { background: #f59e0b; }

.f1-ticker-bar {
  margin-top: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 9px;
  border-radius: 7px;
  background: #07090e;
  border: 1px solid #1b2231;
  font-size: 11px;
}

.ticker-badge {
  background: rgba(225, 6, 0, 0.16);
  border: 1px solid rgba(225, 6, 0, 0.45);
  color: #fca5a5;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.12em;
  padding: 2px 7px;
  border-radius: 4px;
  flex-shrink: 0;
}

.ticker-text {
  color: #b7c3d6;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
"""

_JS = """
const INSTANCES = new WeakMap();

const DRIVERS = [
  {
    code: "VER",
    num: 1,
    team: "Red Bull",
    color: "#3671C6",
    accent: "#FFD000",
    baseSpeed: 0.122,
    gap: "Interval",
    prompt: "What does the knowledge base say about Max Verstappen, Red Bull Racing in 2024, and his F1 championship records?",
  },
  {
    code: "LEC",
    num: 16,
    team: "Ferrari",
    color: "#E8002D",
    accent: "#FFFFFF",
    baseSpeed: 0.121,
    gap: "+1.184",
    prompt: "Tell me about Scuderia Ferrari's 2024 drivers, powertrain, and all-time Constructors' Championships from the knowledge base.",
  },
  {
    code: "NOR",
    num: 4,
    team: "McLaren",
    color: "#FF8000",
    accent: "#111111",
    baseSpeed: 0.120,
    gap: "+2.451",
    prompt: "Who drives for McLaren F1 Team in 2024, what powertrain do they use, and how many Constructors' Championships does McLaren have?",
  },
  {
    code: "HAM",
    num: 44,
    team: "Mercedes",
    color: "#00D2BE",
    accent: "#0F172A",
    baseSpeed: 0.119,
    gap: "+3.902",
    prompt: "What are Lewis Hamilton's 2024 team details and all-time Formula 1 records in the knowledge base?",
  },
  {
    code: "ALO",
    num: 14,
    team: "Aston Martin",
    color: "#229971",
    accent: "#CEDC00",
    baseSpeed: 0.118,
    gap: "+6.240",
    prompt: "What does the F1 knowledge base say about Fernando Alonso's 2024 team and his all-time career records?",
  },
];

const CIRCUITS = {
  yas_marina: {
    label: "FIA LIVE TRACKER · ABU DHABI GRAND PRIX (YAS MARINA)",
    meta: "5.281 KM · YAS MARINA CIRCUIT · UNITED ARAB EMIRATES",
    points: [
      [0.14, 0.78],
      [0.44, 0.78],
      [0.64, 0.74],
      [0.84, 0.64],
      [0.88, 0.42],
      [0.74, 0.24],
      [0.54, 0.24],
      [0.42, 0.38],
      [0.29, 0.22],
      [0.14, 0.28],
      [0.12, 0.52],
    ],
  },
  silverstone: {
    label: "FIA LIVE TRACKER · BRITISH GRAND PRIX (SILVERSTONE)",
    meta: "5.891 KM · SILVERSTONE CIRCUIT · UNITED KINGDOM",
    points: [
      [0.24, 0.80],
      [0.56, 0.82],
      [0.82, 0.74],
      [0.86, 0.50],
      [0.72, 0.26],
      [0.52, 0.20],
      [0.36, 0.34],
      [0.26, 0.22],
      [0.14, 0.38],
      [0.18, 0.60],
    ],
  },
  monza: {
    label: "FIA LIVE TRACKER · ITALIAN GRAND PRIX (MONZA)",
    meta: "5.793 KM · AUTODROMO NAZIONALE MONZA · ITALY",
    points: [
      [0.16, 0.74],
      [0.54, 0.76],
      [0.85, 0.72],
      [0.88, 0.48],
      [0.74, 0.24],
      [0.46, 0.26],
      [0.28, 0.42],
      [0.16, 0.34],
      [0.12, 0.56],
    ],
  },
};

const SECTORS = [
  { label: "Sector 1 · 2024 Teams & Grid", color: "#e10600", t: 0.14, prompt: "Who are all the teams, drivers, and powertrains in the 2024 F1 season?" },
  { label: "Sector 2 · 2024 Host Countries & Circuits", color: "#38bdf8", t: 0.48, prompt: "Which 21 countries and circuits host the 2024 Formula 1 Grand Prix races?" },
  { label: "Sector 3 · All-Time F1 Records", color: "#f59e0b", t: 0.82, prompt: "Who holds the all-time F1 records for career points, wins, poles, and championships?" },
];

function catmullRom(p0, p1, p2, p3, t) {
  const t2 = t * t;
  const t3 = t2 * t;
  return [
    0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
    0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
  ];
}

function buildTrack(rawPts, stepsPerSeg = 26) {
  const pts = [];
  const n = rawPts.length;
  for (let i = 0; i < n; i++) {
    const p0 = rawPts[(i - 1 + n) % n];
    const p1 = rawPts[i];
    const p2 = rawPts[(i + 1) % n];
    const p3 = rawPts[(i + 2) % n];
    for (let s = 0; s < stepsPerSeg; s++) {
      pts.push(catmullRom(p0, p1, p2, p3, s / stepsPerSeg));
    }
  }

  const lengths = [0];
  let total = 0;
  for (let i = 1; i <= pts.length; i++) {
    const a = pts[i - 1];
    const b = pts[i % pts.length];
    total += Math.hypot(b[0] - a[0], b[1] - a[1]);
    lengths.push(total);
  }

  // Estimate local corner curvature so cars brake into tight corners and accelerate onto straights
  const curvature = pts.map((_, idx) => {
    const prev = pts[(idx - 3 + pts.length) % pts.length];
    const curr = pts[idx];
    const next = pts[(idx + 3) % pts.length];
    const a1 = Math.atan2(curr[1] - prev[1], curr[0] - prev[0]);
    const a2 = Math.atan2(next[1] - curr[1], next[0] - curr[0]);
    let d = Math.abs(a2 - a1);
    if (d > Math.PI) d = 2 * Math.PI - d;
    return Math.min(1, d / 0.85);
  });

  return { pts, lengths, total, curvature };
}

const TRACK_CACHE = Object.fromEntries(
  Object.entries(CIRCUITS).map(([k, cfg]) => [k, buildTrack(cfg.points)])
);

function sampleTrack(track, normT, w, h) {
  const wrapped = ((normT % 1) + 1) % 1;
  const target = wrapped * track.total;
  let lo = 0;
  let hi = track.pts.length - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (track.lengths[mid] <= target) lo = mid;
    else hi = mid - 1;
  }
  const segLen = track.lengths[lo + 1] - track.lengths[lo] || 1;
  const alpha = (target - track.lengths[lo]) / segLen;
  const a = track.pts[lo];
  const b = track.pts[(lo + 1) % track.pts.length];
  const x = (a[0] + (b[0] - a[0]) * alpha) * w;
  const y = (a[1] + (b[1] - a[1]) * alpha) * h;
  const angle = Math.atan2((b[1] - a[1]) * h, (b[0] - a[0]) * w);
  const curve = track.curvature[lo] || 0;
  return { x, y, angle, curve };
}

function drawBroadcastCar(ctx, x, y, angle, car, hovered, showSlipstream) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);

  // Subtle aero wake trail
  const trailLen = showSlipstream ? 28 : 16;
  const grad = ctx.createLinearGradient(-trailLen, 0, 2, 0);
  grad.addColorStop(0, "rgba(0,0,0,0)");
  grad.addColorStop(1, car.color + (showSlipstream ? "99" : "44"));
  ctx.fillStyle = grad;
  ctx.fillRect(-trailLen, -2.5, trailLen, 5);

  if (hovered) {
    ctx.beginPath();
    ctx.arc(0, 0, 14, 0, Math.PI * 2);
    ctx.strokeStyle = "#f8fafc";
    ctx.lineWidth = 1.4;
    ctx.stroke();
  }

  // Tires (subtle carbon rubber)
  ctx.fillStyle = "#090b10";
  ctx.fillRect(-7.5, -6.2, 4.6, 2.4);
  ctx.fillRect(-7.5, 3.8, 4.6, 2.4);
  ctx.fillRect(3.4, -6.0, 4.4, 2.3);
  ctx.fillRect(3.4, 3.7, 4.4, 2.3);

  // Rear wing
  ctx.fillStyle = car.accent;
  ctx.fillRect(-9.5, -5.2, 2, 10.4);

  // Sleek carbon chassis
  ctx.fillStyle = car.color;
  ctx.beginPath();
  ctx.moveTo(10.5, 0);
  ctx.lineTo(3.8, -2.3);
  ctx.lineTo(-3.5, -3.8);
  ctx.lineTo(-8.5, -2.5);
  ctx.lineTo(-8.5, 2.5);
  ctx.lineTo(-3.5, 3.8);
  ctx.lineTo(3.8, 2.3);
  ctx.closePath();
  ctx.fill();

  // Front wing
  ctx.fillStyle = car.accent;
  ctx.fillRect(8.4, -5.5, 2, 11);

  // Helmet / halo
  ctx.fillStyle = "#0b0f17";
  ctx.beginPath();
  ctx.arc(0, 0, 1.8, 0, Math.PI * 2);
  ctx.fill();

  // Subtle red ERS rain light
  ctx.fillStyle = "#e10600";
  ctx.fillRect(-9.2, -0.9, 1.2, 1.8);

  ctx.restore();

  // Minimalist FIA broadcast tag
  ctx.save();
  ctx.font = "700 9.5px Inter, sans-serif";
  ctx.fillStyle = hovered ? "#ffffff" : "#cbd5e1";
  ctx.textAlign = "center";
  ctx.fillText(car.code, x, y - 11);
  ctx.restore();
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const canvas = parentElement.querySelector("#track-canvas");
  if (!canvas) return;

  let state = INSTANCES.get(parentElement);
  const applyData = (nextData) => {
    if (!state) return;
    state.data = nextData || {};
    const ticker = parentElement.querySelector("#ticker-text");
    if (ticker && state.data.radioMessage) {
      ticker.textContent = state.data.radioMessage;
    }
    if (state.data.pulseBurst && state.data.pulseBurst !== state.lastPulseId) {
      state.lastPulseId = state.data.pulseBurst;
      state.boostUntil = performance.now() + 2600;
    }
  };

  if (state) {
    applyData(data);
    return;
  }

  const ctx = canvas.getContext("2d");
  const cars = DRIVERS.map((d, idx) => ({
    ...d,
    progress: (0.97 - idx * 0.048 + 1) % 1,
    laneOffset: idx % 2 === 0 ? -3.2 : 3.2,
    screenX: 0,
    screenY: 0,
  }));

  state = {
    data: data || {},
    circuitKey: "yas_marina",
    cars,
    hovered: null,
    boostUntil: 0,
    lastPulseId: null,
    lastTs: performance.now(),
    rafId: 0,
    destroyed: false,
    ro: null,
  };
  INSTANCES.set(parentElement, state);
  applyData(data);

  const emitQuestion = (prompt, label) => {
    const ticker = parentElement.querySelector("#ticker-text");
    if (ticker) {
      ticker.textContent = `Querying F1 knowledge base: ${label}…`;
    }
    setTriggerValue("ask_question", { id: `${Date.now()}-${Math.random()}`, prompt });
  };

  // Render clean FIA timing list once (and update clicks)
  const listEl = parentElement.querySelector("#timing-list");
  if (listEl) {
    listEl.innerHTML = "";
    DRIVERS.forEach((d, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "drv-btn";
      btn.innerHTML = `
        <span class="drv-pos">${idx + 1}</span>
        <span class="drv-accent" style="background:${d.color}"></span>
        <span class="drv-code">${d.code}</span>
        <span class="drv-team">${d.team}</span>
        <span class="drv-gap">${d.gap}</span>
      `;
      btn.onclick = () => emitQuestion(d.prompt, `${d.code} · ${d.team}`);
      listEl.appendChild(btn);
    });
  }

  // Circuit switcher tabs
  parentElement.querySelectorAll(".circuit-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      const key = tab.getAttribute("data-circuit");
      if (!key || !CIRCUITS[key]) return;
      state.circuitKey = key;
      parentElement.querySelectorAll(".circuit-tab").forEach((t) => {
        t.classList.toggle("active", t === tab);
      });
      const titleEl = parentElement.querySelector("#session-label");
      const metaEl = parentElement.querySelector("#circuit-meta");
      if (titleEl) titleEl.textContent = CIRCUITS[key].label;
      if (metaEl) metaEl.textContent = CIRCUITS[key].meta;
    });
  });

  parentElement.querySelectorAll(".sec-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.getAttribute("data-sector"));
      const sec = SECTORS[idx];
      if (sec) emitQuestion(sec.prompt, sec.label);
    });
  });

  const resize = () => {
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.max(300, Math.floor(rect.width * dpr));
    canvas.height = Math.max(180, Math.floor(rect.height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  resize();
  if (typeof ResizeObserver !== "undefined") {
    state.ro = new ResizeObserver(resize);
    state.ro.observe(canvas);
  }

  const findHit = (mx, my, w, h) => {
    const track = TRACK_CACHE[state.circuitKey];
    for (const c of state.cars) {
      if (Math.hypot(mx - c.screenX, my - c.screenY) < 16) {
        return { type: "car", item: c, x: c.screenX, y: c.screenY, label: `#${c.num} ${c.code} (${c.team}) — Click to ask Apex` };
      }
    }
    for (const s of SECTORS) {
      const p = sampleTrack(track, s.t, w, h);
      if (Math.hypot(mx - p.x, my - p.y) < 15) {
        return { type: "sector", item: s, x: p.x, y: p.y, label: `${s.label} — Click to ask Apex` };
      }
    }
    return null;
  };

  canvas.addEventListener("mousemove", (e) => {
    const rect = canvas.getBoundingClientRect();
    const hit = findHit(e.clientX - rect.left, e.clientY - rect.top, rect.width, rect.height);
    state.hovered = hit;
    const tip = parentElement.querySelector("#track-tooltip");
    if (tip) {
      if (hit) {
        tip.hidden = false;
        tip.textContent = hit.label;
        tip.style.left = `${Math.min(rect.width - 190, Math.max(8, hit.x + 12))}px`;
        tip.style.top = `${Math.max(8, hit.y - 28)}px`;
      } else {
        tip.hidden = true;
      }
    }
  });

  canvas.addEventListener("mouseleave", () => {
    state.hovered = null;
    const tip = parentElement.querySelector("#track-tooltip");
    if (tip) tip.hidden = true;
  });

  canvas.addEventListener("click", (e) => {
    const rect = canvas.getBoundingClientRect();
    const hit = findHit(e.clientX - rect.left, e.clientY - rect.top, rect.width, rect.height);
    if (hit) {
      emitQuestion(hit.item.prompt, hit.type === "car" ? `${hit.item.code} · ${hit.item.team}` : hit.item.label);
    }
  });

  const frame = (now) => {
    if (state.destroyed) return;
    const dt = Math.min(0.05, (now - state.lastTs) / 1000);
    state.lastTs = now;

    const rect = canvas.getBoundingClientRect();
    const w = rect.width || 640;
    const h = rect.height || 195;
    const track = TRACK_CACHE[state.circuitKey];

    ctx.clearRect(0, 0, w, h);

    // Subtle telemetry map coordinate hairlines
    ctx.strokeStyle = "rgba(148, 163, 184, 0.04)";
    ctx.lineWidth = 1;
    for (let gx = 40; gx < w; gx += 48) {
      ctx.beginPath();
      ctx.moveTo(gx, 0);
      ctx.lineTo(gx, h);
      ctx.stroke();
    }

    const drawRibbon = () => {
      ctx.beginPath();
      track.pts.forEach((pt, idx) => {
        const px = pt[0] * w;
        const py = pt[1] * h;
        if (idx === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.closePath();
    };

    // Subtle red/white kerb edge accents
    drawRibbon();
    ctx.strokeStyle = "rgba(225, 6, 0, 0.35)";
    ctx.lineWidth = 22;
    ctx.lineJoin = "round";
    ctx.stroke();

    // Crisp asphalt corridor
    drawRibbon();
    ctx.strokeStyle = "#1b2333";
    ctx.lineWidth = 17;
    ctx.stroke();

    // Center telemetry line
    drawRibbon();
    ctx.strokeStyle = "rgba(226, 232, 240, 0.14)";
    ctx.lineWidth = 1.2;
    ctx.stroke();

    // Sector color arcs around the map
    const drawSectorArc = (startNorm, endNorm, color) => {
      ctx.save();
      ctx.beginPath();
      const total = track.pts.length;
      const sIdx = Math.floor(startNorm * total);
      const eIdx = Math.floor(endNorm * total);
      for (let i = sIdx; i <= eIdx; i++) {
        const pt = track.pts[i % total];
        const px = pt[0] * w;
        const py = pt[1] * h;
        if (i === sIdx) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.4;
      ctx.globalAlpha = 0.72;
      ctx.stroke();
      ctx.restore();
    };
    drawSectorArc(0.02, 0.31, "#e10600");
    drawSectorArc(0.34, 0.64, "#38bdf8");
    drawSectorArc(0.67, 0.96, "#f59e0b");

    // Start / Finish timing line
    const sf = sampleTrack(track, 0.0, w, h);
    ctx.save();
    ctx.translate(sf.x, sf.y);
    ctx.rotate(sf.angle);
    ctx.fillStyle = "#f8fafc";
    ctx.fillRect(-1.5, -10, 3, 20);
    ctx.restore();

    // Sector gate dots
    SECTORS.forEach((sec) => {
      const p = sampleTrack(track, sec.t, w, h);
      const hov = state.hovered?.type === "sector" && state.hovered.item === sec;
      ctx.save();
      ctx.beginPath();
      ctx.arc(p.x, p.y, hov ? 7.5 : 5, 0, Math.PI * 2);
      ctx.fillStyle = sec.color;
      ctx.fill();
      ctx.lineWidth = 1.6;
      ctx.strokeStyle = "#090c12";
      ctx.stroke();
      ctx.restore();
    });

    // Advance car motion with corner braking & straight-line acceleration
    const drsPulse = now < state.boostUntil;
    state.cars.forEach((c, idx) => {
      const curr = sampleTrack(track, c.progress, w, h);
      const brakingFactor = 1.12 - curr.curve * 0.48;
      const microPace = 1 + 0.04 * Math.sin(now * 0.0014 + idx * 1.3);
      const speedMult = (drsPulse ? 1.28 : 1.0) * brakingFactor * microPace;

      c.progress = ((c.progress + c.baseSpeed * speedMult * dt) % 1 + 1) % 1;
      const sample = sampleTrack(track, c.progress, w, h);
      const nx = -Math.sin(sample.angle) * c.laneOffset;
      const ny = Math.cos(sample.angle) * c.laneOffset;
      c.screenX = sample.x + nx;
      c.screenY = sample.y + ny;

      const hov = state.hovered?.type === "car" && state.hovered.item === c;
      drawBroadcastCar(ctx, c.screenX, c.screenY, sample.angle, c, hov, drsPulse);
    });

    state.rafId = requestAnimationFrame(frame);
  };

  state.rafId = requestAnimationFrame(frame);

  return () => {
    state.destroyed = true;
    cancelAnimationFrame(state.rafId);
    state.ro?.disconnect();
    INSTANCES.delete(parentElement);
  };
}
"""

_COMPONENT_NAME = "apex_f1_race_track"
_RACE_TRACK_COMPONENT = st.components.v2.component(
    _COMPONENT_NAME,
    html=_HTML,
    css=_CSS,
    js=_JS,
)


def _ensure_track_component():
    global _RACE_TRACK_COMPONENT
    try:
        from streamlit.runtime import Runtime

        if Runtime.exists() and Runtime.instance().bidi_component_registry.get(_COMPONENT_NAME) is None:
            _RACE_TRACK_COMPONENT = st.components.v2.component(
                _COMPONENT_NAME,
                html=_HTML,
                css=_CSS,
                js=_JS,
            )
    except Exception:
        pass
    return _RACE_TRACK_COMPONENT


def render_f1_race_track(
    *,
    key: str = "f1_live_track",
    radio_message: str | None = None,
    pulse_burst: str | None = None,
    on_ask_question_change: Callable[[], None] | None = None,
) -> Any:
    """Mount the realistic FIA broadcast circuit & driver tracker."""
    if on_ask_question_change is None:
        on_ask_question_change = lambda: None

    comp = _ensure_track_component()
    return comp(
        key=key,
        data={
            "radioMessage": radio_message,
            "pulseBurst": pulse_burst,
        },
        on_ask_question_change=on_ask_question_change,
    )
