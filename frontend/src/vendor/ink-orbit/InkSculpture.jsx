// Adapted from Ink Orbit SaaS Template by Kedhareswer Naidu (MIT).
import * as React from 'react';
function clamp(v, a, b) {
  return Math.min(b, Math.max(a, v));
}
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function easeInOutCubic(t) {
  const c = clamp(t, 0, 1);
  return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
}
function hexToRgb(hex) {
  let h = hex.replace('#', '').trim();
  if (h.length === 3)
    h = h
      .split('')
      .map((c) => c + c)
      .join('');
  const n = parseInt(h.slice(0, 6), 16);
  if (!/^[0-9a-f]{6}/i.test(h) || isNaN(n)) return [0, 0, 0];
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function mixHex(a, b, t) {
  const A = hexToRgb(a);
  const B = hexToRgb(b);
  const k = clamp(t, 0, 1);
  return 'rgb(' + A.map((v, i) => Math.round(v + (B[i] - v) * k)).join(',') + ')';
}
const CORE_N = 2800;
const GRAIN_N = 16000;
const SPIKE_N = 16;
const SPHERE_R = 0.3;
function buildCloud(seed, coreN = CORE_N, grainN = GRAIN_N, spikeN = SPIKE_N) {
  const rand = mulberry32(seed * 2654435761 + 1);
  const unit = () => {
    const z = rand() * 2 - 1;
    const a = rand() * Math.PI * 2;
    const r = Math.sqrt(1 - z * z);
    return [r * Math.cos(a), r * Math.sin(a), z];
  };
  const cross = (a, b) => [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
  const norm = (v) => {
    const l = Math.hypot(v[0], v[1], v[2]) || 1;
    return [v[0] / l, v[1] / l, v[2] / l];
  };
  // polylines: x,y,z,width per vertex
  const curves = [];
  const loops = 3 + Math.floor(rand() * 2);
  const W = 0.092;
  for (let k = 0; k < loops; k++) {
    const n = unit();
    const u = norm(cross(n, Math.abs(n[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0]));
    const v = cross(n, u);
    const p = Array.from({ length: 8 }, () => rand() * Math.PI * 2);
    const R = 0.9 + rand() * 0.16;
    const pts = [];
    const RES = 220;
    for (let i = 0; i <= RES; i++) {
      const t = (i / RES) * Math.PI * 2;
      const r =
        R *
        (1 +
          0.15 * Math.sin(2 * t + p[0]) +
          0.07 * Math.sin(3 * t + p[1]) +
          0.04 * Math.sin(5 * t + p[2]));
      const h = R * (0.24 * Math.sin(2 * t + p[3]) + 0.08 * Math.sin(3 * t + p[4]));
      const c = Math.cos(t) * r;
      const s = Math.sin(t) * r;
      const w =
        W *
        (0.3 + 0.7 * Math.pow(0.5 + 0.5 * Math.sin(3 * t + p[5]), 1.5)) *
        (0.72 + 0.28 * Math.sin(7 * t + p[6]));
      pts.push(
        u[0] * c + v[0] * s + n[0] * h,
        u[1] * c + v[1] * s + n[1] * h,
        u[2] * c + v[2] * s + n[2] * h,
        Math.max(0.018, w),
      );
    }
    curves.push(pts);
  }
  // bridges: bowed tubes between two loops, thick in the middle
  for (let b = 0; b < 3; b++) {
    const A = curves[Math.floor(rand() * loops)];
    const B = curves[Math.floor(rand() * loops)];
    const ia = Math.floor(rand() * (A.length / 4)) * 4;
    const ib = Math.floor(rand() * (B.length / 4)) * 4;
    const a = [A[ia], A[ia + 1], A[ia + 2]];
    const c = [B[ib], B[ib + 1], B[ib + 2]];
    const mid = norm([(a[0] + c[0]) / 2, (a[1] + c[1]) / 2, (a[2] + c[2]) / 2]);
    const lift = 1.08 + rand() * 0.18;
    const m = [mid[0] * lift, mid[1] * lift, mid[2] * lift];
    const pts = [];
    for (let i = 0; i <= 40; i++) {
      const t = i / 40;
      const q = 1 - t;
      pts.push(
        q * q * a[0] + 2 * q * t * m[0] + t * t * c[0],
        q * q * a[1] + 2 * q * t * m[1] + t * t * c[1],
        q * q * a[2] + 2 * q * t * m[2] + t * t * c[2],
        W * (0.16 + 0.42 * Math.sin(Math.PI * t)),
      );
    }
    curves.push(pts);
  }
  // resample everything by arc length into exactly coreN cores
  const segs = [];
  let total = 0;
  for (const c of curves) {
    for (let i = 0; i + 4 < c.length; i += 4) {
      const len = Math.hypot(c[i + 4] - c[i], c[i + 5] - c[i + 1], c[i + 6] - c[i + 2]);
      segs.push({ c, i, len });
      total += len;
    }
  }
  const core = new Float32Array(coreN * 4);
  const tan = new Float32Array(coreN * 3);
  let si = 0;
  let acc = 0;
  for (let k = 0; k < coreN; k++) {
    const target = ((k + 0.5) / coreN) * total;
    while (si < segs.length - 1 && acc + segs[si].len < target) acc += segs[si++].len;
    const { c, i, len } = segs[si];
    const f = len ? clamp((target - acc) / len, 0, 1) : 0;
    for (let d = 0; d < 4; d++) core[k * 4 + d] = c[i + d] + (c[i + 4 + d] - c[i + d]) * f;
    const t = norm([c[i + 4] - c[i], c[i + 5] - c[i + 1], c[i + 6] - c[i + 2]]);
    tan.set(t, k * 3);
  }
  // grain: inside and just past each tube's skin, plus a little loose dust
  const grain = new Float32Array(grainN * 3);
  for (let g = 0; g < grainN; g++) {
    const k = Math.floor(rand() * coreN);
    const T = [tan[k * 3], tan[k * 3 + 1], tan[k * 3 + 2]];
    const d = unit();
    const dot = d[0] * T[0] + d[1] * T[1] + d[2] * T[2];
    const o = norm([d[0] - dot * T[0], d[1] - dot * T[1], d[2] - dot * T[2]]);
    const w = core[k * 4 + 3];
    const dust = rand() < 0.05;
    const r = dust ? w * (1.3 + rand() * 1.6) : w * (0.35 + 0.82 * Math.sqrt(rand()));
    for (let a = 0; a < 3; a++) grain[g * 3 + a] = core[k * 4 + a] + o[a] * r;
  }
  // spikes: thin needles bristling outward
  const spikes = new Float32Array(spikeN * 6);
  for (let s = 0; s < spikeN; s++) {
    const k = Math.floor(rand() * coreN);
    const p = [core[k * 4], core[k * 4 + 1], core[k * 4 + 2]];
    const j = unit();
    const dir = norm([p[0] + j[0] * 0.45, p[1] + j[1] * 0.45, p[2] + j[2] * 0.45]);
    const len = 0.18 + rand() * 0.42;
    spikes.set(
      [p[0], p[1], p[2], p[0] + dir[0] * len, p[1] + dir[1] * len, p[2] + dir[2] * len],
      s * 6,
    );
  }
  return { core, grain, spikes };
}
// yaw about Y, then pitch about X; returns screen x, y, depth and scale
function project(x, y, z, yaw, pitch, f) {
  const cy = Math.cos(yaw);
  const sy = Math.sin(yaw);
  const x1 = x * cy + z * sy;
  const z1 = -x * sy + z * cy;
  const cp = Math.cos(pitch);
  const sp = Math.sin(pitch);
  const y2 = y * cp - z1 * sp;
  const z2 = y * sp + z1 * cp;
  const s = f / (f - z2);
  return [x1 * s, y2 * s, z2, s];
}
export function InkSculpture({ seed, colors, reduced, onReforge }) {
  const canvasRef = React.useRef(null);
  const st = React.useRef({
    yaw: 0.6,
    pitch: 0.18,
    vyaw: 0,
    tPitch: 0.18,
    tYaw: 0,
    yawLean: 0,
    drag: false,
    lastX: 0,
    downX: 0,
    downY: 0,
    lastT: 0,
    from: null,
    to: buildCloud(seed),
    morphT: 1,
    dirty: true,
    visible: true,
    colors,
    reduced,
  });
  st.current.colors = colors;
  st.current.reduced = reduced;
  st.current.dirty = true;
  // a new seed morphs every grain from where it is now to where it's going
  const first = React.useRef(true);
  React.useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    const s = st.current;
    s.from = s.to;
    s.to = buildCloud(seed);
    s.morphT = s.reduced ? 1 : 0;
    s.dirty = true;
  }, [seed]);
  React.useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || typeof CanvasRenderingContext2D === 'undefined') return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const lens = document.createElement('canvas');
    const lctx = lens.getContext('2d');
    const s = st.current;
    let W = 0;
    let H = 0;
    let dpr = 1;
    const resize = () => {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      W = Math.max(1, Math.round(canvas.clientWidth * dpr));
      H = Math.max(1, Math.round(canvas.clientHeight * dpr));
      canvas.width = W;
      canvas.height = H;
      s.dirty = true;
    };
    resize();
    const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(resize) : null;
    ro?.observe(canvas);
    const io =
      typeof IntersectionObserver === 'function'
        ? new IntersectionObserver((es) => {
            s.visible = es.some((e) => e.isIntersecting);
            s.dirty = true;
          })
        : null;
    io?.observe(canvas);
    const NB = 7;
    const px = new Float32Array(CORE_N + GRAIN_N);
    const py = new Float32Array(CORE_N + GRAIN_N);
    const pr = new Float32Array(CORE_N);
    const bin = new Uint8Array(CORE_N + GRAIN_N);
    let raf = 0;
    const draw = (now) => {
      raf = requestAnimationFrame(draw);
      const dt = s.lastT ? Math.min(0.05, (now - s.lastT) / 1000) : 0.016;
      s.lastT = now;
      if (!s.visible) return;
      // motion
      if (!s.drag) {
        const base = s.reduced ? 0 : 0.16;
        s.vyaw += (base - s.vyaw) * Math.min(1, dt * 1.6);
        s.yaw += s.vyaw * dt;
      }
      s.yawLean += (s.tYaw - s.yawLean) * Math.min(1, dt * 3);
      s.pitch += (s.tPitch - s.pitch) * Math.min(1, dt * 3);
      if (s.morphT < 1) s.morphT = Math.min(1, s.morphT + dt / 1.3);
      const moving =
        !s.reduced ||
        s.drag ||
        Math.abs(s.vyaw) > 0.002 ||
        s.morphT < 1 ||
        Math.abs(s.tPitch - s.pitch) > 0.001;
      if (!moving && !s.dirty) return;
      s.dirty = false;
      const { ink, bg } = s.colors;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, W, H);
      const cx = W / 2;
      const cy = H / 2;
      const scale = Math.min(W, H) * 0.34;
      const f = 3.4;
      const yaw = s.yaw + s.yawLean;
      const pitch = s.pitch;
      const m = easeInOutCubic(s.morphT);
      const A = s.from;
      const B = s.to;
      const mixP = (arrB, arrA, i) => (arrA && m < 1 ? arrA[i] + (arrB[i] - arrA[i]) * m : arrB[i]);
      // crosshair behind everything
      const reach = scale * 1.38;
      const grad = (x1, y1, x2, y2) => {
        const g = ctx.createLinearGradient(x1, y1, x2, y2);
        g.addColorStop(0, mixHex(ink, bg, 1));
        g.addColorStop(0.5, mixHex(ink, bg, 0.35));
        g.addColorStop(1, mixHex(ink, bg, 1));
        return g;
      };
      ctx.lineWidth = Math.max(1, dpr);
      ctx.strokeStyle = grad(cx, cy - reach, cx, cy + reach);
      ctx.beginPath();
      ctx.moveTo(cx, cy - reach);
      ctx.lineTo(cx, cy + reach);
      ctx.stroke();
      ctx.strokeStyle = grad(cx - reach, cy, cx + reach, cy);
      ctx.beginPath();
      ctx.moveTo(cx - reach, cy);
      ctx.lineTo(cx + reach, cy);
      ctx.stroke();
      // project
      for (let i = 0; i < CORE_N; i++) {
        const [x, y, z, sc] = project(
          mixP(B.core, A?.core, i * 4),
          mixP(B.core, A?.core, i * 4 + 1),
          mixP(B.core, A?.core, i * 4 + 2),
          yaw,
          pitch,
          f,
        );
        px[i] = cx + x * scale;
        py[i] = cy + y * scale;
        pr[i] = mixP(B.core, A?.core, i * 4 + 3) * scale * sc * 0.78;
        bin[i] = clamp(Math.floor(((z + 1.25) / 2.5) * NB), 0, NB - 1);
      }
      for (let g = 0; g < GRAIN_N; g++) {
        const i = CORE_N + g;
        const [x, y, z] = project(
          mixP(B.grain, A?.grain, g * 3),
          mixP(B.grain, A?.grain, g * 3 + 1),
          mixP(B.grain, A?.grain, g * 3 + 2),
          yaw,
          pitch,
          f,
        );
        px[i] = cx + x * scale;
        py[i] = cy + y * scale;
        bin[i] = clamp(Math.floor(((z + 1.25) / 2.5) * NB), 0, NB - 1);
      }
      const gs = Math.max(1, 1.15 * dpr);
      const pass = (b) => {
        const fade = 0.62 * (1 - b / (NB - 1));
        ctx.fillStyle = mixHex(ink, bg, fade);
        ctx.beginPath();
        for (let i = 0; i < CORE_N; i++) {
          if (bin[i] !== b) continue;
          ctx.moveTo(px[i] + pr[i], py[i]);
          ctx.arc(px[i], py[i], pr[i], 0, Math.PI * 2);
        }
        ctx.fill();
        ctx.fillStyle = mixHex(ink, bg, Math.min(0.85, fade + 0.12));
        for (let i = CORE_N; i < CORE_N + GRAIN_N; i++)
          if (bin[i] === b) ctx.fillRect(px[i], py[i], gs, gs);
      };
      const spikes = (front) => {
        ctx.lineWidth = Math.max(0.75, 0.8 * dpr);
        for (let k = 0; k < SPIKE_N; k++) {
          const o = k * 6;
          const a = project(
            mixP(B.spikes, A?.spikes, o),
            mixP(B.spikes, A?.spikes, o + 1),
            mixP(B.spikes, A?.spikes, o + 2),
            yaw,
            pitch,
            f,
          );
          const e = project(
            mixP(B.spikes, A?.spikes, o + 3),
            mixP(B.spikes, A?.spikes, o + 4),
            mixP(B.spikes, A?.spikes, o + 5),
            yaw,
            pitch,
            f,
          );
          if (a[2] >= 0 !== front) continue;
          const g = ctx.createLinearGradient(
            cx + a[0] * scale,
            cy + a[1] * scale,
            cx + e[0] * scale,
            cy + e[1] * scale,
          );
          g.addColorStop(0, mixHex(ink, bg, front ? 0.1 : 0.5));
          g.addColorStop(1, mixHex(ink, bg, 1));
          ctx.strokeStyle = g;
          ctx.beginPath();
          ctx.moveTo(cx + a[0] * scale, cy + a[1] * scale);
          ctx.lineTo(cx + e[0] * scale, cy + e[1] * scale);
          ctx.stroke();
        }
      };
      spikes(false);
      for (let b = 0; b < Math.floor(NB / 2) + 1; b++) pass(b);
      // the glass sphere: an inverted, shrunken copy of what's behind it
      const rs = SPHERE_R * scale * (f / (f - 0));
      const span = rs * 3.1;
      if (lctx) {
        const ls = Math.max(1, Math.ceil(rs * 2));
        if (lens.width !== ls) {
          lens.width = ls;
          lens.height = ls;
        }
        lctx.setTransform(1, 0, 0, 1, 0, 0);
        lctx.fillStyle = bg;
        lctx.fillRect(0, 0, ls, ls);
        lctx.drawImage(canvas, cx - span, cy - span, span * 2, span * 2, 0, 0, ls, ls);
      }
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, rs, 0, Math.PI * 2);
      ctx.clip();
      ctx.fillStyle = bg;
      ctx.fillRect(cx - rs, cy - rs, rs * 2, rs * 2);
      if (lctx) {
        ctx.translate(cx, cy);
        ctx.rotate(Math.PI + yaw * 0.15);
        ctx.globalAlpha = 0.85;
        ctx.drawImage(lens, -rs, -rs, rs * 2, rs * 2);
        ctx.globalAlpha = 1;
        ctx.setTransform(1, 0, 0, 1, 0, 0);
      }
      // rim darkening + soft fill
      const rim = ctx.createRadialGradient(cx - rs * 0.25, cy - rs * 0.3, rs * 0.1, cx, cy, rs);
      rim.addColorStop(0, 'rgba(255,255,255,.55)');
      rim.addColorStop(0.55, 'rgba(255,255,255,.12)');
      rim.addColorStop(0.86, mixHex(ink, bg, 0.82).replace('rgb', 'rgba').replace(')', ',.25)'));
      rim.addColorStop(1, mixHex(ink, bg, 0.3).replace('rgb', 'rgba').replace(')', ',.7)'));
      ctx.fillStyle = rim;
      ctx.fillRect(cx - rs, cy - rs, rs * 2, rs * 2);
      // inner rings + the seed-flower at the core
      ctx.strokeStyle = mixHex(ink, bg, 0.6);
      ctx.lineWidth = Math.max(0.6, 0.7 * dpr);
      for (let r = 1; r <= 3; r++) {
        ctx.beginPath();
        ctx.ellipse(
          cx,
          cy,
          rs * (0.28 + r * 0.17),
          rs * (0.12 + r * 0.08),
          yaw * 0.6 + r,
          0,
          Math.PI * 2,
        );
        ctx.stroke();
      }
      ctx.strokeStyle = mixHex(ink, bg, 0.15);
      const petals = 6;
      for (let k = 0; k < petals; k++) {
        const a = (k / petals) * Math.PI * 2 + yaw * 0.9;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.quadraticCurveTo(
          cx + Math.cos(a + 0.5) * rs * 0.34,
          cy + Math.sin(a + 0.5) * rs * 0.34,
          cx + Math.cos(a) * rs * 0.5,
          cy + Math.sin(a) * rs * 0.5,
        );
        ctx.stroke();
      }
      // a tiny figure for scale
      ctx.fillStyle = mixHex(ink, bg, 0.05);
      const fh = rs * 0.2;
      ctx.beginPath();
      ctx.arc(cx, cy + rs * 0.36, fh * 0.16, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillRect(cx - fh * 0.12, cy + rs * 0.36 + fh * 0.18, fh * 0.24, fh * 0.55);
      // highlight
      const hl = ctx.createRadialGradient(
        cx - rs * 0.38,
        cy - rs * 0.42,
        0,
        cx - rs * 0.38,
        cy - rs * 0.42,
        rs * 0.42,
      );
      hl.addColorStop(0, 'rgba(255,255,255,.9)');
      hl.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.fillStyle = hl;
      ctx.fillRect(cx - rs, cy - rs, rs * 2, rs * 2);
      ctx.restore();
      ctx.strokeStyle = mixHex(ink, bg, 0.45);
      ctx.lineWidth = Math.max(1, dpr);
      ctx.beginPath();
      ctx.arc(cx, cy, rs, 0, Math.PI * 2);
      ctx.stroke();
      for (let b = Math.floor(NB / 2) + 1; b < NB; b++) pass(b);
      spikes(true);
    };
    raf = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(raf);
      ro?.disconnect();
      io?.disconnect();
    };
  }, []);
  const onPointerDown = (e) => {
    const s = st.current;
    s.drag = true;
    s.lastX = e.clientX;
    s.downX = e.clientX;
    s.downY = e.clientY;
    s.vyaw = 0;
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const onPointerMove = (e) => {
    const s = st.current;
    const r = e.currentTarget.getBoundingClientRect();
    const nx = (e.clientX - r.left) / r.width - 0.5;
    const ny = (e.clientY - r.top) / r.height - 0.5;
    s.tPitch = 0.18 + ny * 0.7;
    if (s.drag) {
      const dx = e.clientX - s.lastX;
      s.lastX = e.clientX;
      s.yaw += dx * 0.01;
      s.vyaw = dx * 0.6;
    } else s.tYaw = nx * 0.5;
    s.dirty = true;
  };
  const onPointerUp = (e) => {
    const s = st.current;
    if (!s.drag) return;
    s.drag = false;
    s.vyaw = clamp(s.vyaw, -6, 6);
    if (Math.hypot(e.clientX - s.downX, e.clientY - s.downY) < 4) onReforge();
  };
  const onLeave = () => {
    st.current.tPitch = 0.18;
    st.current.tYaw = 0;
  };
  const onKey = (e) => {
    const s = st.current;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      s.vyaw = e.key === 'ArrowLeft' ? -2.4 : 2.4;
      s.dirty = true;
    } else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onReforge();
    }
  };
  return (
    <canvas
      ref={canvasRef}
      role="img"
      tabIndex={0}
      aria-label="Ink sculpture. Drag or use arrow keys to rotate; press Enter to reforge it."
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={onPointerUp}
      onPointerCancel={onPointerUp}
      onPointerLeave={onLeave}
      onKeyDown={onKey}
    />
  );
}
