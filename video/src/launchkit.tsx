// Shared parts of the launch film: moving type, ribbed light, dotted paper, the mark, motion blur.
import React from 'react';
import {AbsoluteFill, Easing, interpolateColors} from 'remotion';
import {loadFont} from '@remotion/google-fonts/InterTight';

const loaded = loadFont('normal', {weights: ['500', '600', '700'], subsets: ['latin']});
export const HEAD = `${loaded.fontFamily}, 'Segoe UI', sans-serif`;
export const L = {paper: '#FAF8F4', ink: '#1F1B16', night: '#0B0A0A', orange: '#FEB155', deep: '#E8650A', hot: '#FF8A1F', grey: '#949494', red: '#DC2626', green: '#22C55E', soft: '#8D867C'};

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mix = (a: number, b: number, k: number) => a + (b - a) * k;
export const OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const IN = Easing.bezier(0.7, 0, 0.84, 0);
export const INOUT = Easing.bezier(0.76, 0, 0.18, 1);
export const LINE = (x: number) => x;
export const part = (t: number, a: number, b: number, ease: (x: number) => number = OUT) => ease(clamp((t - a) / (b - a)));
/** A real spring from 0 to 1: f swings a second, z damping. */
export const spring = (t: number, at: number, f = 2.4, z = 0.6) => {
  const x = t - at;
  if (x <= 0) return 0;
  const w = 2 * Math.PI * f, d = w * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w * x) * (Math.cos(d * x) + ((z * w) / d) * Math.sin(d * x));
};
export const bump = (t: number, at: number, d = 0.35) => (t < at || t > at + d ? 0 : Math.sin(Math.PI * Math.sqrt((t - at) / d)));
export const rand = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

/** Values along a path of [time, ...numbers] stops, eased between neighbours. */
export const track = (t: number, stops: number[][], ease = INOUT): number[] => {
  if (t <= stops[0][0]) return stops[0].slice(1);
  for (let i = 1; i < stops.length; i++)
    if (t < stops[i][0]) { const k = part(t, stops[i - 1][0], stops[i][0], ease); return stops[i].slice(1).map((v, j) => mix(stops[i - 1][j + 1], v, k)); }
  return stops[stops.length - 1].slice(1);
};

export const Svg: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <svg style={{position: 'absolute', inset: 0, overflow: 'visible', ...style}} width="100%" height="100%">{children}</svg>
);

/** Averages several instants of a full, opaque frame: true camera blur, used only while something whips. */
export const Shutter: React.FC<{t: number; when: [number, number][]; open?: number; n?: number; draw: (t: number) => React.ReactNode}> = ({t, when, open = 1 / 75, n = 14, draw}) => {
  const on = when.some(([a, b]) => t >= a && t < b);
  if (!on) return <>{draw(t)}</>;
  return <>{Array.from({length: n}, (_, i) => <AbsoluteFill key={i} style={{opacity: 1 / (i + 1)}}>{draw(t + (i / n - 0.5) * open)}</AbsoluteFill>)}</>;
};

// ---------------------------------------------------------------- type
export type W = string | {w: string; c?: string; scramble?: [number, number]; glow?: string};
const word = (x: W) => (typeof x === 'string' ? {w: x} : x);
const LETTERS = 'abcdeghknopqrstuvxyz';

/** Words that arrive one by one. `pop` springs up from small (light scenes), `rise` floats up out of a blur, still hot (dark scenes). */
export const Type: React.FC<{
  t: number; at: number; out: number; lines: W[][]; size: number; x: number; y: number; mode?: 'pop' | 'rise' | 'cut'; color?: string; ramp?: string[];
  step?: number; align?: 'center' | 'left'; grow?: number; weight?: number; leave?: 'blur' | 'up' | 'cut'; lead?: number;
}> = ({t, at, out, lines, size, x, y, mode = 'pop', color = L.ink, ramp, step = 0.075, align = 'center', grow = 0.05, weight = 600, leave = 'blur', lead = 1.06}) => {
  const tail = leave === 'cut' ? 0 : 0.26;
  if (t < at || t >= out + tail) return null;
  const gone = leave === 'cut' ? 0 : part(t, out, out + tail, Easing.in(Easing.quad));
  const total = lines.flat().map((q) => word(q).w).join(' ').length;
  let count = 0, letter = 0;
  const center = align === 'center';
  return (
    <div style={{position: 'absolute', left: x, top: y, fontFamily: HEAD, fontSize: size, fontWeight: weight, lineHeight: lead, letterSpacing: '-0.035em', color, whiteSpace: 'pre',
      transformOrigin: center ? '50% 50%' : '0 50%', opacity: 1 - gone, filter: gone ? `blur(${0.32 * gone}em)` : undefined,
      transform: `translate(${center ? '-50%' : '0'}, -50%) translateY(${(leave === 'up' ? -0.5 : 0) * gone}em) scale(${1 + grow * (t - at) / Math.max(0.6, out - at) + 0.07 * gone})`}}>
      {lines.map((line, r) => (
        <div key={r} style={{display: 'flex', gap: '0.25em', justifyContent: center ? 'center' : 'flex-start'}}>
          {line.map((q, i) => {
            const {w, c, scramble, glow} = word(q);
            const start = at + step * count++;
            const x0 = t - start;
            const k = mode === 'cut' ? 1 : mode === 'pop' ? spring(t, start, 2.9, 0.58) : part(t, start, start + 0.62);
            const seen = mode === 'cut' ? 1 : clamp(x0 / (mode === 'pop' ? 0.07 : 0.2));
            const soft = mode === 'cut' ? 0 : clamp(1 - k) * (mode === 'pop' ? 0.12 : 0.34);
            const heat = mode === 'rise' ? Math.exp(-Math.max(0, x0) / 0.5) : 0;
            const move = mode === 'pop' ? `translateY(${(1 - k) * 0.42}em) scale(${mix(0.3, 1, k)})` : mode === 'rise' ? `translateY(${(1 - k) * 0.75}em) scale(${mix(0.92, 1, k)})` : undefined;
            const halo = glow ? `0 0 ${0.5}em ${glow}` : heat > 0.02 ? `0 0 ${0.16 + 0.3 * heat}em rgba(255,150,50,${0.75 * heat})` : undefined;
            const mess = scramble && t >= scramble[0] && t < scramble[1] ? part(t, scramble[0], scramble[1], LINE) : null;
            const first = letter; letter += w.length + 1;
            return (
              <span key={i} style={{display: 'inline-block', position: 'relative', opacity: seen, filter: soft > 0.004 ? `blur(${soft}em)` : undefined, transform: move, transformOrigin: '50% 70%', color: c, textShadow: halo}}>
                {mess === null ? (ramp && !c ? [...w].map((ch, j) => <span key={j} style={{color: interpolateColors((first + j) / Math.max(1, total - 1), ramp.map((_, n) => n / (ramp.length - 1)), ramp)}}>{ch}</span>) : w) : (
                  [...w].map((ch, j) => {
                    const fixed = j / w.length < mess * 1.25 - 0.25 || !/[a-z]/i.test(ch);
                    const other = LETTERS[Math.floor(rand(Math.floor(t * 22) * 7 + j * 13) * LETTERS.length)];
                    return <span key={j} style={{position: 'relative', display: 'inline-block'}}><span style={{visibility: fixed ? 'visible' : 'hidden'}}>{ch}</span>{fixed ? null : <span style={{position: 'absolute', left: '50%', transform: 'translateX(-50%)'}}>{other}</span>}</span>;
                  })
                )}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};

// ---------------------------------------------------------------- backgrounds
const useCanvas = (w: number, h: number, paint: (c: CanvasRenderingContext2D) => void) => {
  const ref = React.useRef<HTMLCanvasElement>(null);
  React.useLayoutEffect(() => { const c = ref.current?.getContext('2d'); if (c) paint(c); });
  return <canvas ref={ref} width={w} height={h} style={{position: 'absolute', inset: 0, width: '100%', height: '100%'}} />;
};

const hex = (s: string) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16));
const STOPS: [number, string][] = [[0, '#0B0A0A'], [0.12, '#121419'], [0.27, '#2B2F3B'], [0.4, '#5A4A4C'], [0.52, '#B4501A'], [0.66, '#F58220'], [0.8, '#FEB155'], [0.92, '#FFE2BB'], [1, '#FFF9F0']];
const RAMP = (() => {
  const out = new Uint8ClampedArray(1024 * 3);
  for (let i = 0; i < 1024; i++) {
    const v = i / 1023, j = Math.max(1, STOPS.findIndex(([p]) => p >= v)), [p0, a] = STOPS[j - 1], [p1, b] = STOPS[j];
    const k = clamp((v - p0) / (p1 - p0)), A = hex(a), B = hex(b);
    for (let c = 0; c < 3; c++) out[i * 3 + c] = mix(A[c], B[c], k);
  }
  return out;
})();
export type Light = {x: number; y: number; rx: number; ry: number; p: number};

/** Warm light seen through ribbed glass. Positions are parts of the frame; `angle` leans the ribs. */
export const Ribs: React.FC<{w: number; h: number; lights: Light[]; angle?: number; pitch?: number; shift?: number; rib?: number}> = ({w, h, lights, angle = 0, pitch = 104, shift = 0, rib = 1}) => {
  const W = Math.round(w / 2), H = Math.round(h / 2);
  return useCanvas(W, H, (c) => {
    const img = c.createImageData(W, H), px = img.data, cos = Math.cos(angle), sin = Math.sin(angle), step = pitch / 2;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const u = x * cos + y * sin + shift / 2, cell = Math.floor(u / step), f = u / step - cell - 0.5;
      const bend = rib * (-1.55 * f) * step; // each rib shows its slice of the light mirrored
      const sx = (x + bend * cos) / W, sy = (y + bend * sin) / H;
      let v = 0;
      for (const l of lights) { const d = Math.hypot((sx - l.x) / l.rx, (sy - l.y) / l.ry); v += l.p * Math.max(0, 1 - d) ** 0.8; }
      const edge = Math.abs(f) > 0.485 ? 1 : 0;
      v = v * (1 - 0.07 * rib * (f + 0.5)) * (1 - 0.2 * edge * rib) + 0.018 * rib * edge + (rand(x * 3.1 + y * 57.7) - 0.5) * 0.012;
      const n = Math.min(1023, Math.max(0, v * 1023)) | 0, i = (y * W + x) * 4;
      px[i] = RAMP[n * 3]; px[i + 1] = RAMP[n * 3 + 1]; px[i + 2] = RAMP[n * 3 + 2]; px[i + 3] = 255;
    }
    c.putImageData(img, 0, 0);
  });
};

/** Off-white paper. Its margins carry the two discs of the mark as slowly breathing dots. */
export const Paper: React.FC<{w: number; h: number; t: number; dark?: boolean; dots?: number; lines?: boolean}> = ({w, h, t, dark, dots = 1, lines = true}) => {
  const canvas = useCanvas(w, h, (c) => {
    c.clearRect(0, 0, w, h);
    const g = 20, s = Math.min(w, h);
    const discs = [[0.02 * w, 0.98 * h, 0.36 * s], [0.02 * w + 0.31 * s, 0.98 * h, 0.24 * s], [0.98 * w, 0.03 * h, 0.3 * s], [0.98 * w - 0.27 * s, 0.05 * h, 0.2 * s], [1.0 * w, 0.86 * h, 0.2 * s], [0, 0.2 * h, 0.13 * s]];
    c.fillStyle = dark ? '#FFFFFF' : '#1F1B16';
    for (let y = g / 2; y < h; y += g) for (let x = g / 2; x < w; x += g) {
      let v = 0;
      discs.forEach(([a, b, r], i) => { const d = Math.hypot(x - a - 14 * Math.sin(t * 0.7 + i), y - b - 14 * Math.cos(t * 0.6 + 2 * i)) / r; if (d < 1) v = Math.max(v, 0.35 + 0.65 * Math.abs(Math.sin(d * 5.2 - t * 1.1 + i))); });
      if (v <= 0) continue;
      const blink = rand(Math.floor(x) * 1.7 + Math.floor(y) * 91.3 + Math.floor(t * 3 + rand(x + y) * 3) * 5.1);
      c.globalAlpha = dots * (dark ? 0.16 : 0.13) * v * (0.45 + 0.55 * blink);
      const q = 2 + 4.5 * v * blink;
      c.fillRect(x - q / 2, y - q / 2, q, q);
    }
  });
  const rule = dark ? 'rgba(255,255,255,.055)' : 'rgba(31,27,22,.055)';
  const m = Math.min(w, h) * 0.075;
  return (
    <AbsoluteFill style={{background: dark ? '#141210' : L.paper}}>
      {canvas}
      {lines ? <><div style={{position: 'absolute', left: m, top: 0, bottom: 0, width: 2, background: rule}} /><div style={{position: 'absolute', right: m, top: 0, bottom: 0, width: 2, background: rule}} />
        <div style={{position: 'absolute', top: m, left: 0, right: 0, height: 2, background: rule}} /><div style={{position: 'absolute', bottom: m, left: 0, right: 0, height: 2, background: rule}} /></> : null}
    </AbsoluteFill>
  );
};

/** Four small marks, each the logo's two discs, that hold a frame around the words. */
export const Corners: React.FC<{x: number; y: number; w: number; h: number; o?: number; size?: number}> = ({x, y, w, h, o = 1, size = 13}) => (
  <Svg style={{opacity: o}}>
    {[[x, y, 1], [x + w, y, -1], [x, y + h, 1], [x + w, y + h, -1]].map(([a, b, s], i) => (
      <g key={i}><circle cx={a} cy={b} r={size} fill={L.orange} /><circle cx={a + s * size * 0.95} cy={b} r={size * 0.66} fill={L.grey} opacity={0.75} /></g>
    ))}
    <path d={`M${x + 40} ${y}H${x + 40 + w * 0.12}M${x + w - 40} ${y + h}H${x + w - 40 - w * 0.12}M${x} ${y + h - 40}V${y + h - 40 - h * 0.16}M${x + w} ${y + 40}V${y + 40 + h * 0.16}`} stroke={L.orange} strokeWidth={2.5} opacity={0.8} />
  </Svg>
);

const NOISE = (() => {
  if (typeof document === 'undefined') return '';
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d')!, d = g.createImageData(256, 256);
  for (let i = 0; i < d.data.length; i += 4) { const v = 255 * rand(i * 0.37 + 5); d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; }
  g.putImageData(d, 0, 0);
  return c.toDataURL();
})();
export const Grain: React.FC<{frame: number; o?: number}> = ({frame, o = 0.05}) => (
  <AbsoluteFill style={{backgroundImage: `url(${NOISE})`, backgroundPosition: `${Math.floor(rand(frame) * 256)}px ${Math.floor(rand(frame + 0.5) * 256)}px`, opacity: o, mixBlendMode: 'overlay'}} />
);

// ---------------------------------------------------------------- the mark
/** The two discs around (x, y); `size` is the mark's width in its 88-unit square. `slide` 1 has the small disc in place. */
export const Mark: React.FC<{x: number; y: number; size: number; slide?: number; away?: number; status?: number; color?: string; n?: number; pop?: number; back: string; glow?: number; bigScale?: number; o?: number}> = ({
  x, y, size, slide = 1, away = 0, status = 0, color = L.green, n, pop = 0, back, glow = 0, bigScale = 1, o = 1}) => {
  const id = React.useId().replace(/:/g, '');
  const u = size / 88, bx = x - 9 * u, r = 34 * u * bigScale, sx = x + 20.3 * u + (1 - slide) * away, q = 22.7 * u * (1 + 0.14 * pop);
  return (
    <Svg style={{opacity: o}}>
      <defs>
        <clipPath id={`${id}c`}><circle cx={sx} cy={y} r={q} /></clipPath>
        <filter id={`${id}b`} x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation={q * 0.2} /></filter>
        <radialGradient id={`${id}g`}>{[0.7, 0.5, 0.35, 0.235, 0.15, 0.09, 0.045, 0.016, 0].map((p, i) => <stop key={i} offset={0.36 + 0.08 * i} stopColor={i < 2 ? '#FF9A3D' : '#F5701A'} stopOpacity={p} />)}</radialGradient>
      </defs>
      {glow > 0 ? <circle cx={bx} cy={y} r={r * 2.7} fill={`url(#${id}g)`} opacity={glow} /> : null}
      <circle cx={bx} cy={y} r={r} fill={L.orange} />
      {n ? <text x={bx - 14 * u} y={y + 17.5 * u} fontFamily="'Segoe UI', sans-serif" fontWeight={700} fontSize={50 * u * (1 + 0.16 * pop)} textAnchor="middle" fill="#2B1A00">{n}</text> : null}
      {slide > 0 ? (
        <>
          {status > 0 ? <circle cx={sx} cy={y} r={q * (1 + 0.14 * status)} fill={back} /> : null}
          <g clipPath={`url(#${id}c)`}>
            <circle cx={sx} cy={y} r={q} fill={back} />
            <circle cx={bx} cy={y} r={r} fill={L.orange} filter={`url(#${id}b)`} />
            <circle cx={sx} cy={y} r={q} fill="#fff" opacity={0.5} />
          </g>
          <circle cx={sx} cy={y} r={q - 1} fill="none" stroke="#fff" strokeWidth={Math.max(1, 0.5 * u)} opacity={0.35 * (1 - status)} />
          {status > 0 ? <circle cx={sx} cy={y} r={q} fill={color} opacity={status} /> : null}
        </>
      ) : null}
    </Svg>
  );
};

export const Cursor: React.FC<{x: number; y: number; press?: number; s?: number}> = ({x, y, press = 0, s = 1}) => (
  <svg style={{position: 'absolute', left: x - 3, top: y - 3, transform: `scale(${s * (1 - 0.2 * press)})`, transformOrigin: '5% 3%', filter: 'drop-shadow(0 10px 14px rgba(0,0,0,.28))'}} width={66} height={99} viewBox="0 0 20 30">
    <path d="M1 1 L1 23 L6.5 18 L10.3 27 L14.2 25.3 L10.4 16.6 L18 16.6 Z" fill="#fff" stroke="#1a1a1a" strokeWidth={1.4} strokeLinejoin="round" />
  </svg>
);
