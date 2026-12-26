import React from 'react';
import {AbsoluteFill, Audio, Easing, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import T from './cues.json';
import {
  at, bump, C, Circle, Cursor, Discs, FONT, INOUT, markDiscs, mix, mixCircle, mixRect, OUT, P, part, PopupList, PopupStrip, Rect, Ring, round, Session, STRIP, Svg, tint, Words,
} from './kit';

// Each scene has a wide and a tall layout. Tall keeps what matters between y 250 and 1520, clear of the Reels overlay.
type V = [number, number];
const WIDE = {
  windows: [[560, -120], [1390, -60], [1500, 600], [780, 90], [1220, 210], [900, 380]] as V[],
  path: [[1700, 120], [1500, 60], [1180, 60], [1080, 190], [980, 320], [1440, 330], [1660, 420], [1880, 510], [1500, 640], [1330, 640]] as V[],
  enter: [1960, 420] as V,
  ask: {x: 120, y: 410, size: 150},
  logo: {x: 960, y: 420, size: 600}, glance: {x: 960, y: 730, size: 150},
  bar: {y: 740, h: 340}, icon: {x: 1250, y: 910, size: 270}, clock: {x: 1450, size: 116}, count: {x: 120, y: 250, size: 210},
  giant: {x: 490, y: 540, r: 600}, every: {x: 120, y: 420, size: 116}, popup: {x: 960, y: 80, scale: 2.2, list: 480, glide: -240},
  sun: {x: 500, y: 520, r: 350}, person: [0, 0] as V, below: 1200, laptop: {x: 930, y: 150, w: 1200, h: 800, r: 34}, foot: 170, needs: 90, tray: 430,
  dive: {x: 1930, y: 390, s: 2}, usage: {x: 120, y: 130, size: 124}, card: {x: 137, y: 520, scale: 4.2, tail: 43, whole: false},
  end: {x: 960, y: 350, size: 460}, name: {x: 960, y: 600, size: 168}, tag: {x: 960, y: 830, size: 74},
};
const TALL: typeof WIDE = {
  windows: [[-330, 670], [640, 620], [520, 1510], [-210, 870], [470, 870], [130, 1120]],
  path: [[800, 730], [620, 670], [260, 750], [190, 930], [120, 1110], [560, 970], [800, 1030], [1040, 1090], [900, 1350], [560, 1380]],
  enter: [1130, 1100],
  ask: {x: 80, y: 240, size: 150},
  logo: {x: 540, y: 780, size: 760}, glance: {x: 540, y: 1180, size: 150},
  bar: {y: 1120, h: 340}, icon: {x: 330, y: 1290, size: 290}, clock: {x: 560, size: 130}, count: {x: 80, y: 480, size: 205},
  giant: {x: 540, y: 230, r: 600}, every: {x: 89, y: 245, size: 132}, popup: {x: 89, y: 590, scale: 2.3, list: 452, glide: -240},
  sun: {x: 540, y: 580, r: 350}, person: [40, 60], below: 1750, laptop: {x: 110, y: 900, w: 1200, h: 640, r: 34}, foot: 150, needs: 52, tray: 420,
  dive: {x: 386, y: 1196, s: 4.5}, usage: {x: 80, y: 340, size: 140}, card: {x: 60, y: 740, scale: 2.45, tail: 224, whole: true},
  end: {x: 540, y: 660, size: 640}, name: {x: 540, y: 980, size: 160}, tag: {x: 540, y: 1200, size: 74},
};
type Scene = {t: number; L: typeof WIDE; H?: number};

// ---------------------------------------------------------------- 1. The hunt, and 2. everything folds into the logo
const TITLES = ['Podcast launch', 'Tax folder', 'Shop photos', 'Newsletter', 'Recipe app', 'Website redesign'];
const SHOWN = [-1, T.pops[3], T.pops[1], T.pops[2], T.pops[0], -1];
const RAISED = [null, T.clicks[0], null, T.clicks[1], T.clicks[2], T.clicks[3]];
const TONES = ['#303030', '#383838', '#414141', '#4B4B4B'];

/** The cursor's three curves, sampled once: a list of points per curve. */
const curves = (p: V[]) => [0, 3, 6].map((i) => Array.from({length: 401}, (_, j) => {
  const k = j / 400, m = 1 - k;
  return [0, 1].map((a) => m ** 3 * p[i][a] + 3 * m * m * k * p[i + 1][a] + 3 * m * k * k * p[i + 2][a] + k ** 3 * p[i + 3][a]) as V;
}));

const WindowPane: React.FC<{title: string; tone: number; t: number; fade: number}> = ({title, tone, t, fade}) => {
  const front = Math.max(0, tone - 2);
  return (
    <div style={{width: 680, height: 460, opacity: 1 - fade}}>
      <div style={{height: 62, background: 'rgba(0,0,0,.18)', display: 'flex', alignItems: 'center', padding: '0 24px', fontSize: 27, color: tint('#BDBDBD', C.white, front)}}>
        <span style={{flex: 1}}>{title}</span>
        <svg width={96} height={18} stroke="currentColor" strokeWidth={2} fill="none"><path d="M0 9H16M40 1H56V17H40ZM80 1L96 17M96 1L80 17" /></svg>
      </div>
      <div style={{padding: '30px 28px'}}>
        <div style={{marginLeft: 300, height: 58, borderRadius: 14, background: 'rgba(255,255,255,.10)'}} />
        {[560, 610, 480, 590, 330].map((w, i) => <div key={i} style={{width: w, height: 14, borderRadius: 7, background: 'rgba(255,255,255,.13)', marginTop: i ? 20 : 34}} />)}
        <div style={{fontSize: 26, color: tint('#A8A8A8', C.white, front), marginTop: 34}}>Working{'.'.repeat(1 + (Math.floor(t * 2.4) % 3))}</div>
      </div>
    </div>
  );
};

const Hunt: React.FC<Scene> = ({t: real, L}) => {
  const t = Math.min(real, T.freeze); // everything stops on the freeze
  const lines = React.useMemo(() => curves(L.path), [L]);
  const target = markDiscs(L.logo.x, L.logo.y, L.logo.size).big;
  const order = TITLES.map((_, i) => i).sort((a, b) => (t >= (RAISED[a] ?? 99) ? RAISED[a]! : a / 100 - 1) - (t >= (RAISED[b] ?? 99) ? RAISED[b]! : b / 100 - 1));

  // cursor: in from the edge, then along each curve, arriving as it clicks
  const legs = lines.map((_, i) => part(t, T.clicks[i] + 0.12, T.clicks[i + 1] - 0.05, Easing.bezier(0.5, 0, 0.2, 1)));
  const leg = legs[2] > 0 ? 2 : legs[1] > 0 ? 1 : 0;
  const first = part(t, 0.7, T.clicks[0] - 0.05, INOUT);
  const [cx, cy] = first < 1 ? [mix(L.enter[0], L.path[0][0], first), mix(L.enter[1], L.path[0][1], first)] : lines[leg][Math.round(legs[leg] * 400)];
  const press = Math.max(...T.clicks.map((k) => bump(t, k - 0.05, 0.2)));
  const dots: V[] = [];
  lines.forEach((line, i) => {
    let since = 0;
    for (let j = 1; j <= legs[i] * 400; j++) {
      since += Math.hypot(line[j][0] - line[j - 1][0], line[j][1] - line[j - 1][1]);
      if (since > 19) { dots.push(line[j]); since = 0; }
    }
  });
  const trail = 1 - part(real, T.collapse - 0.15, T.collapse + 0.1);

  return (
    <>
      {order.map((i, depth) => {
        const [x, y] = L.windows[i];
        const shown = part(t, SHOWN[i], SHOWN[i] + 0.35);
        const clicked = RAISED[i];
        const later = clicked === null ? 0 : T.clicks.slice(0, 4).filter((k) => k > clicked && t >= k).length;
        const tone = clicked !== null && t >= clicked ? 3 - later : i === 0 ? 0 : 1;
        const k = part(real, T.collapse + depth * 0.045, T.collapse + 0.6 + depth * 0.045, INOUT);
        const q = mixRect({x, y, w: 680, h: 460, r: 14}, round(target), k);
        const scale = (0.9 + 0.1 * shown) * (1 + 0.025 * (clicked === null ? 0 : bump(t, clicked, 0.3)));
        return (
          <div key={i} style={{...at(q), background: tint(TONES[tone], C.orange, part(k, 0.25, 0.8, Easing.linear)), overflow: 'hidden', opacity: shown, transform: `scale(${scale})`, boxShadow: `0 24px 60px rgba(0,0,0,${0.5 * (1 - k)})`}}>
            <WindowPane title={TITLES[i]} tone={tone} t={t} fade={part(k, 0, 0.35, Easing.linear)} />
          </div>
        );
      })}
      <div style={{opacity: trail}}>
        <Svg>{dots.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={2.8} fill={C.orange} />)}</Svg>
        {T.clicks.map((k, i) => { const [x, y] = L.path[Math.min(i, 3) * 3]; return <Ring key={i} x={x} y={y} age={t - k} rest={i < 4 ? 0.4 + 0.2 * i : 0} />; })}
        <Cursor x={cx} y={cy} press={press} />
      </div>
      <Words t={real} lines={[['Is it', 0.55], ['done yet?', 0.7]]} out={T.collapse - 0.1} {...L.ask} />
    </>
  );
};

// ---------------------------------------------------------------- 3. The logo becomes the tray icon
const Tray: React.FC<Scene> = ({t, L, H = 0}) => {
  const slide = part(t, T.glass - 0.45, T.glass + 0.45, Easing.bezier(0.3, 0, 0.15, 1));
  const down = part(t, T.drop, T.land, Easing.in(Easing.cubic));
  const across = part(t, T.drop, T.land, Easing.inOut(Easing.quad));
  const settle = t > T.land ? Math.sin((t - T.land) * 17) * Math.exp(-(t - T.land) * 7) : 0;
  const barUp = part(t, T.drop - 0.1, T.drop + 0.45) * (1 - part(t, T.open, T.open + 0.4, INOUT));
  const barY = mix(H + 80, L.bar.y, barUp) + Math.max(0, settle) * 10;
  const discs = markDiscs(mix(L.logo.x, L.icon.x, across), mix(L.logo.y, L.icon.y, down) + settle * 22, mix(L.logo.size, L.icon.size, part(t, T.drop, T.land, INOUT)));
  const n = T.counts.filter((k) => t >= k).length;
  const pop = Math.max(...T.counts.map((k) => bump(t, k, 0.3)));
  const small = {...discs.small, x: discs.small.x + (1 - slide) * (L.logo.x + 700), r: discs.small.r * (1 + 0.12 * pop)};
  const reach = part(t, 10.7, T.open - 0.1, INOUT);
  return (
    <>
      <div style={{position: 'absolute', left: 0, right: 0, top: barY, height: L.bar.h, background: C.bar, boxShadow: '0 -20px 60px rgba(0,0,0,.25)'}}>
        <div style={{position: 'absolute', left: L.clock.x, top: L.bar.h / 2, transform: 'translateY(-52%)', fontSize: L.clock.size, color: C.white}}>10:28</div>
        {/* below the taskbar: the laptop's own edge, seen in tall only */}
        <div style={{position: 'absolute', left: 0, right: 0, top: L.bar.h, height: 40, background: '#111'}} />
        <div style={{position: 'absolute', left: 0, right: 0, top: L.bar.h + 40, height: 56, background: '#8B8B8B'}} />
        <div style={{position: 'absolute', left: 0, right: 0, top: L.bar.h + 96, height: 900, background: C.deep}} />
      </div>
      {t < T.open + 0.05 ? (
        <Discs big={discs.big} small={small} behind={t > T.land - 0.05 ? C.bar : C.night} state={part(t, T.counts[0], T.counts[0] + 0.2)} n={n} count={1 + 0.15 * pop} showBig={t >= T.collapse + 0.85} />
      ) : null}
      <Words t={t} lines={[['Just glance.', T.glass]]} out={T.drop - 0.15} center {...L.glance} />
      <Words t={t} lines={[['3 running.', T.counts[2]]]} out={T.open - 0.2} {...L.count} />
      {t > 10.7 ? <Ring x={L.icon.x + 8} y={L.icon.y + 12} age={t - T.open} /> : null}
      {t > 10.7 ? <div style={{opacity: 1 - part(t, T.open + 0.15, T.open + 0.35)}}><Cursor x={mix(L.icon.x + 420, L.icon.x + 8, reach)} y={mix(L.icon.y - 620, L.icon.y + 12, reach)} press={bump(t, T.open - 0.05, 0.2)} /></div> : null}
    </>
  );
};

// ---------------------------------------------------------------- 4. The popup
const SESSIONS: Session[] = [
  {project: 'Website redesign', title: 'Build the new home page', time: '24 min', task: 'Moving the approved design into code.', start: 2, ticks: [T.ticks[0], T.ticks[2]],
    steps: ['Read the design notes', 'Set up the page', 'Build the header', 'Check it on a phone'], now: ['Edit header.css', 'Open the phone preview', 'Write a short summary']},
  {project: 'Podcast launch', title: 'Prepare episode one', time: '1 h 5 min', task: 'Writing show notes from the recording.', start: 3, ticks: [T.ticks[1]],
    steps: ['Transcribe the recording', 'Pick the best quotes', 'Write the show notes', 'Draft the launch post'], now: ['Read transcript.txt', 'Write a short summary']},
  {project: 'Tax folder', title: 'Sort the receipts', time: '12 min', task: 'Grouping receipts by month.', start: 1, ticks: [T.ticks[3], T.ticks[4]],
    steps: ['Read every receipt', 'Group them by month', 'Add up each month', 'Write the summary'], now: ['Read march.pdf', 'Add up March', 'Write summary.docx']},
];

const popupRect = (L: typeof WIDE): Rect => ({x: L.popup.x, y: L.popup.y, w: 392 * L.popup.scale, h: (L.popup.list + STRIP) * L.popup.scale, r: 8 * L.popup.scale});

const Every: React.FC<Scene> = ({t, L}) => {
  const icon = markDiscs(L.icon.x, L.icon.y, L.icon.size);
  const grow = part(t, T.open, T.open + 0.75, INOUT);
  const leave = part(t, T.kitchen, T.kitchen + 0.75, INOUT);
  const drift = Math.sin((t - T.open) * 0.7) * 14 * grow * (1 - leave);
  const big = mixCircle(mixCircle(icon.big, L.giant, grow), L.sun, leave);
  return (
    <>
      <Discs big={{...big, y: big.y + drift}} behind={C.night} />
      <Words t={t} lines={[['Every project.', 12.55], ['Every step.', 13.125]]} out={T.kitchen - 0.15} color={C.ink} {...L.every} />
    </>
  );
};

/** The small disc opens into the popup, and the popup later turns into the laptop. */
const PopupCard: React.FC<Scene> = ({t, L}) => {
  const grow = part(t, T.open, T.open + 0.75, INOUT);
  const leave = part(t, T.kitchen, T.kitchen + 0.75, INOUT);
  const q = mixRect(mixRect(round(markDiscs(L.icon.x, L.icon.y, L.icon.size).small), popupRect(L), grow), L.laptop, leave);
  const scroll = part(t, T.scroll, T.scroll + 1.1, INOUT) * L.popup.glide;
  const inside = part(t, T.open + 0.45, T.open + 0.8) * (1 - part(t, T.kitchen, T.kitchen + 0.3));
  return (
    <div style={{...at(q), background: tint(tint(C.green, P.bg, part(grow, 0.1, 0.6, Easing.linear)), '#111', leave), overflow: 'hidden', boxShadow: `0 26px 88px rgba(0,0,0,${0.45 * grow})`, outline: `2px solid ${tint(C.green, tint(P.edge, '#111', leave), grow)}`}}>
      <div style={{opacity: inside, transform: `scale(${L.popup.scale})`, transformOrigin: '0 0', width: 392, height: L.popup.list + STRIP, position: 'relative', overflow: 'hidden'}}>
        <div style={{transform: `translateY(${scroll}px)`}}><PopupList sessions={SESSIONS} t={t} /></div>
        <div style={{position: 'absolute', bottom: 0}}><PopupStrip fills={[1, 1]} /></div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- 5. Away from the desk
const Needs: React.FC<Scene> = ({t, L}) => {
  const rise = part(t, T.kitchen + 0.2, T.kitchen + 0.95);
  const red = t >= T.red;
  const pour = part(t, T.pour[0], T.pour[0] + 0.25) * (1 - part(t, T.pour[1], T.pour[1] + 0.2));
  const tilt = mix(9, 0, part(t, T.pour[0] - 0.35, T.pour[0], INOUT)) + mix(0, 9, part(t, T.pour[1], T.pour[1] + 0.5, INOUT));
  const look = part(t, T.red + 0.25, T.red + 0.75, INOUT); // the head lifts towards the laptop
  const dive = part(t, T.dive, T.dive + 0.8, Easing.bezier(0.6, 0, 0.3, 1));
  const lap = L.laptop;
  const discs = markDiscs(L.tray + 67, L.foot / 2, 134 * (1 + 0.22 * bump(t, T.red, 0.5)));
  const wave = part(t, T.red, T.red + 1.1);
  const wave2 = part(t, T.red + 0.45, T.red + 1.55);
  const seen = part(t, T.kitchen + 0.65, T.kitchen + 0.95);
  return (
    <AbsoluteFill style={{transformOrigin: `${L.dive.x}px ${L.dive.y}px`, transform: `scale(${L.dive.s ** dive})`}}>
      <Svg>
        <g transform={`translate(${L.person[0]} ${L.person[1]})`}>
          <g transform={`translate(0 ${(1 - rise) * L.below})`}>
            <g transform={`rotate(${-3 * (1 - look) + 5 * look} 566 440)`}>
              <path d="M470 322 C462 262 502 226 560 230 C626 234 660 282 654 344 C650 392 634 420 610 438 L500 430 Z" fill="#241C18" />
              <path d="M520 400 H606 V520 H520 Z" fill="#9A623F" />
              <path d="M470 318 C478 286 520 276 556 288 C574 316 584 330 596 338 C600 396 574 440 526 440 C488 440 468 414 468 384 L454 372 Z" fill="#B0734B" />
              <path d="M588 336 a17 20 0 1 1 2 38" fill="#B0734B" />
            </g>
            <path d="M494 482 C540 462 606 462 646 486 C722 520 748 610 754 830 H452 C446 700 446 540 494 482 Z" fill="#EDE6DA" />
          </g>
          <g transform={`translate(0 ${(1 - rise) * L.below})`}>
            <rect x={-60} y={800} width={2000} height={1100} fill="#4A433B" /><rect x={-60} y={800} width={2000} height={16} fill="#6A5F52" />
            <path d="M196 712 H300 L288 800 H208 Z" fill={C.white} /><path d="M196 728 C156 726 158 778 205 774" fill="none" stroke={C.white} strokeWidth={13} />
          </g>
          <g transform={`translate(0 ${(1 - rise) * L.below})`}>
            {[0, 1, 2].map((i) => {
              const k = ((t * 0.55 + i / 3) % 1), y = 632 - 130 * k;
              return <path key={i} d={`M${214 + 34 * i} ${y} q${10 * Math.sin(t * 3 + i)} -18 0 -36`} stroke={C.white} strokeWidth={7} strokeLinecap="round" fill="none" opacity={0.5 * Math.sin(Math.PI * k) * part(t, T.pour[0] + 0.3, T.pour[0] + 1)} />;
            })}
            <path d={`M254 556 V${mix(556, 650, part(t, T.pour[0], T.pour[0] + 0.2, Easing.linear))}`} stroke="#6B4023" strokeWidth={8 * pour} strokeLinecap="round" />
            <path d="M182 640 H314 L276 704 H220 Z" fill="#7A4A2C" /><rect x={184} y={702} width={128} height={12} rx={6} fill="#5B351E" />
          </g>
          <g transform={`translate(0 ${(1 - rise) * L.below})`}>
            <g transform={`rotate(${tilt} 507 604)`}>
              <path d="M356 612 C306 606 312 546 254 552" fill="none" stroke="#1F1F1F" strokeWidth={15} strokeLinecap="round" />
              <path d="M342 548 H452 L470 658 H326 Z" fill="#1F1F1F" /><rect x={374} y={530} width={48} height={18} rx={9} fill="#1F1F1F" />
              <path d="M456 570 C528 560 528 640 466 634" fill="none" stroke="#1F1F1F" strokeWidth={15} />
            </g>
            <path d="M622 552 C632 650 600 690 514 612" fill="none" stroke="#D6CCBC" strokeWidth={70} strokeLinecap="round" strokeLinejoin="round" />
            <circle cx={507} cy={604} r={30} fill="#B0734B" />
          </g>
        </g>
      </Svg>
      <div style={{position: 'absolute', left: lap.x - 70, top: lap.y + lap.h, width: 1300, height: 46, borderRadius: '6px 6px 30px 30px', background: '#8B8B8B', transform: `translateX(${(1 - part(t, T.kitchen + 0.45, T.kitchen + 0.95)) * 1300}px)`}} />
      {t >= T.kitchen + 0.75 ? (
        <div style={{...at(lap), background: '#111', boxShadow: '0 40px 90px rgba(0,0,0,.55)'}}>
          <div style={{position: 'absolute', inset: 26, borderRadius: 12, background: C.night, overflow: 'hidden', opacity: seen}}>
            <Words t={t} lines={[['It shows', T.red + 0.1], ['when Claude', T.red + 0.25], ['needs you.', T.red + 0.4]]} out={T.dive - 0.15} x={64} y={L.needs} size={98} />
            <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: L.foot, background: C.bar}}>
              {red ? [wave, wave2].map((k, i) => <div key={i} style={{position: 'absolute', left: discs.small.x - 36 - 95 * k, top: discs.small.y - 36 - 95 * k, width: 72 + 190 * k, height: 72 + 190 * k, borderRadius: 200, border: `6px solid ${C.red}`, boxSizing: 'border-box', opacity: k > 0 ? 0.85 * (1 - k) : 0}} />) : null}
              <Discs big={discs.big} small={discs.small} behind={C.bar} state={1} color={red ? C.red : C.green} n={red ? 1 : 3} />
              <div style={{position: 'absolute', left: L.tray + 200, top: L.foot / 2 - 43, fontSize: 62, color: C.white}}>10:42</div>
            </div>
          </div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- 6. Usage, and 7. the popup folds back into the logo
const Usage: React.FC<Scene> = ({t, L}) => {
  const {scale, tail, whole} = L.card;
  const up = part(t, T.dive + 0.75, T.dive + 1.45);
  const fold = part(t, T.fold, T.fold + 0.75, INOUT);
  const end = markDiscs(L.end.x, L.end.y, L.end.size);
  const push = 1 + 0.035 * part(t, T.dive + 0.75, T.fold, Easing.linear);
  const card: Rect = {x: L.card.x, y: L.card.y + (1 - up) * 700, w: 392 * scale, h: (tail + STRIP) * scale, r: 8 * scale};
  const q = mixRect(card, round(end.small), fold);
  const meet = part(t, T.fold + 0.35, T.logo, Easing.bezier(0.3, 0, 0.1, 1));
  const big = {...end.big, x: end.big.x - (1 - meet) * (L.end.x + end.big.r + 60)};
  const beat = 1 + 0.03 * bump(t, T.logo, 0.4);
  return (
    <>
      {t < T.fold + 0.75 ? (
        <AbsoluteFill style={{transform: `scale(${mix(push, 1, fold)})`}}>
          <div style={{...at(q), background: tint(P.bg, C.glass, part(fold, 0.2, 1, Easing.linear)), overflow: 'hidden', opacity: up, outline: whole ? `2px solid ${tint(P.edge, C.glass, fold)}` : undefined}}>
            <div style={{opacity: 1 - part(fold, 0, 0.35, Easing.linear), width: 392, height: tail + STRIP, position: 'relative', transform: `scale(${scale})`, transformOrigin: '0 0'}}>
              <div style={{position: 'absolute', bottom: STRIP - (whole ? 0 : 12), opacity: whole ? 0.5 : 1}}><PopupList sessions={SESSIONS.slice(2)} t={t} /></div>
              {whole ? null : <div style={{position: 'absolute', inset: 0, background: `linear-gradient(${C.night} 0, ${C.night}00 ${tail * 0.85}px)`}} />}
              <div style={{position: 'absolute', bottom: 0}}><PopupStrip fills={[part(t, T.bars[0], T.bars[0] + 0.9), part(t, T.bars[1], T.bars[1] + 0.9)]} /></div>
            </div>
          </div>
        </AbsoluteFill>
      ) : null}
      {t >= T.fold + 0.3 ? (
        <AbsoluteFill style={{transform: `scale(${beat})`, transformOrigin: `${L.end.x}px ${L.end.y}px`}}>
          <Discs big={big} small={t >= T.fold + 0.75 ? end.small : undefined} behind={C.night} />
        </AbsoluteFill>
      ) : null}
      <Words t={t} lines={[['And how much', T.dive + 0.95], ['you’ve used.', T.dive + 1.1]]} out={T.fold - 0.1} {...L.usage} />
      <Words t={t} lines={[['Work Glance', T.logo]]} out={99} center {...L.name} />
      <Words t={t} lines={[['Know without asking.', T.tagline]]} out={99} center color="#C9C4BC" {...L.tag} />
    </>
  );
};

export const Film: React.FC = () => {
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  const t = frame / fps;
  const L = height > width ? TALL : WIDE;
  const room = part(t, T.kitchen, T.kitchen + 0.7, Easing.linear);
  const back = t < 10 ? tint(C.deep, C.night, part(t, T.freeze, T.collapse + 0.6, Easing.linear)) : tint(C.night, C.room, t >= T.dive + 0.7 ? 0 : room);
  return (
    <AbsoluteFill style={{background: back, fontFamily: FONT, overflow: 'hidden'}}>
      <Audio src={staticFile('mix.wav')} />
      {t < T.collapse + 0.85 ? <Hunt t={t} L={L} /> : null}
      {t >= T.collapse + 0.4 && t < T.open + 0.5 ? <Tray t={t} L={L} H={height} /> : null}
      {t >= T.open + 0.05 && t < T.dive + 0.8 ? <Every t={t} L={L} /> : null}
      {t >= T.kitchen && t < T.dive + 0.8 ? <Needs t={t} L={L} /> : null}
      {t >= T.open + 0.05 && t < T.kitchen + 0.75 ? <PopupCard t={t} L={L} /> : null}
      {t >= T.dive + 0.7 ? <Usage t={t} L={L} /> : null}
    </AbsoluteFill>
  );
};
