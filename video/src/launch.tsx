// The launch film: moving words, warm light and close-ups. Every time comes from launch.json, on a 120-beat grid.
import React from 'react';
import {AbsoluteFill, Audio, Easing, interpolateColors, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import Q from './launch.json';
import {P, PopupList, PopupStrip, Session, STRIP} from './kit';
import {bump, clamp, Corners, Cursor, Grain, HEAD, IN, INOUT, L, Light, LINE, Mark, mix, OUT, Paper, part, rand, Ribs, Shutter, spring, Svg, track, Type, W} from './launchkit';

type S = {t: number; w: number; h: number; tall: boolean};
const HEAT = ['#FF9A3D', '#FFC98A', '#FFFFFF', '#FFFFFF'];
const UI = "'Segoe UI', sans-serif";
const NAMES = ['Podcast launch', 'Tax folder', 'Shop photos', 'Newsletter', 'Recipe app', 'Website redesign'];

// ---------------------------------------------------------------- 1. The hook
const Pill: React.FC<{text: string; k: number; size: number; o: number}> = ({text, k, size, o}) => (
  <div style={{fontFamily: HEAD, fontWeight: 500, fontSize: size, color: L.soft, border: '2px solid rgba(31,27,22,.16)', borderRadius: 99, padding: '0.28em 0.8em', background: 'rgba(250,248,244,.8)', opacity: o * clamp(k * 1.6), transform: `scale(${mix(0.6, 1, k)})`}}>{text}</div>
);

const Hook: React.FC<S> = ({t, w, h, tall}) => {
  const shut = part(t, Q.six - 0.2, Q.six - 0.02, IN), open2 = part(t, Q.six, Q.six + 0.4);
  const first = t < Q.six;
  const k = first ? part(t, -0.12, 0.42) * (1 - shut) : open2 * (1 - part(t, Q.cuts[0] - 0.16, Q.cuts[0], IN));
  const drift = first ? t : t - Q.six;
  const bw = (tall ? 860 : 1640) * k * (1 + 0.012 * drift), bh = (tall ? 1010 : 760) * k * (1 + 0.012 * drift);
  const clip = `inset(${(h - bh) / 2}px ${(w - bw) / 2}px)`;
  const gap = tall ? 92 : 84;
  return (
    <AbsoluteFill>
      <Paper w={w} h={h} t={t} />
      <AbsoluteFill style={{clipPath: shut > 0 || !first ? clip : undefined}}>
        {first ? null : NAMES.map((n, i) => {
          const row = i % 3, side = i < 3 ? -1 : 1, at = Q.six + 0.3 + 0.0625 * (row * 2 + (i < 3 ? 0 : 1));
          return (
            <div key={n} style={{position: 'absolute', left: 0, right: 0, top: h / 2 + side * ((tall ? 250 : 168) + row * gap) - (t - Q.six) * 9 - 32, display: 'flex', justifyContent: 'center'}}>
              <Pill text={n} k={spring(t, at, 2.6, 0.62)} size={tall ? 42 : 36} o={1 - 0.24 * row} />
            </div>
          );
        })}
        <Type t={t} at={-0.14} out={Q.six} leave="cut" x={w / 2} y={h / 2} size={tall ? 226 : 206} grow={0.07} step={0.07}
          lines={tall ? [['Your', 'AI'], ['is', {w: 'busy.', c: L.deep, scramble: [0.3, 0.95]}]] : [['Your', 'AI', 'is', {w: 'busy.', c: L.deep, scramble: [0.3, 0.95]}]]} />
        <Type t={t} at={Q.six + 0.04} out={Q.cuts[0]} leave="cut" x={w / 2} y={h / 2} size={tall ? 140 : 168} grow={0.07} step={0.06}
          lines={tall ? [['On', {w: 'six', c: L.deep}, 'things'], ['at', 'once.']] : [['On', {w: 'six', c: L.deep}, 'things', 'at', 'once.']]} />
      </AbsoluteFill>
      <Corners x={(w - bw) / 2} y={(h - bh) / 2} w={bw} h={bh} />
    </AbsoluteFill>
  );
};

/** Hard cuts on the beat: one thought, one colour, full frame. */
const Slam: React.FC<S & {at: number; lines: W[][]; back: string; ink: string; size: number; glow?: string}> = ({t, w, h, at, lines, back, ink, size, glow}) => {
  const hit = 1 + 0.16 * Math.exp(-(t - at) / 0.055) + 0.055 * (t - at);
  return (
    <AbsoluteFill style={{background: back}}>
      {glow ? <AbsoluteFill style={{background: `radial-gradient(closest-side at 50% 50%, ${glow}, transparent)`, opacity: 0.35 + 0.65 * Math.exp(-(t - at) / 0.3)}} /> : null}
      <AbsoluteFill style={{transform: `scale(${hit})`}}><Type t={t} at={at} out={99} mode="cut" lines={lines} size={size} x={w / 2} y={h / 2} color={ink} grow={0} lead={1} /></AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 2. The dark: keep checking, then a calmer way
const DOUBTS: [string, number, number, number, number?][] = [
  ['Is it done yet?', -560, -190, 1500], ['Which window was it?', 520, 150, 1750], ['Still running?', -900, 130, 2050], ['Did it stop?', 960, -200, 2250],
  ['Is it waiting for me?', -420, 420, 2500], ['How much is left?', -60, -560, 2700], ['Did I miss it?', 1900, 420, 2900], ['Try again?', 1000, -760, 3050], ['Is it done now?', 0, 120, 3300],
  ['Any errors?', -1500, -260, 3150], ['Still going?', -1300, 1050, 3350], ['Is it finished?', 900, 700, 3500], ['Which one stopped?', -1700, -1500, 3650], ['Done yet?', 2400, -1000, 3800], ['Now?', 300, -420, 3950],
  ...Array.from({length: 16}, (_, j): [string, number, number, number, number] => ['Now?', (j % 2 ? 1 : -1) * mix(140, 1050, rand(j * 7.7 + 2)), (j % 4 < 2 ? 1 : -1) * mix(20, 380, rand(j * 3.1 + 5)), 2750 + 62 * j, 1.05 + 0.055 * j]),
];
const Doubt: React.FC<S> = ({t, w, h, tall}) => {
  const up = part(t, Q.check, Q.check + 0.9), sink = part(t, Q.fly - 0.1, Q.fly + 0.9, INOUT), flare = part(t, Q.calm - 0.75, Q.calm, Easing.in(Easing.cubic));
  const lights: Light[] = [
    {x: 0.5 + 0.05 * Math.sin(t), y: 1.12, rx: mix(0.3, 0.78, up), ry: mix(0.2, tall ? 0.42 : 0.62, up) * (1 - 0.75 * sink), p: 1.15 * (1 - 0.8 * sink)},
    {x: 0.5, y: 0.5, rx: mix(0.05, 1.7, flare), ry: mix(0.03, 1.5, flare), p: 2.6 * flare},
  ];
  const go = t - Q.fly;
  return (
    <AbsoluteFill>
      <Ribs w={w} h={h} lights={lights} pitch={tall ? 90 : 104} />
      <Type t={t} at={Q.check + 0.05} out={Q.calm - 0.25} mode="rise" ramp={HEAT} size={tall ? 158 : 140} x={w / 2} y={h * (tall ? 0.44 : 0.46)} step={0.11} weight={500} lines={tall ? [['So', 'you', 'keep'], ['checking.']] : [['So', 'you', 'keep', 'checking.']]} />
      {go > 0 ? DOUBTS.map(([text, x, y, z0, late], i) => {
        const from = late ?? 0.03 * i;
        const z = z0 - 520 * go - 330 * go * go;
        if (z < 130) return null;
        const s = 900 / z, far = clamp((z - 900) / 1800), near = clamp((700 - z) / 500);
        return <div key={i} style={{position: 'absolute', left: w / 2 + x * (tall ? 0.52 : 1) * s, top: h / 2 + Math.sign(y) * ((tall ? 270 : 150) + Math.abs(y) * (tall ? 1.5 : 1) * s), transform: `translate(-50%,-50%) scale(${s})`, fontFamily: HEAD, fontWeight: 500, fontSize: tall ? 78 : 74, letterSpacing: '-0.03em', color: '#fff', whiteSpace: 'nowrap',
          opacity: clamp((go - from) * 4) * (1 - 0.65 * far) * (1 - near), filter: `blur(${6 * far + 20 * near}px)`}}>{text}</div>;
      }) : null}
      <AbsoluteFill style={{background: '#FFF9F0', opacity: part(t, Q.calm - 0.14, Q.calm, LINE)}} />
    </AbsoluteFill>
  );
};

const Calm: React.FC<S> = ({t, w, h, tall}) => {
  const up = part(t, Q.calm, Q.calm + 1), surge = part(t, Q.burst - 0.55, Q.burst, Easing.in(Easing.cubic));
  return (
    <AbsoluteFill>
      <Ribs w={w} h={h} pitch={tall ? 90 : 104} lights={[{x: 0.5, y: 1.14, rx: mix(0.2, 0.7, up) + 1.6 * surge, ry: mix(0.1, tall ? 0.36 : 0.52, up) + 1.5 * surge, p: 1.1 + 2 * surge}]} />
      <Type t={t} at={Q.calm + 0.08} out={Q.burst - 0.3} mode="rise" ramp={HEAT} size={tall ? 158 : 146} x={w / 2} y={h * 0.45} step={0.12} weight={500} lines={tall ? [['There’s', 'a'], ['calmer', 'way.']] : [['There’s', 'a', 'calmer', 'way.']]} />
      <AbsoluteFill style={{background: '#FFF9F0', opacity: part(t, Q.burst - 0.16, Q.burst, LINE)}} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 3. The wheel of projects becomes the mark
const DECK: [string, string, number][] = [['Website redesign', 'Build the header', 0.5], ['Podcast launch', 'Write the show notes', 0.75], ['Tax folder', 'Add up each month', 0.4], ['Shop photos', 'Cut out the backgrounds', 0.62], ['Newsletter', 'Pick three stories', 0.3], ['Recipe app', 'Test the timer', 0.85]];
const CARDS = 14, CW = 620, CH = 420;
/** The four sides that give a card its thickness; the rounded corners come from stacked outlines. */
const EDGES: [number, number, string][] = [[CW - 68, 18, `translateY(${-CH / 2}px) rotateX(90deg)`], [CW - 68, 18, `translateY(${CH / 2}px) rotateX(90deg)`], [18, CH - 68, `translateX(${-CW / 2}px) rotateY(90deg)`], [18, CH - 68, `translateX(${CW / 2}px) rotateY(90deg)`]];

const Face: React.FC<{i: number; shade: number}> = ({i, shade}) => {
  const [name, now, k] = DECK[i % DECK.length];
  return (
    <div style={{position: 'absolute', inset: 0, borderRadius: 34, background: 'linear-gradient(140deg,#FFFDF9,#EDE3D6 70%,#D9CBB9)', padding: '44px 48px', boxSizing: 'border-box', fontFamily: UI, color: '#2B1A00', overflow: 'hidden'}}>
      <div style={{fontSize: 58, fontWeight: 600, letterSpacing: '-0.02em'}}>{name}</div>
      <div style={{display: 'flex', alignItems: 'center', gap: 18, marginTop: 22, fontSize: 32, color: '#6B5A45'}}><span style={{width: 20, height: 20, borderRadius: 10, background: L.green}} />{now}</div>
      <div style={{height: 16, borderRadius: 8, background: 'rgba(43,26,0,.14)', marginTop: 40, overflow: 'hidden'}}><div style={{width: `${k * 100}%`, height: '100%', borderRadius: 8, background: L.green}} /></div>
      {[0.8, 0.62].map((q, j) => <div key={j} style={{height: 14, width: `${q * 100}%`, borderRadius: 7, background: 'rgba(43,26,0,.10)', marginTop: j ? 20 : 44}} />)}
      <div style={{position: 'absolute', inset: 0, background: '#1A0D04', opacity: shade}} />
    </div>
  );
};

const Wheel: React.FC<S & {bloom?: boolean}> = ({t, h, tall, bloom}) => {
  const [yaw, tilt, roll, z, x, y] = track(t, tall
    ? [[Q.burst, 34, -30, -14, -900, 0, 40], [Q.burst + 1.5, 52, -16, -8, 60, -40, 160], [Q.spokes, 60, -12, -6, 160, -30, 170], [Q.disc - 0.35, 90, 0, 0, -560, 0, 0], [Q.disc, 90, 0, 0, -1500, 0, 0]]
    : [[Q.burst, 34, -30, -14, -700, 0, 40], [Q.burst + 1.5, 52, -14, -8, 360, 20, 190], [Q.spokes, 60, -10, -6, 460, 40, 200], [Q.disc - 0.35, 90, 0, 0, -420, 0, 0], [Q.disc, 90, 0, 0, -1500, 0, 0]], Easing.inOut(Easing.cubic));
  const spin = -40 * (t - Q.burst) - 420 * part(t, Q.spokes, Q.disc + 0.2, Easing.in(Easing.quad));
  return (
    <AbsoluteFill style={{perspective: 2100, perspectiveOrigin: '50% 50%', filter: bloom ? 'blur(26px) brightness(1.5) saturate(1.5)' : undefined}}>
      <div style={{position: 'absolute', left: '50%', top: h / 2, transformStyle: 'preserve-3d', transform: `translate3d(${x}px,${y}px,${z}px) rotateZ(${roll}deg) rotateX(${tilt}deg) rotateY(${yaw}deg)`}}>
        {Array.from({length: CARDS}, (_, i) => {
          const a = (i * 360) / CARDS + spin, up = Math.cos((a * Math.PI) / 180), side = Math.sin((a * Math.PI) / 180);
          const edge = 0.55 + 0.45 * clamp(up);
          return (
            <div key={i} style={{position: 'absolute', left: -CW / 2, top: -CH / 2, width: CW, height: CH, transformStyle: 'preserve-3d', transform: `rotateX(${a}deg) translateY(${-(CH / 2 + 86)}px)`}}>
              {EDGES.map(([w0, h0, how], n) => <div key={'e' + n} style={{position: 'absolute', left: CW / 2 - w0 / 2, top: CH / 2 - h0 / 2, width: w0, height: h0, transform: how, background: `rgb(255,${Math.round(214 + 30 * edge)},${Math.round(160 + 70 * edge)})`, opacity: 0.62 + 0.38 * edge}} />)}
              {[-9, -7, -5, -3, -1, 1, 3, 5, 7, 9].map((d) => <div key={d} style={{position: 'absolute', inset: 0, borderRadius: 34, border: `4px solid rgba(255,${Math.round(214 + 30 * edge)},${Math.round(160 + 70 * edge)},${0.62 + 0.38 * edge})`, boxSizing: 'border-box', transform: `translateZ(${d}px)`}} />)}
              <div style={{position: 'absolute', inset: 0, transform: 'translateZ(8px)', backfaceVisibility: 'hidden'}}><Face i={i} shade={clamp(0.42 - 0.34 * up + 0.16 * side)} /></div>
              <div style={{position: 'absolute', inset: 0, transform: 'translateZ(-8px) rotateY(180deg)', backfaceVisibility: 'hidden'}}><Face i={i} shade={clamp(0.46 - 0.34 * up - 0.16 * side)} /></div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Reveal: React.FC<S> = (s) => {
  const {t, w, h, tall} = s;
  const flash = 1 - part(t, Q.burst, Q.burst + 0.75, Easing.out(Easing.quad));
  const spinning = t < Q.disc + 0.1;
  const melt = part(t, Q.disc - 0.32, Q.disc + 0.08, LINE);
  const lit = part(t, Q.disc - 0.2, Q.disc + 0.5);
  const slide = part(t, Q.glass - 0.4, Q.glass + 0.25, Easing.bezier(0.3, 0, 0.1, 1));
  const move = part(t, Q.name - 0.42, Q.name + 0.34, INOUT);
  const size = mix(tall ? 700 : 560, tall ? 520 : 300, move);
  const mx = tall ? w / 2 : mix(w / 2, w / 2 - 520, move), my = tall ? mix(h / 2, h * 0.4, move) : h / 2;
  const beat = 1 + 0.05 * bump(t, Q.glass, 0.4), hold = 1 + 0.03 * Math.max(0, t - Q.name - 0.4);
  const corner = part(t, Q.name + 0.2, Q.name + 1.3);
  const portal = part(t, Q.wipe - 0.36, Q.wipe + 0.06, Easing.bezier(0.7, 0, 0.6, 1));
  const px = mx + 20.3 * (size / 88), pq = 22.7 * (size / 88);
  return (
    <AbsoluteFill style={{background: L.night}}>
      {spinning ? (
        <>
          <AbsoluteFill style={{background: `radial-gradient(closest-side at 50% 52%, #F5701A, #7A2E0C 45%, #1A0D08 85%, ${L.night})`, opacity: 0.85 * (1 - melt), transform: 'scale(1.5)'}} />
          <AbsoluteFill style={{filter: melt > 0 ? `blur(${34 * melt}px)` : undefined, opacity: 1 - part(t, Q.disc - 0.1, Q.disc + 0.1, LINE)}}>
            <Wheel {...s} />
            <AbsoluteFill style={{mixBlendMode: 'screen', opacity: 0.55 + 0.45 * flash}}><Wheel {...s} bloom /></AbsoluteFill>
          </AbsoluteFill>
          <AbsoluteFill style={{background: '#FFF9F0', opacity: flash}} />
        </>
      ) : null}
      {corner > 0 ? <AbsoluteFill style={{opacity: corner}}><Ribs w={w} h={h} pitch={tall ? 90 : 104} lights={[{x: -0.02 + 0.035 * (t - Q.name), y: 1.02, rx: 0.42 * corner, ry: 0.72 * corner, p: 1.15}, {x: 1.02 - 0.035 * (t - Q.name), y: -0.04, rx: 0.36 * corner, ry: 0.5 * corner, p: 1.1}]} /></AbsoluteFill> : null}
      <AbsoluteFill style={{transform: `scale(${hold})`}}>
      {t > Q.disc - 0.25 ? (
        <Mark x={mx + (1 - part(t, Q.glass - 0.4, Q.glass + 0.2, INOUT)) * 9 * (size / 88)} y={my} size={size * beat} slide={slide} away={w * 0.62} back={L.night} glow={lit * (1 - 0.55 * corner) * (0.75 + 0.5 * bump(t, Q.glass, 0.7))} bigScale={mix(0.72, 1, spring(t, Q.disc - 0.12, 2.2, 0.5))} o={part(t, Q.disc - 0.25, Q.disc + 0.05, LINE)} />
      ) : null}
      <Name t={t} at={Q.name + (tall ? 0 : 0.1)} x={tall ? w / 2 : w / 2 - 340} y={tall ? h * 0.61 : h / 2} size={tall ? 164 : 196} center={tall} loose={tall ? 0.06 : 0.16} />
      </AbsoluteFill>
      {portal > 0 ? <Portal x={w / 2 + (px - w / 2) * hold} y={h / 2 + (my - h / 2) * hold} r={mix(pq, Math.hypot(w, h) * 1.02, portal)} color={L.paper} rim /> : null}
    </AbsoluteFill>
  );
};

/** The small frosted disc opens into the next scene: the film's own way to cut. */
const Portal: React.FC<{x: number; y: number; r: number; color: string; rim?: boolean}> = ({x, y, r, color, rim}) => (
  <Svg><circle cx={x} cy={y} r={r} fill={color} />{rim ? <circle cx={x} cy={y} r={r} fill="none" stroke="#fff" strokeWidth={26} opacity={0.55} /> : null}</Svg>
);

/** The name comes up letter by letter behind an edge while its spacing closes. */
const Name: React.FC<{t: number; at: number; x: number; y: number; size: number; center?: boolean; loose?: number}> = ({t, at, x, y, size, center, loose = 0.16}) => {
  if (t < at) return null;
  const close = part(t, at, at + 1.25);
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(${center ? '-50%' : '0'}, -50%)`, fontFamily: HEAD, fontWeight: 600, fontSize: size, lineHeight: 1.15, whiteSpace: 'pre', color: '#fff', overflow: 'hidden', padding: '0 0.1em', margin: '0 -0.1em', letterSpacing: `${mix(loose, -0.04, close)}em`}}>
      {[...'Work Glance'].map((ch, i) => { const k = part(t, at + 0.035 * i, at + 0.035 * i + 0.65); return <span key={i} style={{display: 'inline-block', transform: `translateY(${(1 - k) * 105}%)`, filter: k < 1 ? `blur(${(1 - k) * 0.12}em)` : undefined}}>{ch === ' ' ? '\u00a0' : ch}</span>; })}
    </div>
  );
};

// ---------------------------------------------------------------- 4. One small icon
const BAR = {w: 2700, h: 216, icon: 2130};
const Bar: React.FC<{fade: number}> = ({fade}) => (
  <div style={{position: 'absolute', left: 0, top: 0, width: BAR.w, height: BAR.h, borderRadius: BAR.h / 2, background: 'linear-gradient(#FFFFFF,#F6F2EB)', boxShadow: '0 60px 90px -20px rgba(70,50,25,.24), 0 6px 14px rgba(70,50,25,.08), inset 0 3px 0 #fff', opacity: 1 - fade}}>
    <Svg>
      {[0, 1, 2, 3].map((i) => <rect key={i} x={96 + (i % 2) * 42} y={68 + (i > 1 ? 42 : 0)} width={36} height={36} rx={6} fill="#C9C1B5" />)}
      <rect x={236} y={56} width={560} height={104} rx={52} fill="#EEE8DE" /><circle cx={300} cy={104} r={17} fill="none" stroke="#A79D8F" strokeWidth={7} /><path d="M313 117l16 16" stroke="#A79D8F" strokeWidth={7} strokeLinecap="round" />
      {['#E3DBCF', '#D9D0C2', '#E3DBCF', '#D9D0C2', '#E3DBCF'].map((c, i) => <rect key={i} x={860 + i * 140} y={58} width={100} height={100} rx={24} fill={c} />)}
      <path d="M1700 122l26-26 26 26" fill="none" stroke="#8D867C" strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" />
      <g fill="none" stroke="#8D867C" strokeWidth={9} strokeLinecap="round"><path d="M1812 98a52 52 0 0 1 72 0M1829 117a28 28 0 0 1 38 0" /></g><circle cx={1848} cy={137} r={8} fill="#8D867C" />
    </Svg>
    <div style={{position: 'absolute', left: 346, top: 74, fontFamily: UI, fontSize: 42, color: '#A79D8F'}}>Search</div>
    <div style={{position: 'absolute', left: 2330, top: 62, fontFamily: UI, fontSize: 70, lineHeight: '92px', color: '#3A332A'}}>10:28</div>
  </div>
);

const Tray: React.FC<S> = ({t, w, h, tall}) => {
  const [fx, sy, s] = track(t, tall
    ? [[Q.wipe - 0.2, 1960, h * 0.66, 0.95], [Q.pan, 1960, h * 0.62, 0.97], [Q.pan + 0.7, BAR.icon, h * 0.5, 1.9], [Q.alone, BAR.icon, h * 0.5, 2.02], [Q.press, BAR.icon, h * 0.5, 1.75]]
    : [[Q.wipe - 0.2, 1350, h * 0.68, 0.64], [Q.pan, 1350, h * 0.66, 0.66], [Q.pan + 0.7, BAR.icon, h * 0.5, 2.1], [Q.alone, BAR.icon, h * 0.5, 2.25], [Q.press, BAR.icon, h * 0.5, 1.7]]);
  const n = Q.counts.filter((c) => t >= c).length, pop = Math.max(...Q.counts.map((c) => bump(t, c, 0.28)));
  const rise = spring(t, Q.wipe - 0.05, 1.6, 0.72), fade = part(t, Q.alone, Q.alone + 0.3, LINE);
  const press = bump(t, Q.press - 0.05, 0.22), reach = part(t, Q.alone + 0.05, Q.press - 0.04, Easing.bezier(0.5, 0, 0.1, 1));
  const size = 170 * s, cx = w / 2, cy = sy + (1 - rise) * h * 0.5;
  const rings = [0, 0.09, 0.2, 0.33].map((d) => part(t, Q.press + d, Q.press + d + 0.62, Easing.out(Easing.cubic)));
  return (
    <AbsoluteFill>
      <Paper w={w} h={h} t={t} />
      <AbsoluteFill style={{background: `radial-gradient(circle ${tall ? 820 : 760}px at 50% ${(cy / h) * 100}%, rgba(254,150,60,.6), rgba(254,155,64,.42) 22%, rgba(254,162,70,.2) 48%, rgba(254,170,78,.06) 74%, rgba(254,177,85,0))`, opacity: 0.9 * bump(t, Q.press, 0.75) + 0.28 * fade}} />
      <div style={{position: 'absolute', left: cx, top: cy, transform: `scale(${s}) translate(${-fx}px, ${-BAR.h / 2}px)`, transformOrigin: '0 0'}}><Bar fade={fade} /></div>
      <Svg>{rings.map((k, i) => <circle key={i} cx={cx} cy={cy} r={mix(120, tall ? 560 : 500, k)} fill="none" stroke={i % 2 ? L.orange : L.hot} strokeWidth={mix(20, 2, k)} opacity={k > 0 ? 0.8 * (1 - k) : 0} />)}</Svg>
      <Mark x={cx + (BAR.icon - fx) * s} y={cy} size={size * (1 - 0.12 * press) * (1 + 0.05 * pop)} status={clamp((t - Q.counts[0]) / 0.12)} n={n} pop={pop} back={fade > 0.5 ? L.paper : '#FBF8F3'} />
      <Type t={t} at={Q.wipe + 0.08} out={Q.pan + 0.05} leave="up" x={cx} y={h * (tall ? 0.36 : 0.33)} size={tall ? 210 : 190} lines={tall ? [['One', 'small'], [{w: 'icon.', c: L.deep}]] : [['One', 'small', {w: 'icon.', c: L.deep}]]} />
      {t > Q.alone ? <div style={{opacity: 1 - part(t, Q.press + 0.2, Q.press + 0.42, LINE)}}><Cursor x={mix(cx + w * 0.42, cx + 34, reach)} y={mix(cy + h * 0.44, cy + 30, reach)} press={press} s={tall ? 1.9 : 1.7} /></div> : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 5. The popup
const SESSIONS: Session[] = [
  {project: 'Website redesign', title: 'Build the new home page', time: '24 min', task: 'Moving the approved design into code.', start: 0, ticks: [Q.ticks[0], Q.ticks[2]],
    steps: ['Read the design notes', 'Set up the page', 'Build the header', 'Check it on a phone'], now: ['Read design-notes.md', 'Edit home.html', 'Edit header.css']},
  {project: 'Podcast launch', title: 'Prepare episode one', time: '1 h 5 min', task: 'Writing show notes from the recording.', start: 1, ticks: [Q.ticks[1], Q.ticks[3]],
    steps: ['Transcribe the recording', 'Pick the best quotes', 'Write the show notes', 'Draft the launch post'], now: ['Read transcript.txt', 'Write notes.docx', 'Write a short summary']},
  {project: 'Tax folder', title: 'Sort the receipts', time: '12 min', task: 'Grouping receipts by month.', start: 1, ticks: [Q.ticks[4]],
    steps: ['Read every receipt', 'Group them by month', 'Add up each month', 'Write the summary'], now: ['Read march.pdf', 'Add up March']},
];
const Z = 3, PW = 392 * Z, SECTION = 236 * Z, PH = (3 * 236 + STRIP + 10) * Z; // laid out large, shown smaller, so close-ups stay sharp

const Panel: React.FC<{t: number; fills: [number, number]}> = ({t, fills}) => {
  const lift = part(t, Q.usage - 0.2, Q.usage + 0.4), body = 1 - part(t, Q.usage - 0.2, Q.usage + 0.12, LINE), round = 13 * Z, sweep = part(t, Q.land[2] + 0.1, Q.steps - 0.1, LINE);
  return (
  <div style={{position: 'absolute', left: 0, top: 0, width: PW, height: PH, transformStyle: 'preserve-3d', fontFamily: UI}}>
    <div style={{position: 'absolute', inset: 0, opacity: body, borderRadius: round, background: P.bg, boxShadow: '0 0 0 3px #4A4E4B, 0 0 0 16px rgba(255,255,255,.35), 0 90px 160px rgba(60,35,10,.42)'}} />
    {SESSIONS.map((s, i) => {
      const k = spring(t, Q.land[i] - 0.3, 1.7, 0.72);
      return (
        <div key={s.project} style={{position: 'absolute', left: 0, top: i * SECTION, width: PW, height: SECTION, opacity: clamp((t - Q.land[i] + 0.3) / 0.16) * body, transform: `translateZ(${Math.max(2, (1 - k) * 620)}px) translateY(${(1 - k) * -90}px)`, background: k < 0.985 ? P.bg : undefined, borderRadius: 30, boxShadow: k < 0.985 ? `0 ${80 * (1 - k)}px ${120 * (1 - k)}px rgba(0,0,0,.5)` : undefined}}>
          {i ? <div style={{position: 'absolute', left: 60, right: 60, top: 0, height: 3, background: P.line}} /> : null}
          <div style={{zoom: Z}}><PopupList sessions={[s]} t={t} /></div>
        </div>
      );
    })}
    {sweep > 0 && sweep < 1 ? <div style={{position: 'absolute', inset: 0, borderRadius: round, overflow: 'hidden', transform: 'translateZ(4px)'}}><div style={{position: 'absolute', inset: '-30%', background: 'linear-gradient(118deg, rgba(255,220,170,0) 43%, rgba(255,226,186,.17) 50%, rgba(255,220,170,0) 57%)', transform: `translateX(${mix(-75, 75, sweep)}%)`}} /></div> : null}
    <div style={{position: 'absolute', left: 0, bottom: 0, width: PW, height: STRIP * Z, overflow: 'hidden', borderRadius: `${round * lift}px ${round * lift}px ${round}px ${round}px`, transform: 'translateZ(2px)', boxShadow: lift > 0 ? `0 ${50 * lift}px ${100 * lift}px rgba(60,35,10,${0.4 * lift})` : undefined}}><div style={{zoom: Z}}><PopupStrip fills={fills} /></div></div>
  </div>
  );
};

/** Puts the panel's point (fx, fy) at the screen's (px, py), then tilts around it. */
const Popup: React.FC<S> = ({t, w, h, tall}) => {
  const strip = PH - (STRIP * Z) / 2;
  const [px, py, s, rx, ry, rz, fx, fy] = track(t, tall ? [
    [Q.popup - 0.02, w * 0.6, h * 0.5, 0.02, 50, -30, 20, PW / 2, PH * 0.4],
    [Q.popup + 0.75, w * 0.56, h * 0.68, 0.72, 34, -16, 12, PW / 2, PH * 0.4],
    [Q.steps - 0.15, w * 0.54, h * 0.67, 0.76, 30, -13, 9, PW / 2, PH * 0.42],
    [Q.steps + 0.6, w * 0.5, h * 0.6, 0.84, 10, 13, -4, PW * 0.5, SECTION * 0.66],
    [Q.ticks[2] + 0.2, w * 0.5, h * 0.6, 0.86, 8, 11, -3, PW * 0.5, SECTION * 0.95],
    [Q.ticks[4], w * 0.5, h * 0.6, 0.86, 6, 9, -2, PW * 0.5, SECTION * 2.35],
    [Q.usage - 0.25, w * 0.5, h * 0.6, 0.86, 6, 8, -2, PW * 0.5, SECTION * 2.5],
    [Q.usage + 0.55, w * 0.5, h * 0.575, 0.84, 0, 0, 0, PW * 0.5, strip],
    [Q.needs - 0.2, w * 0.5, h * 0.575, 0.87, 0, 0, 0, PW * 0.5, strip],
    [Q.needs + 0.12, w * 0.5, h * 1.2, 0.87, 0, 0, 0, PW * 0.5, strip],
  ] : [
    [Q.popup - 0.02, w * 0.53, h * 0.5, 0.02, 50, -40, 20, PW / 2, PH * 0.4],
    [Q.popup + 0.75, w * 0.71, h * 0.56, 0.74, 32, -24, 13, PW / 2, PH * 0.36],
    [Q.steps - 0.15, w * 0.7, h * 0.55, 0.79, 28, -20, 10, PW / 2, PH * 0.38],
    [Q.steps + 0.6, w * 0.69, h * 0.53, 0.98, 8, 19, -4, PW * 0.5, SECTION * 0.62],
    [Q.ticks[2] + 0.2, w * 0.69, h * 0.53, 1.0, 7, 17, -3, PW * 0.5, SECTION * 0.9],
    [Q.ticks[4], w * 0.69, h * 0.53, 1.0, 6, 14, -2, PW * 0.5, SECTION * 2.2],
    [Q.usage - 0.25, w * 0.69, h * 0.53, 1.0, 6, 13, -2, PW * 0.5, SECTION * 2.4],
    [Q.usage + 0.55, w * 0.5, h * 0.7, 1.32, 0, 0, 0, PW * 0.5, strip],
    [Q.needs - 0.2, w * 0.5, h * 0.7, 1.37, 0, 0, 0, PW * 0.5, strip],
    [Q.needs + 0.12, w * 0.5, h * 1.3, 1.37, 0, 0, 0, PW * 0.5, strip],
  ]);
  const fills: [number, number] = t < Q.usage ? [1, 1] : [part(t, Q.bars[0], Q.bars[0] + 0.8), part(t, Q.bars[1], Q.bars[1] + 0.8)];
  const sun = part(t, Q.popup, Q.popup + 0.9, Easing.bezier(0.3, 0, 0.1, 1)), u = (170 * (tall ? 1.75 : 1.7)) / 88; // u: the icon as the last scene left it
  return (
    <AbsoluteFill>
      <Paper w={w} h={h} t={t} />
      <Svg style={{filter: `blur(${70 * Math.min(1, sun * 1.3)}px)`}}>
        <circle cx={mix(w / 2 - 9 * u, px, sun)} cy={mix(h / 2, tall ? h * 0.62 : h * 0.55, sun)} r={mix(34 * u, tall ? 560 : 600, sun)} fill={L.orange} opacity={mix(1, 0.62, sun)} />
        <circle cx={mix(w / 2 + 20.3 * u, tall ? px + 300 : px + 420, sun)} cy={mix(h / 2, h * 0.35, sun)} r={mix(22.7 * u, 330, sun)} fill={interpolateColors(sun, [0, 0.4], [L.green, '#BDB4A8'])} opacity={mix(1, 0.5, sun)} />
        <text x={w / 2 - 23 * u} y={h / 2 + 17.5 * u} fontFamily={UI} fontWeight={700} fontSize={50 * u} textAnchor="middle" fill="#2B1A00" opacity={1 - part(t, Q.popup, Q.popup + 0.14, LINE)}>3</text>
      </Svg>
      <AbsoluteFill style={{perspective: 2600, perspectiveOrigin: '50% 50%'}}>
        <div style={{position: 'absolute', left: 0, top: 0, transformStyle: 'preserve-3d', transformOrigin: '0 0', opacity: clamp((t - Q.popup) / 0.08), transform: `translate3d(${px}px,${py}px,0) scale(${s}) rotateX(${rx}deg) rotateY(${ry}deg) rotateZ(${rz}deg) translate(${-fx}px,${-fy}px)`}}>
          <Panel t={t} fills={fills} />
        </div>
      </AbsoluteFill>
      {tall ? <AbsoluteFill style={{background: `linear-gradient(${L.paper} 0, ${L.paper} 31.5%, ${L.paper}00 39%)`, opacity: part(t, Q.steps - 0.1, Q.steps + 0.3, LINE) * (1 - part(t, Q.usage - 0.1, Q.usage + 0.3, LINE))}} /> : null}
      <Type t={t} at={Q.popup + 0.2} out={Q.steps - 0.16} x={tall ? w / 2 : 130} y={tall ? h * 0.222 : h / 2} align={tall ? 'center' : 'left'} size={tall ? 178 : 184} lines={[['Every'], [{w: 'project.', c: L.deep}]]} step={0.12} leave="up" lead={0.98} />
      <Type t={t} at={Q.steps + 0.1} out={Q.usage - 0.16} x={tall ? w / 2 : 130} y={tall ? h * 0.222 : h / 2} align={tall ? 'center' : 'left'} size={tall ? 178 : 184} lines={[['Every'], [{w: 'step.', c: L.deep}]]} step={0.12} leave="up" lead={0.98} />
      <Type t={t} at={Q.usage + 0.12} out={Q.needs - 0.16} x={w / 2} y={tall ? h * 0.4 : h * 0.31} size={tall ? 140 : 176} lines={[['And', 'how', 'much'], ['you’ve', {w: 'used.', c: L.deep}]]} leave="up" />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 6. It turns red
const Needs: React.FC<S> = ({t, w, h, tall}) => {
  const red = t >= Q.red, size = (tall ? 620 : 500) * mix(0.5, 1, spring(t, Q.needs + 0.02, 1.9, 0.62)) * (1 + 0.03 * (t - Q.needs));
  const y = tall ? h * 0.57 : h * 0.63, u = size / 88, flood = part(t, Q.red + 0.1, Q.red + 0.42, Easing.bezier(0.7, 0, 0.7, 1));
  const shake = red ? Math.sin((t - Q.red) * 60) * 10 * Math.exp(-(t - Q.red) / 0.08) : 0;
  return (
    <AbsoluteFill>
      <Paper w={w} h={h} t={t} />
      <Type t={t} at={Q.needs + 0.06} out={99} x={w / 2} y={tall ? h * 0.27 : h * 0.24} size={tall ? 184 : 166} lines={tall ? [['When', 'it'], ['needs', 'you,']] : [['When', 'it', 'needs', 'you,']]} />
      <Mark x={w / 2 + shake} y={y} size={size} status={1} color={red ? L.red : L.green} n={red ? 1 : 3} pop={bump(t, Q.red, 0.35)} back={L.paper} />
      {flood > 0 ? <Portal x={w / 2 + 20.3 * u} y={y} r={mix(22.7 * u, Math.hypot(w, h), flood)} color={L.red} /> : null}
      <Type t={t} at={Q.red + 0.3} out={99} x={w / 2} y={h / 2} size={tall ? 236 : 250} color="#fff" step={0.09} lines={tall ? [['it', 'turns'], ['red.']] : [['it', 'turns', 'red.']]} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 7. The phone
const D = {bg: '#242625', strip: '#1D1F1E', line: '#3A3D3B', track: '#474B48', text: '#F3F5F3', dim: '#A9B0AB', green: '#4ADE80', red: '#FF8A80', fill: '#22C55E'};
const PhoneRow: React.FC<{project: string; title: string; right: string; needs?: string; task: string; done: number; steps: string[]; k: number}> = ({project, title, right, needs, task, done, steps, k}) => (
  <div style={{borderTop: `1px solid ${D.line}`, padding: '18px 0 20px'}}>
    <div style={{fontSize: 20, fontWeight: 600, marginBottom: 8}}>{project}</div>
    <div style={{position: 'relative', paddingLeft: 21}}>
      <span style={{position: 'absolute', left: 1, top: 8, width: 8, height: 8, borderRadius: 4, background: needs ? D.red : D.green}} />
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}><b style={{fontSize: 16, fontWeight: 600}}>{title}</b><span style={{fontSize: 14, color: needs ? D.red : D.dim}}>{right}</span></div>
      {needs ? <div style={{fontSize: 15, color: D.red, marginTop: 3}}>{needs}</div> : null}
      <div style={{fontSize: 15, marginTop: 4}}>{task}</div>
      <div style={{display: 'flex', alignItems: 'center', gap: 10, margin: '10px 0 6px'}}><div style={{flex: 1, height: 6, borderRadius: 3, background: D.track, overflow: 'hidden'}}><div style={{width: `${(100 * k) / steps.length}%`, height: 6, background: D.fill}} /></div><span style={{fontSize: 14, color: D.dim}}>{done} of {steps.length}</span></div>
      {steps.map((s, i) => <div key={s} style={{display: 'flex', fontSize: 15, lineHeight: '27px', color: i === done ? D.text : D.dim, fontWeight: i === done ? 600 : 400}}><span style={{width: 22, color: i > done ? D.dim : D.green, fontSize: i === done ? 11 : 14}}>{i < done ? '✓' : i === done ? '●' : '○'}</span>{s}</div>)}
    </div>
  </div>
);

const PHONE = {w: 390, h: 812};
const PhoneScreen: React.FC<{t: number}> = ({t}) => {
  const tick = Q.phone + 2.5;
  return (
    <div style={{width: PHONE.w, height: PHONE.h, background: D.bg, color: D.text, fontFamily: UI, position: 'relative', overflow: 'hidden'}}>
      <div style={{position: 'relative', zIndex: 1, background: D.bg, height: 52, boxSizing: 'border-box', display: 'flex', justifyContent: 'space-between', padding: '15px 30px 0', fontSize: 15, fontWeight: 600}}><span>10:42</span><span style={{display: 'flex', gap: 5, alignItems: 'flex-end', height: 17}}>{[5, 8, 11, 14].map((q) => <i key={q} style={{width: 3.5, height: q, borderRadius: 1, background: D.text}} />)}<i style={{width: 24, height: 12, borderRadius: 3.5, border: `1.5px solid ${D.text}`, marginLeft: 6, boxSizing: 'border-box'}} /></span></div>
      <div style={{padding: '12px 22px 0', transform: `translateY(${-239 * part(t, Q.phone + 1.35, Q.phone + 2.1, INOUT)}px)`}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 14, marginBottom: 22, height: 54}}>
          <div style={{position: 'relative', width: 58, height: 54}}><Mark x={29} y={27} size={60} status={1} color={L.red} n={1} back={D.bg} pop={bump(t, Q.phone + 0.55, 0.4)} /></div>
          <div><div style={{fontSize: 25, fontWeight: 600, lineHeight: 1.15}}>1 waiting for you</div><div style={{fontSize: 16, color: D.dim}}>2 running</div></div>
        </div>
        <PhoneRow project="Podcast launch" title="Prepare episode one" right="Waiting for you" needs="Needs: permission to run a command" task="Writing show notes from the recording." done={3} k={3} steps={['Transcribe the recording', 'Pick the best quotes', 'Write the show notes', 'Draft the launch post']} />
        <PhoneRow project="Website redesign" title="Build the new home page" right="38 min" task="Moving the approved design into code." done={t < tick ? 2 : 3} k={2 + part(t, tick, tick + 0.5)} steps={['Read the design notes', 'Set up the page', 'Build the header', 'Check it on a phone']} />
        <PhoneRow project="Tax folder" title="Sort the receipts" right="26 min" task="Grouping receipts by month." done={2} k={2} steps={['Read every receipt', 'Group them by month', 'Add up each month', 'Write the summary']} />
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, zIndex: 1, background: D.strip, borderTop: `1px solid ${D.line}`, padding: '13px 22px 26px', color: D.dim, fontSize: 14}}>
        <div style={{display: 'flex', gap: 24}}>{([['5-hour limit', 38], ['Weekly limit', 27]] as const).map(([n, v]) => <div key={n} style={{flex: 1}}><div style={{display: 'flex', justifyContent: 'space-between'}}><span>{n}</span><span style={{color: D.text}}>{v}%</span></div><div style={{height: 6, borderRadius: 3, background: D.track, marginTop: 7, overflow: 'hidden'}}><div style={{width: `${v}%`, height: 6, background: D.fill}} /></div></div>)}</div>
      </div>
      <div style={{position: 'absolute', left: PHONE.w / 2 - 55, top: 11, width: 110, height: 30, borderRadius: 15, background: '#000', zIndex: 2}} />
    </div>
  );
};

const Phone: React.FC<S> = ({t, w, h, tall}) => {
  const zoom = 2.6, up = spring(t, Q.phone + 0.05, 1.25, 0.74), out = part(t, Q.three[0] - 0.22, Q.three[0], IN), drift = t - Q.phone;
  const s = ((tall ? 1130 : 1480) / (PHONE.h * zoom)) * (1 + 0.012 * drift);
  const [rx, ry, rz] = [mix(38, 7 - 2 * drift, up), mix(-46, -17 + 5.5 * drift, up), mix(16, 4 - 1.2 * drift, up)];
  const cx = tall ? w * 0.5 : w * 0.735, cy = (tall ? h * 0.67 : h * 0.78) + (1 - up) * h * 0.9 + out * h * 0.5;
  const fold = part(t, Q.phone - 0.02, Q.phone + 0.42, Easing.bezier(0.3, 0, 0.1, 1));
  const [W0, H0] = [PHONE.w * zoom, PHONE.h * zoom];
  return (
    <AbsoluteFill style={{background: L.orange}}>
      <Svg style={{filter: 'blur(50px)'}}><circle cx={w * (tall ? 0.95 : 0.98)} cy={h * 0.12} r={tall ? 380 : 420} fill="#FFD7A3" opacity={0.9} /><circle cx={w * 0.04} cy={h * 0.98} r={tall ? 420 : 460} fill="#F7923A" opacity={0.75} /></Svg>
      {fold < 1 ? <Portal x={mix(w / 2, cx, fold)} y={mix(h / 2, h * 0.86, fold)} r={mix(Math.hypot(w, h) * 0.62, 0, fold)} color={L.red} /> : null}
      <Type t={t} at={Q.phone + 0.3} out={Q.three[0] - 0.24} x={tall ? w / 2 : 130} y={tall ? h * 0.19 : h * 0.47} align={tall ? 'center' : 'left'} size={tall ? 176 : 164} color="#2B1A00" lines={[['On', 'your'], ['phone,', 'too.']]} step={0.1} leave="up" lead={1} />
      <div style={{position: 'absolute', left: tall ? 0 : 140, right: tall ? 0 : undefined, textAlign: 'center', top: tall ? h * 0.293 : h * 0.68, fontFamily: HEAD, fontWeight: 500, fontSize: tall ? 50 : 46, letterSpacing: '-0.02em', color: '#7A4A12', opacity: part(t, Q.phone + 1, Q.phone + 1.4) * (1 - out)}}>On the same Wi-Fi as your PC.</div>
      <AbsoluteFill style={{perspective: 2400, perspectiveOrigin: '50% 45%'}}>
        <div style={{position: 'absolute', left: cx, top: cy, transformStyle: 'preserve-3d', transform: `scale(${s}) rotateX(${rx}deg) rotateY(${ry}deg) rotateZ(${rz}deg)`}}>
          {[-26, -20, -14, -8, -2].map((d, i) => <div key={d} style={{position: 'absolute', left: -W0 / 2 - 38, top: -H0 / 2 - 38, width: W0 + 76, height: H0 + 76, borderRadius: 168, background: i === 0 ? '#1B1815' : i % 2 ? '#CFC7BC' : '#8E867B', transform: `translateZ(${d * 1.6}px)`, boxShadow: i === 0 ? '-60px 130px 150px rgba(90,45,5,.5)' : undefined}} />)}
          <div style={{position: 'absolute', left: -W0 / 2 - 34, top: -H0 / 2 - 34, width: W0 + 68, height: H0 + 68, borderRadius: 164, background: '#0B0A0A'}} />
          <div style={{position: 'absolute', left: -W0 / 2, top: -H0 / 2, width: W0, height: H0, borderRadius: 132, overflow: 'hidden', transform: 'translateZ(1px)'}}>
            <div style={{zoom}}><PhoneScreen t={t} /></div>
            <div style={{position: 'absolute', inset: '-60%', zIndex: 3, background: `linear-gradient(115deg, rgba(255,255,255,0) 40%, rgba(255,255,255,.13) 50%, rgba(255,255,255,0) 60%)`, transform: `translateX(${mix(-45, 45, part(t, Q.phone + 0.5, Q.phone + 2, LINE))}%)`}} />
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 8. The wall, and the end
const TONE = [['#242625', '#F3F5F3', '#A9B0AB', '#474B48'], ['#FFFFFF', '#1B1F1C', '#5F6661', '#DDE0DD'], ['#FEB155', '#2B1A00', '#7A4A12', 'rgba(43,26,0,.2)'], ['#EDE5D9', '#2B1A00', '#7A6A55', 'rgba(43,26,0,.14)']];
const MORE = [...DECK, ['Trip to Goa', 'Compare the hotels', 0.45], ['Old laptop', 'Sort the downloads', 0.7], ['Garden plan', 'Draw the beds', 0.25], ['Book club', 'Write five questions', 0.9], ['Team survey', 'Read the answers', 0.55]] as [string, string, number][];
const Tile: React.FC<{n: number; tone: number; tall: number}> = ({n, tone, tall}) => {
  const [name, now, k] = MORE[n % MORE.length], [bg, ink, dim, tr] = TONE[tone], done = Math.round(k * 5);
  return (
    <div style={{width: 520, height: tall, borderRadius: 30, background: bg, color: ink, padding: '36px 38px', boxSizing: 'border-box', fontFamily: UI, overflow: 'hidden'}}>
      <div style={{fontSize: 44, fontWeight: 600, letterSpacing: '-0.02em', whiteSpace: 'nowrap'}}>{name}</div>
      <div style={{fontSize: 27, color: dim, marginTop: 8, whiteSpace: 'nowrap'}}>{now}</div>
      <div style={{height: 12, borderRadius: 6, background: tr, marginTop: 26, overflow: 'hidden'}}><div style={{height: 12, width: `${k * 100}%`, background: '#22C55E', borderRadius: 6}} /></div>
      {tall > 280 ? [0.75, 0.6, 0.82, 0.5].slice(0, tall > 380 ? 4 : 2).map((q, i) => <div key={i} style={{display: 'flex', alignItems: 'center', gap: 16, marginTop: 24}}><span style={{width: 22, height: 22, borderRadius: 11, border: `3px solid ${i < done - 1 ? '#22C55E' : dim}`, background: i < done - 1 ? '#22C55E' : 'none', boxSizing: 'border-box'}} /><i style={{height: 13, width: `${q * 78}%`, borderRadius: 7, background: tr}} /></div>) : null}
    </div>
  );
};

const Wall: React.FC<S> = ({t, w, h, tall}) => {
  const k = part(t, Q.wall, Q.flood + 0.2, Easing.bezier(0.2, 0.6, 0.2, 1)), s = mix(tall ? 1.75 : 2.3, tall ? 0.52 : 0.56, k);
  const flood = part(t, Q.flood, Q.flood + 0.4, Easing.bezier(0.7, 0, 0.5, 1));
  const heights = [230, 430, 330, 430, 230, 330];
  return (
    <AbsoluteFill style={{background: '#16120E'}}>
      <AbsoluteFill style={{perspective: 2200}}>
        <div style={{position: 'absolute', left: w / 2, top: h / 2, transform: `scale(${s}) rotateX(${mix(26, 8, k)}deg) rotateZ(${mix(-12, -5, k)}deg)`}}>
          {[-3, -2, -1, 0, 1, 2, 3].map((c) => (
            <div key={c} style={{position: 'absolute', left: c * 556 - 260, top: -1980 + (c % 2 ? 90 : -90) + (c % 2 ? -1 : 1) * 190 * (t - Q.wall), display: 'flex', flexDirection: 'column', gap: 36}}>
              {Array.from({length: 11}, (_, r) => <Tile key={r} n={(c + 3) * 4 + r} tone={[0, 1, 3, 0, 2, 1, 0, 3, 1, 2, 0][(r * 3 + (c + 3) * 5) % 11]} tall={heights[(r + c + 9) % 6]} />)}
            </div>
          ))}
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(closest-side, rgba(22,18,14,0) 40%, rgba(22,18,14,.72))', transform: 'scale(1.5)'}} />
      {flood > 0 ? <Portal x={w / 2} y={h / 2} r={mix(0, Math.hypot(w, h) * 0.6, flood)} color={L.orange} /> : null}
    </AbsoluteFill>
  );
};

const End: React.FC<S> = ({t, w, h, tall}) => {
  const size = tall ? 560 : 430, u = size / 88, y = tall ? h * 0.38 : h * 0.33, x = w / 2;
  const fold = part(t, Q.flood + 0.42, Q.logo + 0.12, Easing.bezier(0.6, 0, 0.1, 1));
  const slide = part(t, Q.logo - 0.12, Q.logo + 0.5, Easing.bezier(0.3, 0, 0.1, 1)), glow = part(t, Q.logo, Q.logo + 1);
  const breathe = 1 + 0.02 * Math.sin((t - Q.logo) * 1.6), hold = 1 + 0.009 * Math.max(0, t - Q.logo - 0.5);
  return (
    <AbsoluteFill>
      <Ribs w={w} h={h} pitch={tall ? 90 : 104} lights={[{x: 0.5 + 0.04 * Math.sin(t * 0.8), y: 1.16, rx: mix(0.3, 0.86, glow), ry: mix(0.06, tall ? 0.36 : 0.44, glow) * breathe, p: 1.12 * glow}]} />
      <AbsoluteFill style={{transform: `scale(${hold})`}}>
      {fold < 1 ? <Portal x={mix(x, x - 9 * u, fold)} y={mix(h / 2, y, fold)} r={mix(Math.hypot(w, h) * 0.6, 34 * u, fold)} color={L.orange} /> : <Mark x={x} y={y} size={size * (1 + 0.04 * bump(t, Q.logo + 0.3, 0.4))} slide={slide} away={w * 0.6} back={L.night} glow={0.62 * glow * breathe} />}
      <Name t={t} at={Q.word} x={w / 2} y={tall ? h * 0.575 : h * 0.625} size={tall ? 164 : 176} center loose={tall ? 0.06 : 0.16} />
      <Type t={t} at={Q.tag} out={99} mode="rise" ramp={['#FFB56B', '#FFE0BC', '#FFFFFF']} size={tall ? 78 : 72} weight={500} x={w / 2} y={tall ? h * 0.655 : h * 0.765} grow={0} step={0.12} lines={[['Know', 'without', 'asking.']]} />
      <div style={{position: 'absolute', left: 0, right: 0, textAlign: 'center', top: tall ? h * 0.69 : h * 0.83, fontFamily: HEAD, fontWeight: 500, fontSize: tall ? 40 : 34, letterSpacing: '-0.01em', color: '#fff', opacity: 0.78 * part(t, Q.small, Q.small + 0.6)}}>For Claude Code on Windows</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- the cut
const Cut: React.FC<S> = (s) => {
  const {t, tall} = s, [a, b, c] = Q.cuts, [x, y, z] = Q.three;
  if (t < a) return <Hook {...s} />;
  if (t < b) return <Slam {...s} at={a} back={L.orange} ink="#2B1A00" size={tall ? 330 : 340} lines={tall ? [['Done'], ['yet?']] : [['Done', 'yet?']]} />;
  if (t < c) return <Slam {...s} at={b} back={L.ink} ink={L.orange} size={tall ? 286 : 400} lines={[['Stuck?']]} />;
  if (t < Q.check) return <Slam {...s} at={c} back={L.paper} ink={L.ink} size={tall ? 300 : 340} lines={tall ? [['Still'], ['going?']] : [['Still', 'going?']]} />;
  if (t < Q.calm) return <Doubt {...s} />;
  if (t < Q.burst) return <Calm {...s} />;
  if (t < Q.wipe + 0.06) return <Reveal {...s} />;
  if (t < Q.popup) return <Tray {...s} />;
  if (t < Q.needs) return <Popup {...s} />;
  if (t < Q.phone) return <Needs {...s} />;
  if (t < x) return <Phone {...s} />;
  if (t < y) return <Slam {...s} at={x} back={L.ink} ink="#fff" size={tall ? 230 : 290} lines={tall ? [['No'], ['checking.']] : [['No', 'checking.']]} />;
  if (t < z) return <Slam {...s} at={y} back={L.paper} ink={L.ink} size={tall ? 230 : 290} lines={tall ? [['No'], ['guessing.']] : [['No', 'guessing.']]} />;
  if (t < Q.wall) return <Slam {...s} at={z} back={L.night} ink={L.orange} size={tall ? 300 : 320} glow="rgba(245,112,26,.42)" lines={tall ? [['Just'], ['glance.']] : [['Just', 'glance.']]} />;
  if (t < Q.flood + 0.42) return <Wall {...s} />;
  return <End {...s} />;
};

/** When the camera itself whips. Both edges stay inside one scene. */
const WHIPS: [number, number][] = [[Q.pan + 0.12, Q.pan + 0.6], [Q.popup + 0.02, Q.popup + 0.3], [Q.steps + 0.05, Q.steps + 0.45], [Q.usage - 0.12, Q.usage + 0.35], [Q.wall + 0.02, Q.wall + 0.3]];

export const Launch: React.FC = () => {
  const frame = useCurrentFrame();
  const {width: w, height: h, fps} = useVideoConfig();
  const t = frame / fps, tall = h > w;
  return (
    <AbsoluteFill style={{background: L.paper, overflow: 'hidden'}}>
      <Audio src={staticFile('launch.wav')} />
      <Shutter t={t} when={WHIPS} draw={(at) => <Cut t={at} w={w} h={h} tall={tall} />} />
      <Grain frame={frame} />
    </AbsoluteFill>
  );
};
