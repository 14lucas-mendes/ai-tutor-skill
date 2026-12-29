import React from "react";
import { FONT_CODE, FONT_TEXT } from "../style";
import { mix, out, ramp } from "./motion";
import { P } from "./palette";

// The drawings of the story, in SVG. Each one is drawn around its own 0,0: pieces and the robot stand on it,
// labels and the calendar are centered on it.

const LINE = { stroke: P.ink, strokeWidth: 5, strokeLinecap: "round", strokeLinejoin: "round" } as const;

export const Block: React.FC<{ x: number; y: number; w: number; h: number; r?: number; fill: string; line?: number | null }> = ({ x, y, w, h, r = 0, fill, line = 5 }) => (
  <rect x={x} y={y} width={w} height={h} rx={r} fill={fill} {...(line ? { ...LINE, strokeWidth: line } : {})} />
);
const Dot: React.FC<{ x: number; y: number; r: number; fill: string; line?: number }> = ({ x, y, r, fill, line = 5 }) => (
  <circle cx={x} cy={y} r={r} fill={fill} {...LINE} strokeWidth={line} />
);
export const At: React.FC<{ x: number; y: number; scale?: number; turn?: number; opacity?: number; children?: React.ReactNode }> = ({ x, y, scale = 1, turn = 0, opacity = 1, children }) =>
  opacity <= 0.001 ? null : <g transform={`translate(${x} ${y}) rotate(${turn}) scale(${scale})`} opacity={opacity}>{children}</g>;

/** Width of a text in font sizes, a little over the real one: bold Geist by kind of letter, or Geist Mono. */
const widthOf = (words: string, mono = false): number =>
  mono
    ? words.length * 0.6
    : [...words].reduce((sum, c) => sum + (/[WM@%]/.test(c) ? 1.02 : /[A-ZÀ-Ý]/.test(c) ? 0.76 : /[mw]/.test(c) ? 0.92 : /[iljtfr.,:;!|' ]/.test(c) ? 0.42 : 0.64), 0);

/** One line of text, centered, as large as `size` and never wider than `room`. */
export const Words: React.FC<{ y: number; size: number; room: number; fill: string; children: string; mono?: boolean; weight?: number; opacity?: number }> = ({ y, size, room, fill, children, mono, weight = 700, opacity = 1 }) => {
  const fit = Math.min(size, room / Math.max(0.1, widthOf(children, mono)));
  return (
    <text y={y} fontFamily={mono ? FONT_CODE : FONT_TEXT} fontSize={fit} fontWeight={weight} fill={fill} opacity={opacity} textAnchor="middle" dominantBaseline="central">
      {children}
    </text>
  );
};

type Change = { from: string; to: string; p: number };
/** A text that fades from the old one to the new one. */
const Swap: React.FC<{ change: Change; y: number; size: number; room: number; fill: string }> = ({ change, ...rest }) => (
  <>
    {change.p < 1 ? <Words {...rest} opacity={1 - change.p}>{change.from}</Words> : null}
    <Words {...rest} opacity={change.p}>{change.to}</Words>
  </>
);

export const Paper: React.FC<{ change: Change }> = ({ change }) => (
  <g transform="translate(0 -66)">
    <path d="M-52 -70H52V62L39 52 26 62 13 52 0 62-13 52-26 62-39 52-52 62Z" fill={P.cream} {...LINE} />
    <path d="M-32 -46H32M-32 -28H12" fill="none" {...LINE} stroke={P.creamLine} strokeWidth={6} />
    <Swap change={change} y={14} size={40} room={90} fill={P.creamText} />
  </g>
);

export const Parcel: React.FC<{ change: Change }> = ({ change }) => (
  <>
    <Block x={-68} y={-116} w={136} h={116} r={10} fill={P.orange} />
    <Block x={-68} y={-116} w={136} h={30} r={10} fill={P.orangeSoft} />
    <Block x={-14} y={-116} w={28} h={30} fill={P.cream} line={4} />
    <Swap change={change} y={-42} size={44} room={118} fill="#2A1608" />
  </>
);

export const Value: React.FC<{ change: Change }> = ({ change }) => <Swap change={change} y={-52} size={64} room={205} fill={P.amber} />;

export const Calendar: React.FC<{ change: Change }> = ({ change }) => (
  <>
    <Block x={-120} y={-80} w={240} h={150} r={18} fill={P.cream} />
    <path d="M-120 -36V-62a18 18 0 0 1 18 -18H102a18 18 0 0 1 18 18V-36Z" fill={P.teal} {...LINE} />
    <Dot x={-70} y={-84} r={9} fill={P.metal} line={4} />
    <Dot x={70} y={-84} r={9} fill={P.metal} line={4} />
    {/* the page turns: the old month folds up, the new one folds down */}
    <g transform={`translate(0 16) scale(1 ${Math.max(0.04, Math.abs(1 - 2 * change.p))})`}>
      <Words y={0} size={34} room={215} fill={P.creamText}>{change.p < 0.5 ? change.from : change.to}</Words>
    </g>
  </>
);

/** `bare` (0 to 1) takes the pill away while the label becomes a word of the code; `size` is its text then. */
export const Label: React.FC<{ change: Change & { mono: boolean; wasMono: boolean }; color: string; bare?: number; size?: number }> = ({ change, color, bare = 0, size = 34 }) => {
  const width = (words: string, mono: boolean) => Math.min(420, Math.max(200, widthOf(words, mono) * (mono ? 34 : 32) + 64));
  const w = mix(width(change.from, change.wasMono), width(change.to, change.mono), change.p);
  const word = (text: string, mono: boolean, opacity: number) =>
    opacity <= 0 ? null : (
      <Words y={mono ? 0 : -1} size={mono ? mix(34, size, bare) : 32} room={mix(356, 900, bare)} mono={mono} weight={mono ? 400 : 700} fill={mono ? color : P.text} opacity={opacity}>
        {text}
      </Words>
    );
  return (
    <>
      <rect x={-w / 2} y={-36} width={w} height={72} rx={36} fill={P.card} stroke={color} strokeWidth={4} opacity={1 - bare} />
      {word(change.from, change.wasMono, change.p < 1 ? 1 - change.p : 0)}
      {word(change.to, change.mono, change.p)}
    </>
  );
};

const Gear: React.FC<{ x: number; y: number; r: number; teeth: number; angle: number; fill: string }> = ({ x, y, r, teeth, angle, fill }) => {
  const points: string[] = [];
  const half = Math.PI / teeth;
  for (let i = 0; i < teeth; i += 1) {
    const a = i * 2 * half;
    for (const [radius, turn] of [[r, -0.5], [r * 1.24, -0.28], [r * 1.24, 0.28], [r, 0.5]]) {
      points.push(`${(radius * Math.cos(a + turn * half)).toFixed(1)} ${(radius * Math.sin(a + turn * half)).toFixed(1)}`);
    }
  }
  return (
    <g transform={`translate(${x} ${y}) rotate(${angle})`}>
      <path d={`M${points.join("L")}Z`} fill={fill} {...LINE} />
      <Dot x={0} y={0} r={r * 0.34} fill={P.screen} />
    </g>
  );
};

export const Machine: React.FC<{ display: string; since: number; on: number; turned: number; t: number }> = ({ display, since, on, turned, t }) => {
  const breath = 1 + 0.01 * on * Math.sin(t * 14);
  const side = (x: number, inner: number) => (
    <>
      <Block x={x} y={-150} w={80} h={150} r={14} fill={P.tealDark} />
      <Block x={inner} y={-122} w={64} h={122} r={8} fill={P.sky} />
    </>
  );
  return (
    <g transform={`scale(${2 - breath} ${breath})`}>
      {side(-250, -250)}
      {side(170, 186)}
      <path d="M-120 -370V-416H-70" fill="none" {...LINE} strokeWidth={34} />
      <path d="M-120 -370V-416H-70" fill="none" {...LINE} stroke={P.metal} strokeWidth={22} />
      <path d="M110 -370V-400" fill="none" {...LINE} strokeWidth={14} />
      <Dot x={110} y={-412} r={16} fill={P.metalDark} />
      <circle cx={110} cy={-412} r={13} fill={P.amber} opacity={on} />
      <Block x={-200} y={-372} w={400} h={372} r={40} fill={P.teal} />
      <path d="M-168 -330V-60" fill="none" {...LINE} stroke={P.tealSoft} strokeWidth={8} opacity={0.6} />
      <Block x={-140} y={-336} w={280} h={110} r={18} fill={P.screen} />
      <At x={0} y={-280} scale={1 + 0.18 * (1 - ramp(since, 0, 0.35, out))}>
        <Words y={0} size={72} room={250} mono fill={P.amber}>{display}</Words>
      </At>
      <Block x={-140} y={-200} w={280} h={150} r={22} fill={P.screen} />
      <Gear x={-42} y={-122} r={46} teeth={9} angle={turned * 90} fill={P.orange} />
      <Gear x={47} y={-106} r={34} teeth={7} angle={12 - (turned * 90 * 9) / 7} fill={P.cream} />
    </g>
  );
};

const Limb: React.FC<{ d: string; fill: string }> = ({ d, fill }) => (
  <>
    <path d={d} fill="none" {...LINE} strokeWidth={34} />
    <path d={d} fill="none" {...LINE} stroke={fill} strokeWidth={24} />
  </>
);

/** Moods and gestures go from 0 to 1 and mix; `stride` (-1 to 1) moves the legs. */
export const Robot: React.FC<{ tired: number; idea: number; happy: number; reach: number; stride: number; blink: boolean; t: number }> = ({ tired, idea, happy, reach, stride, blink, t }) => {
  const up = Math.max(idea, happy);
  const wave = happy * 14 * Math.sin(t * 6);
  let hand: [number, number] = [mix(112, 150, up) + wave, mix(-96, -304, up)];
  hand = [mix(hand[0], 240, reach), mix(hand[1], -240, reach)];
  const leg = (x: number, q: number) => (
    <>
      <Limb d={`M${x} -70Q${x} -40 ${x + 22 * q} ${-14 - Math.max(0, q) * 14}`} fill={P.metal} />
      <Block x={x - 30 + 22 * q} y={-22 - Math.max(0, q) * 14} w={60} h={24} r={12} fill={P.orangeDark} />
    </>
  );
  const height = mix(mix(34, 13, tired), 44, idea) * (blink ? 0.1 : 1);
  const eye = (x: number) => (
    <React.Fragment key={x}>
      <rect x={x - 15} y={-268 - height / 2} width={30} height={height} rx={Math.min(15, height / 2)} fill={P.cyan} opacity={1 - happy} />
      <path d={`M${x - 17} -262q17 -24 34 0`} fill="none" stroke={P.cyan} strokeWidth={9} strokeLinecap="round" opacity={happy} />
    </React.Fragment>
  );
  return (
    <>
      <g opacity={idea} transform={`translate(4 ${-478 + 14 * (1 - idea)})`}>
        <circle r={70} fill={P.amber} opacity={0.14} />
        <path d="M0 -44a40 40 0 0 1 24 72c-6 5-8 9-8 14h-32c0-5-2-9-8-14a40 40 0 0 1 24 -72Z" fill={P.amber} {...LINE} />
        <path d="M-12 54H12M-8 66H8" fill="none" {...LINE} stroke={P.cream} strokeWidth={7} />
      </g>
      {leg(-34, stride)}
      {leg(34, -stride)}
      <Limb d="M-68 -160Q-108 -150 -112 -96" fill={P.orange} />
      <Limb d={`M68 -160Q108 -150 ${hand[0]} ${hand[1]}`} fill={P.orange} />
      <Block x={-76} y={-190} w={152} h={130} r={32} fill={P.orange} />
      <Block x={-40} y={-150} w={80} h={54} r={14} fill={P.cream} />
      <Dot x={-14} y={-123} r={8} fill={P.teal} line={3} />
      <Dot x={14} y={-123} r={8} fill={P.amber} line={3} />
      <path d="M0 -336V-366" fill="none" {...LINE} />
      <Dot x={0} y={-378} r={15} fill={P.metal} />
      <circle cx={0} cy={-378} r={12} fill={P.amber} opacity={up} />
      <Block x={-108} y={-338} w={216} h={146} r={46} fill={P.orange} />
      <Block x={-84} y={-314} w={168} h={98} r={32} fill={P.screen} line={4} />
      <g transform={`translate(${12 * (1 - happy)} 0)`}>{[-36, 36].map(eye)}</g>
      <Dot x={-112} y={-96} r={19} fill={P.cream} />
      <Dot x={hand[0]} y={hand[1]} r={19} fill={P.cream} />
    </>
  );
};

/** What each place has besides its pieces, from its own left edge. */
export const Scenery: React.FC<{ place: string; t: number }> = ({ place, t }) => {
  if (place === "desk") {
    return (
      <g transform="translate(1330 840)">
        <Block x={-330} y={-182} w={34} h={182} r={6} fill={P.woodDark} />
        <Block x={296} y={-182} w={34} h={182} r={6} fill={P.woodDark} />
        <Block x={-370} y={-214} w={740} h={34} r={14} fill={P.orangeDark} />
      </g>
    );
  }
  if (place === "factory") {
    const marks = [];
    for (let x = 360 + ((t * 70) % 60); x < 1545; x += 60) marks.push(`M${x.toFixed(1)} 706l-12 34`);
    return (
      <>
        {[400, 680, 1240, 1490].map((x) => <Block key={x} x={x - 14} y={746} w={28} h={96} r={6} fill={P.belt} />)}
        <Block x={330} y={700} w={1230} h={46} r={23} fill={P.metalDark} />
        <path d={marks.join("")} fill="none" stroke={P.belt} strokeWidth={6} strokeLinecap="round" />
      </>
    );
  }
  if (place === "open") {
    return <>{[700, 1130, 1560].map((x) => <Block key={x} x={x - 170} y={800} w={340} h={42} r={14} fill={P.metalDark} />)}</>;
  }
  if (place === "board") {
    return (
      <>
        <Block x={700} y={790} w={26} h={52} fill={P.belt} />
        <Block x={1654} y={790} w={26} h={52} fill={P.belt} />
        <Block x={550} y={226} w={1280} h={568} r={26} fill={P.orangeDark} />
        <Block x={570} y={246} w={1240} h={528} r={14} fill={P.card} />
      </>
    );
  }
  return null;
};
