import React from 'react';
import {Easing, interpolate, interpolateColors} from 'remotion';

export const C = {night: '#2A2A2A', deep: '#1E1E1E', orange: '#FEB155', ink: '#2B1A00', white: '#F7F3EC', green: '#16A34A', red: '#DC2626', bar: '#3A3A3A', room: '#33302C', glass: '#949494'};
// The popup's own dark theme, copied from Work Glance.pyw.
export const P = {bg: '#242625', strip: '#1D1F1E', line: '#3A3D3B', edge: '#4A4E4B', track: '#474B48', text: '#F3F5F3', dim: '#A9B0AB', green: '#4ADE80', fill: '#22C55E'};
export const FONT = "'Segoe UI', sans-serif";

export const OUT = Easing.bezier(0.16, 1, 0.3, 1);
export const INOUT = Easing.bezier(0.7, 0, 0.2, 1);
/** 0 before a, 1 after b, eased between. */
export const part = (t: number, a: number, b: number, easing = OUT) => interpolate(t, [a, b], [0, 1], {easing, extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
export const mix = (a: number, b: number, k: number) => a + (b - a) * k;
export const tint = (a: string, b: string, k: number) => interpolateColors(k, [0, 1], [a, b]);
/** A short bump that starts at `at` and is gone after `d` seconds. */
export const bump = (t: number, at: number, d = 0.35) => (t < at || t > at + d ? 0 : Math.sin(Math.PI * Math.sqrt((t - at) / d)));

export type Rect = {x: number; y: number; w: number; h: number; r: number};
export const mixRect = (a: Rect, b: Rect, k: number): Rect => ({x: mix(a.x, b.x, k), y: mix(a.y, b.y, k), w: mix(a.w, b.w, k), h: mix(a.h, b.h, k), r: mix(a.r, b.r, k)});
export const at = (q: Rect): React.CSSProperties => ({position: 'absolute', left: q.x, top: q.y, width: q.w, height: q.h, borderRadius: q.r});
export type Circle = {x: number; y: number; r: number};
export const mixCircle = (a: Circle, b: Circle, k: number): Circle => ({x: mix(a.x, b.x, k), y: mix(a.y, b.y, k), r: mix(a.r, b.r, k)});
export const round = (c: Circle): Rect => ({x: c.x - c.r, y: c.y - c.r, w: 2 * c.r, h: 2 * c.r, r: c.r});

export const Svg: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <svg style={{position: 'absolute', inset: 0, overflow: 'visible', ...style}} width="100%" height="100%">{children}</svg>
);

/** Lines that rise into place one after another, each at its own time, and leave together. */
export const Words: React.FC<{t: number; lines: [string, number][]; out: number; x: number; y: number; size: number; color?: string; center?: boolean}> = ({t, lines, out, x, y, size, color = C.white, center}) => {
  if (t < lines[0][1] || t > out + 0.3) return null;
  const gone = part(t, out, out + 0.25, Easing.in(Easing.cubic));
  return (
    <div style={{position: 'absolute', left: x, top: y, fontSize: size, lineHeight: 1.08, fontWeight: 600, letterSpacing: '-0.025em', color, whiteSpace: 'pre', opacity: 1 - gone,
      textAlign: center ? 'center' : 'left', transform: `${center ? 'translateX(-50%) ' : ''}translateY(${-30 * gone}px)`}}>
      {lines.map(([text, start]) => {
        const k = part(t, start, start + 0.55);
        return (
          <div key={text} style={{overflow: 'hidden', padding: '0 0.08em 0.24em', margin: '0 -0.08em -0.24em'}}>
            <div style={{transform: `translateY(${(1 - k) * 115}%)`}}>{text}</div>
          </div>
        );
      })}
    </div>
  );
};

/** The logo in its own 88-unit square: where its two discs are for a given centre and size. */
export const markDiscs = (cx: number, cy: number, size: number) => {
  const u = size / 88;
  return {u, big: {x: cx - 9 * u, y: cy, r: 34 * u}, small: {x: cx + 20.3 * u, y: cy, r: 22.7 * u}};
};

/** The two discs. `state` 0 is frosted glass over whatever the orange disc does behind it, 1 is a flat status colour with the tray icon's gap. */
export const Discs: React.FC<{big: Circle; small?: Circle; behind: string; state?: number; color?: string; n?: number; count?: number; showBig?: boolean}> = ({big, small, behind, state = 0, color = C.green, n, count = 1, showBig = true}) => (
  <Svg>
    {showBig ? <circle cx={big.x} cy={big.y} r={big.r} fill={C.orange} /> : null}
    {n ? <text x={big.x - 14 * (big.r / 34)} y={big.y + 17 * (big.r / 34)} fontFamily={FONT} fontWeight={700} fontSize={50 * (big.r / 34) * count} textAnchor="middle" fill={C.ink}>{n}</text> : null}
    {small ? (
      <>
        <defs>
          <clipPath id="glass"><circle cx={small.x} cy={small.y} r={small.r} /></clipPath>
          <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation={small.r * 0.18} /></filter>
        </defs>
        {state > 0 ? <circle cx={small.x} cy={small.y} r={small.r * (1 + 0.132 * state)} fill={behind} opacity={Math.min(1, state * 2)} /> : null}
        <g clipPath="url(#glass)">
          <circle cx={small.x} cy={small.y} r={small.r} fill={behind} />
          <circle cx={big.x} cy={big.y} r={big.r} fill={C.orange} filter="url(#blur)" />
          <circle cx={small.x} cy={small.y} r={small.r} fill="#fff" opacity={0.5} />
        </g>
        {state > 0 ? <circle cx={small.x} cy={small.y} r={small.r} fill={color} opacity={state} /> : null}
      </>
    ) : null}
  </Svg>
);

export type Session = {project: string; title: string; time: string; task: string; steps: string[]; start: number; ticks: number[]; now: string[]};

const Row: React.FC<{s: Session; t: number}> = ({s, t}) => {
  const passed = s.ticks.filter((k) => t >= k);
  const done = s.start + passed.length;
  const filled = s.start + s.ticks.reduce((sum, k) => sum + part(t, k, k + 0.5), 0);
  const last = passed[passed.length - 1] ?? -9;
  return (
    <div style={{position: 'relative', paddingLeft: 20, marginTop: 6}}>
      <span style={{position: 'absolute', left: 0, color: P.green, fontSize: 11, top: 3}}>●</span>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>
        <b style={{fontSize: 14, fontWeight: 600}}>{s.title}</b><span style={{fontSize: 12, color: P.dim}}>{s.time}</span>
      </div>
      <div style={{fontSize: 13.5, marginTop: 3, lineHeight: 1.3}}>{s.task}</div>
      <div style={{display: 'flex', alignItems: 'center', gap: 10, margin: '8px 0 5px'}}>
        <div style={{flex: 1, height: 4, background: P.track}}><div style={{width: `${(100 * filled) / s.steps.length}%`, height: 4, background: P.fill}} /></div>
        <span style={{fontSize: 12, color: P.dim}}>{done} of {s.steps.length}</span>
      </div>
      {s.steps.map((text, i) => {
        const isNow = i === done;
        const pop = i === done - 1 ? bump(t, last, 0.4) : 0;
        return (
          <div key={text} style={{position: 'relative', display: 'flex', fontSize: 13.5, lineHeight: '20px', color: isNow ? P.text : tint(P.dim, P.text, pop), fontWeight: isNow ? 600 : 400}}>
            <div style={{position: 'absolute', left: -6, right: -6, top: 0, bottom: 0, borderRadius: 4, background: P.fill, opacity: 0.22 * pop}} />
            <span style={{width: 20, color: i > done ? P.dim : P.green, fontSize: isNow ? 11 : 13}}>
              <span style={{display: 'inline-block', transform: `scale(${1 + 0.7 * pop})`}}>{i < done ? '✓' : isNow ? '●' : '○'}</span>
            </span>
            <span style={{position: 'relative'}}>{text}</span>
          </div>
        );
      })}
      <div style={{fontSize: 12, color: P.dim, marginTop: 4}}>Now: {s.now[Math.min(passed.length, s.now.length - 1)]}</div>
    </div>
  );
};

/** The list inside the real popup, 392 px wide before scaling. */
export const PopupList: React.FC<{sessions: Session[]; t: number}> = ({sessions, t}) => (
  <div style={{width: 392, boxSizing: 'border-box', padding: '16px 20px', color: P.text}}>
    {sessions.map((s, i) => (
      <div key={s.project} style={i ? {borderTop: `1px solid ${P.line}`, marginTop: 15, paddingTop: 13} : {}}>
        <div style={{fontSize: 18, fontWeight: 600}}>{s.project}</div><Row s={s} t={t} />
      </div>
    ))}
  </div>
);

export const STRIP = 62;
/** The usage strip at the popup's foot. `fills` are 0 to 1 per limit. */
export const PopupStrip: React.FC<{fills: [number, number]}> = ({fills}) => (
  <div style={{width: 392, height: STRIP, boxSizing: 'border-box', padding: '9px 20px 0', background: P.strip, borderTop: `1px solid ${P.line}`, color: P.dim, fontSize: 12, lineHeight: '15px'}}>
    <div style={{display: 'flex', gap: 24}}>
      {([['5-hour limit', 38], ['Weekly limit', 27]] as const).map(([name, percent], i) => (
        <div key={name} style={{flex: 1}}>
          <div style={{display: 'flex', justifyContent: 'space-between'}}><span>{name}</span><span style={{color: P.text}}>{Math.round(percent * fills[i])}%</span></div>
          <div style={{height: 4, marginTop: 5, background: P.track}}><div style={{height: 4, width: `${percent * fills[i]}%`, background: P.fill}} /></div>
        </div>
      ))}
    </div>
    <div style={{marginTop: 5}}>Used so far, read 3 min ago</div>
  </div>
);

export const Cursor: React.FC<{x: number; y: number; press?: number}> = ({x, y, press = 0}) => (
  <svg style={{position: 'absolute', left: x - 3, top: y - 3, transform: `scale(${1 - 0.18 * press})`, transformOrigin: '5% 3%'}} width={66} height={99} viewBox="0 0 20 30">
    <path d="M1 1 L1 23 L6.5 18 L10.3 27 L14.2 25.3 L10.4 16.6 L18 16.6 Z" fill="#fff" stroke="#111" strokeWidth={1.4} strokeLinejoin="round" />
  </svg>
);
export const Ring: React.FC<{x: number; y: number; age: number; rest?: number}> = ({x, y, age, rest = 0}) => {
  if (age < 0) return null;
  const k = part(age, 0, 0.45);
  const r = 14 + 28 * k;
  return <div style={{position: 'absolute', left: x - r, top: y - r, width: 2 * r, height: 2 * r, borderRadius: r, boxSizing: 'border-box', border: `5px solid ${C.orange}`, opacity: mix(1, rest, part(age, 0.15, 0.7))}} />;
};
