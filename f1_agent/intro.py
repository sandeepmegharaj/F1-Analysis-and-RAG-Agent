"""Cinematic F1-to-Apex Agent intro splash overlay (Streamlit CCv2)."""
from __future__ import annotations

import streamlit as st

_INTRO_HTML = """
<div class="apex-intro-backdrop" id="apex-intro-backdrop" aria-hidden="true">
  <div class="apex-speedlines"></div>
  <div class="apex-stage">
    <div class="f1-mark-wrap" id="f1-mark-wrap">
      <svg class="f1-emblem" viewBox="0 0 260 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Formula 1 Racing Mark">
        <!-- Aerodynamic twin-blade F1 speed mark -->
        <path d="M18 52L58 12H166L150 28H72L48 52H18Z" fill="#E10600"/>
        <path d="M58 52L74 36H142L126 52H58Z" fill="#E10600"/>
        <path d="M178 12H214L174 52H138L178 12Z" fill="#F8FAFC"/>
        <path d="M214 12H244L232 24H202L214 12Z" fill="#E10600"/>
      </svg>
      <div class="f1-subline">FORMULA 1 INTELLIGENCE</div>
    </div>

    <div class="apex-brand-wrap" id="apex-brand-wrap">
      <div class="apex-kicker">PADDOCK TELEMETRY &amp; KNOWLEDGE SYSTEM</div>
      <div class="apex-title">APEX <span>AGENT</span></div>
      <div class="apex-rule"></div>
    </div>
  </div>
  <button type="button" class="apex-skip-btn" id="apex-skip-btn">Enter Pit Wall →</button>
</div>
"""

_INTRO_CSS = """
.apex-intro-backdrop {
  position: fixed;
  inset: 0;
  z-index: 2147483647;
  background:
    radial-gradient(circle at 50% 45%, rgba(225, 6, 0, 0.16), transparent 52%),
    radial-gradient(circle at 50% 50%, #0d111a 0%, #05070b 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  opacity: 1;
  animation: introAutoDismiss 0.55s cubic-bezier(0.22, 1, 0.36, 1) 2.75s forwards;
  transition: opacity 0.55s cubic-bezier(0.22, 1, 0.36, 1), visibility 0.55s ease;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

@keyframes introAutoDismiss {
  from { opacity: 1; visibility: visible; pointer-events: auto; }
  to { opacity: 0; visibility: hidden; pointer-events: none; }
}

.apex-intro-backdrop.is-hidden {
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
}

.apex-speedlines {
  position: absolute;
  inset: 0;
  background:
    repeating-linear-gradient(
      -12deg,
      rgba(255, 255, 255, 0.018) 0px,
      rgba(255, 255, 255, 0.018) 1px,
      transparent 1px,
      transparent 38px
    );
  opacity: 0.65;
  animation: sweepLines 3s linear forwards;
}

@keyframes sweepLines {
  from { transform: translateX(-40px); }
  to { transform: translateX(40px); }
}

.apex-stage {
  position: relative;
  text-align: center;
  padding: 24px;
  max-width: 640px;
  width: 100%;
}

.f1-mark-wrap {
  animation: f1Sequence 2.75s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.f1-emblem {
  width: min(260px, 68vw);
  height: auto;
  filter: drop-shadow(0 0 28px rgba(225, 6, 0, 0.42));
}

.f1-subline {
  margin-top: 14px;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.42em;
  color: #94a3b8;
}

.apex-brand-wrap {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -44%);
  width: 100%;
  opacity: 0;
  animation: apexSequence 2.75s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.apex-kicker {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.3em;
  color: #38bdf8;
  margin-bottom: 10px;
}

.apex-title {
  font-size: clamp(2.1rem, 6vw, 3.8rem);
  font-weight: 900;
  letter-spacing: 0.14em;
  color: #f8fafc;
  line-height: 1.05;
}

.apex-title span {
  color: #e10600;
}

.apex-rule {
  height: 3px;
  width: 0;
  margin: 14px auto 0;
  background: linear-gradient(90deg, transparent, #e10600, #f8fafc);
  animation: ruleWipe 1.05s cubic-bezier(0.22, 1, 0.36, 1) 1.2s forwards;
}

@keyframes f1Sequence {
  0% { opacity: 0; transform: scale(0.86) translateY(10px); }
  16% { opacity: 1; transform: scale(1) translateY(0); }
  42% { opacity: 1; transform: scale(1) translateY(0); }
  56% { opacity: 0; transform: scale(0.76) translateY(-28px); }
  100% { opacity: 0; transform: scale(0.76) translateY(-28px); }
}

@keyframes apexSequence {
  0%, 44% { opacity: 0; transform: translate(-50%, -36%) scale(0.96); }
  62% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
  88% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
  100% { opacity: 0.96; transform: translate(-50%, -54%) scale(1.01); }
}

@keyframes ruleWipe {
  from { width: 0; }
  to { width: 180px; }
}

.apex-skip-btn {
  position: fixed;
  right: 24px;
  bottom: 24px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  background: rgba(15, 20, 30, 0.72);
  color: #cbd5e1;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  padding: 7px 13px;
  border-radius: 999px;
  cursor: pointer;
  backdrop-filter: blur(8px);
  transition: border-color 0.15s ease, color 0.15s ease;
}

.apex-skip-btn:hover {
  border-color: #e10600;
  color: #ffffff;
}
"""

_INTRO_JS = """
const INTRO_TIMERS = new WeakMap();

export default function (component) {
  const { data, parentElement } = component;
  const backdrop = parentElement.querySelector("#apex-intro-backdrop");
  if (!backdrop) return;

  const token = String(data?.token ?? "initial");
  const storageKey = "apex_f1_intro_token";
  try {
    if (window.sessionStorage.getItem(storageKey) === token) {
      backdrop.remove();
      return;
    }
    window.sessionStorage.setItem(storageKey, token);
  } catch (_) {}

  const dismiss = () => {
    backdrop.classList.add("is-hidden");
    const rm = window.setTimeout(() => {
      backdrop.remove();
    }, 560);
    const prev = INTRO_TIMERS.get(parentElement) || {};
    INTRO_TIMERS.set(parentElement, { ...prev, rm });
  };

  parentElement.querySelector("#apex-skip-btn")?.addEventListener("click", dismiss);
  backdrop.addEventListener("click", (e) => {
    if (e.target === backdrop) dismiss();
  });

  const auto = window.setTimeout(dismiss, 2750);
  INTRO_TIMERS.set(parentElement, { auto });

  return () => {
    const timers = INTRO_TIMERS.get(parentElement);
    if (timers?.auto) window.clearTimeout(timers.auto);
    if (timers?.rm) window.clearTimeout(timers.rm);
    INTRO_TIMERS.delete(parentElement);
  };
}
"""

_COMPONENT_NAME = "apex_f1_intro_splash"
_INTRO_COMPONENT = st.components.v2.component(
    _COMPONENT_NAME,
    html=_INTRO_HTML,
    css=_INTRO_CSS,
    js=_INTRO_JS,
)


def _ensure_intro_component():
    global _INTRO_COMPONENT
    try:
        from streamlit.runtime import Runtime

        if Runtime.exists() and Runtime.instance().bidi_component_registry.get(_COMPONENT_NAME) is None:
            _INTRO_COMPONENT = st.components.v2.component(
                _COMPONENT_NAME,
                html=_INTRO_HTML,
                css=_INTRO_CSS,
                js=_INTRO_JS,
            )
    except Exception:
        pass
    return _INTRO_COMPONENT


def render_intro_splash(*, token: str = "v1") -> None:
    """Render the one-time F1 -> Apex Agent cinematic intro overlay."""
    comp = _ensure_intro_component()
    # Dynamic key per token guarantees a fresh DOM mount & CSS animation restart on replay.
    comp(key=f"apex_intro_{token}", data={"token": token})
