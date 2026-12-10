import React from "react";
import { AbsoluteFill, Img, Sequence, interpolate, staticFile, useVideoConfig } from "remotion";
import { Big, BlurIn, C, Dashed, Icon, Lead, MONO, Paper, Pill, SANS, SERIF, Scene, Star, prog, typed, useTime } from "./parts";

const center: React.CSSProperties = { position: "absolute", left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center", textAlign: "center" };

/** 1. The hook: studying with AI is easy; learning for real is not. */
const Hook: React.FC = () => {
  const t = useTime();
  const first = 1 - prog(t, 2.0, 0.3);
  return (
    <>
      <Star x={150} y={130} size={260} at={0.0} rot={15} />
      <Star x={1790} y={960} size={200} at={0.2} rot={-10} />
      <div style={{ ...center, top: 360, opacity: first, filter: `blur(${(1 - first) * 10}px)` }}>
        <Lead text="estudar com IA é" at={0.15} />
        <Big text="FÁCIL." at={0.6} size={180} />
      </div>
      <div style={{ ...center, top: 360 }}>
        <Lead text="aprender de verdade," at={2.3} />
        <Big text="NÃO." at={2.8} size={180} color={C.purple} />
      </div>
    </>
  );
};

/** 2. The problem: you read, you think you got it, you forget. */
const Forget: React.FC = () => {
  const t = useTime();
  const days = Math.min(3, Math.floor(interpolate(t, [2.2, 3.0], [0, 3.99], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })));
  return (
    <>
      <div style={{ position: "absolute", left: 220, top: 330, display: "flex", flexDirection: "column", gap: 24 }}>
        <Lead text="você lê a explicação…" at={0.1} size={58} color={C.muted} />
        <Lead text="acha que entendeu…" at={0.8} size={58} color={C.muted} />
        <Lead text="e esquece em" at={1.6} size={72} />
      </div>
      <BlurIn at={2.1} style={{ position: "absolute", left: 1100, top: 250, fontFamily: SANS, fontWeight: 900, fontSize: 400, lineHeight: 1, color: C.orange, textShadow: `0 0 60px ${C.orange}55`, letterSpacing: "-0.05em" }}>
        {days}
      </BlurIn>
      <BlurIn at={2.4} style={{ position: "absolute", left: 1370, top: 560, fontFamily: SANS, fontWeight: 900, fontSize: 96, color: C.ink, letterSpacing: "-0.03em" }}>DIAS</BlurIn>
    </>
  );
};

/** 3. The ask: one command and a sentence in plain words. */
const Ask: React.FC = () => {
  const t = useTime();
  const prompt = "Quero aprender Python do zero. Tenho 3 horas por semana.";
  return (
    <>
      <div style={{ ...center, top: 90, flexDirection: "row", justifyContent: "center", gap: 22, alignItems: "baseline" }}>
        <Lead text="chame o tutor e diga o que" at={0.1} size={58} />
        <Big text="QUER" at={0.5} size={110} />
      </div>
      <Pill text="/ai-tutor" at={0.9} size={46} style={{ left: 470, top: 330 }} />
      <Dashed d="M0 0 C -40 40 -10 90 40 110" at={1.2} w={60} h={120} style={{ left: 500, top: 410 }} />
      <BlurIn at={1.3} dy={24} style={{ position: "absolute", left: 470, top: 530, width: 980, background: C.card, borderRadius: 26, padding: "36px 40px 22px", boxShadow: "0 40px 70px rgba(0,0,0,0.30)" }}>
        <div style={{ fontFamily: SANS, fontSize: 40, color: C.cardText, minHeight: 104, lineHeight: 1.3 }}>
          {typed(prompt, t, 1.7, 3.6)}
          <span style={{ opacity: Math.floor(t * 2) % 2 === 0 ? 1 : 0, color: C.violet }}>▍</span>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 18, color: "#8A8A93", fontFamily: SANS, fontSize: 22 }}>
          <span>+</span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 14 }}>
            Claude · Codex · Cursor · OpenCode
            <span style={{ width: 40, height: 40, borderRadius: 10, background: "#E4E4E7", display: "inline-flex", alignItems: "center", justifyContent: "center", color: C.card, fontWeight: 900 }}>↑</span>
          </span>
        </div>
      </BlurIn>
      <Star x={1760} y={150} size={170} at={0.3} rot={20} />
    </>
  );
};

/** 4. What the tutor builds, pill by pill. */
const Builds: React.FC = () => (
  <>
    <div style={{ ...center, top: 110 }}>
      <Lead text="e ele monta o seu" at={0.1} />
    </div>
    <Pill text="plano de estudos" icon="map" at={0.5} size={50} style={{ left: 560, top: 280 }} />
    <Pill text="aula do zero" icon="book" at={1.0} size={50} style={{ left: 760, top: 420 }} />
    <Pill text="prática guiada" icon="code" at={1.5} size={50} style={{ left: 600, top: 560 }} />
    <Pill text="revisão no tempo certo" icon="clock" at={2.0} size={50} style={{ left: 700, top: 700 }} />
    <div style={{ ...center, top: 880, flexDirection: "row", justifyContent: "center", gap: 20, alignItems: "baseline" }}>
      <Lead text="tudo salvo em" at={2.7} size={52} color={C.muted} />
      <Big text="ARQUIVOS SEUS" at={3.0} size={72} />
    </div>
  </>
);

/** 5. Progress needs evidence: three nodes with labels. */
const Evidence: React.FC = () => {
  const nodes = [
    { x: 520, label: "explicar com", label2: "suas palavras", icon: "chat" as const, at: 1.1 },
    { x: 960, label: "resolver", label2: "sozinho", icon: "check" as const, at: 1.6 },
    { x: 1400, label: "aplicar em", label2: "outro contexto", icon: "target" as const, at: 2.1 },
  ];
  return (
    <>
      <div style={{ ...center, top: 90 }}>
        <Lead text="o progresso só sobe com" at={0.1} />
        <Big text="EVIDÊNCIA" at={0.45} size={150} color={C.purple} />
      </div>
      {nodes.map((n) => (
        <BlurIn key={n.x} at={n.at} style={{ position: "absolute", left: n.x - 170, top: 520, width: 340, display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div style={{ width: 150, height: 150, borderRadius: 40, background: C.card, display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 30px 50px rgba(0,0,0,0.28)", transform: "rotate(-4deg)" }}>
            <Icon name={n.icon} size={74} color="#fff" width={1.8} />
          </div>
          <div style={{ marginTop: 30, fontFamily: SERIF, fontStyle: "italic", fontSize: 40, color: C.muted, lineHeight: 1.1 }}>{n.label}</div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 46, color: C.ink, letterSpacing: "-0.02em" }}>{n.label2}</div>
        </BlurIn>
      ))}
      <div style={{ ...center, top: 960 }}>
        <Lead text="só ler a teoria não conta." at={3.1} size={44} color={C.muted} />
      </div>
    </>
  );
};

/** 6. Spaced review: a ring counts the days. */
const Review: React.FC = () => {
  const t = useTime();
  const steps = [1, 3, 7, 16, 35, 60];
  const index = Math.max(0, Math.min(steps.length - 1, Math.floor((t - 0.9) / 0.55)));
  const shown = t < 0.9 ? 1 : steps[index];
  const fill = prog(t, 0.6, 3.6);
  const r = 190;
  const len = 2 * Math.PI * r;
  return (
    <>
      <div style={{ position: "absolute", left: 200, top: 360, display: "flex", flexDirection: "column", gap: 6 }}>
        <Lead text="revisa antes de você" at={0.1} />
        <Big text="ESQUECER" at={0.4} size={150} />
        <BlurIn at={1.0} style={{ marginTop: 26, fontFamily: SANS, fontSize: 36, color: C.muted, letterSpacing: "0.02em" }}>
          {steps.map((s, i) => (
            <span key={s} style={{ color: i <= index && t >= 0.9 ? C.ink : C.muted, fontWeight: i === index ? 800 : 400 }}>
              {s}
              {i < steps.length - 1 ? "  →  " : "  dias"}
            </span>
          ))}
        </BlurIn>
      </div>
      <BlurIn at={0.2} style={{ position: "absolute", left: 1220, top: 260, width: 520, height: 520 }}>
        <svg width={520} height={520} viewBox="0 0 520 520">
          <circle cx={260} cy={260} r={r} stroke="rgba(18,18,20,0.10)" strokeWidth={26} fill="none" />
          <circle cx={260} cy={260} r={r} stroke={C.orange} strokeWidth={26} fill="none" strokeLinecap="round" strokeDasharray={`${len * fill} ${len}`} transform="rotate(-90 260 260)" style={{ filter: `drop-shadow(0 0 18px ${C.orange}88)` }} />
        </svg>
        <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
          <div style={{ fontFamily: SANS, fontWeight: 900, fontSize: 170, color: C.ink, lineHeight: 1, letterSpacing: "-0.05em" }}>{shown}</div>
          <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 44, color: C.muted }}>{shown === 1 ? "dia depois" : "dias depois"}</div>
        </div>
      </BlurIn>
    </>
  );
};

/** 7. Video lessons made on your own computer. */
const Studio: React.FC = () => {
  const t = useTime();
  const tilt = interpolate(t, [0.6, 6], [8, 3], { extrapolateRight: "clamp" });
  return (
    <>
      <div style={{ position: "absolute", left: 130, top: 90, display: "flex", flexDirection: "column" }}>
        <Lead text="e transforma a teoria em" at={0.1} />
        <Big text="VIDEOAULA" at={0.4} size={130} />
      </div>
      <BlurIn at={0.7} dy={30} style={{ position: "absolute", left: 130, top: 380, perspective: 1600 }}>
        <div style={{ width: 1040, borderRadius: 22, overflow: "hidden", boxShadow: "0 50px 90px rgba(0,0,0,0.35)", transform: `rotateY(${tilt}deg)`, border: "1px solid rgba(0,0,0,0.25)" }}>
          <Img src={staticFile("aula.png")} style={{ width: 1040, display: "block" }} />
        </div>
      </BlurIn>
      <Pill text="gerada no seu PC" icon="cpu" at={1.6} size={40} style={{ left: 1290, top: 470 }} />
      <Pill text="sem NotebookLM" icon="ban" at={2.1} size={40} style={{ left: 1330, top: 600 }} />
      <Pill text="sem assinatura" icon="wallet" at={2.6} size={40} style={{ left: 1290, top: 730 }} />
      <Star x={1800} y={120} size={160} at={0.4} rot={30} />
    </>
  );
};

/** 8. It picks up where you stopped. */
const Resume: React.FC = () => (
  <>
    <Star x={160} y={940} size={220} at={0.1} rot={-25} />
    <div style={{ ...center, top: 300 }}>
      <Lead text="volta amanhã e ele retoma de onde você" at={0.1} />
      <Big text="PAROU." at={0.6} size={200} />
    </div>
    <Pill text="continuar: classes, parte 2" icon="play" at={1.5} size={42} style={{ left: 640, top: 720 }} />
  </>
);

/** 9. Install in one line. */
const Install: React.FC = () => {
  const t = useTime();
  const cmd = "npx skills add 14lucas-mendes/ai-tutor-skill -g";
  return (
    <>
      <div style={{ ...center, top: 120 }}>
        <Lead text="instale com" at={0.1} />
        <Big text="UMA LINHA" at={0.4} size={150} />
      </div>
      <BlurIn at={0.9} style={{ position: "absolute", left: 260, top: 520, width: 1400, background: C.card, borderRadius: 26, boxShadow: "0 40px 70px rgba(0,0,0,0.30)", overflow: "hidden" }}>
        <div style={{ display: "flex", gap: 10, padding: "18px 24px", borderBottom: "1px solid rgba(255,255,255,0.08)" }}>
          {["#ff5f57", "#febc2e", "#28c840"].map((c) => <span key={c} style={{ width: 14, height: 14, borderRadius: 7, background: c }} />)}
        </div>
        <div style={{ padding: "34px 40px 40px", fontFamily: MONO, fontSize: 44, color: C.cardText }}>
          <span style={{ color: "#9ece6a" }}>$ </span>
          {typed(cmd, t, 1.3, 3.0)}
          <span style={{ opacity: Math.floor(t * 2) % 2 === 0 ? 1 : 0, color: C.violet }}>▍</span>
        </div>
      </BlurIn>
      <div style={{ ...center, top: 800 }}>
        <BlurIn at={3.1} style={{ fontFamily: SANS, fontSize: 38, color: C.muted, letterSpacing: "0.04em" }}>Claude Code · Codex · Cursor · OpenCode</BlurIn>
      </div>
    </>
  );
};

/** 10. The end card stays on screen. */
const End: React.FC = () => (
  <>
    <Star x={170} y={150} size={240} at={0.0} rot={10} />
    <Star x={1760} y={930} size={260} at={0.15} rot={-20} />
    <div style={{ ...center, top: 310 }}>
      <Big text="AI Tutor" at={0.2} size={210} />
      <Lead text="aprenda de verdade, no seu ritmo." at={0.9} size={60} color={C.muted} />
    </div>
    <div style={{ ...center, top: 740 }}>
      <BlurIn at={1.5}>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 16, background: C.purple, color: "#fff", fontFamily: SANS, fontWeight: 700, fontSize: 40, padding: "16px 34px", borderRadius: 999, boxShadow: `0 20px 50px ${C.purple}55` }}>
          github.com/14lucas-mendes/ai-tutor-skill
        </div>
      </BlurIn>
    </div>
  </>
);

export const SCENES: [React.FC, number][] = [
  [Hook, 4.6],
  [Forget, 4.6],
  [Ask, 5.0],
  [Builds, 4.8],
  [Evidence, 5.2],
  [Review, 5.0],
  [Studio, 5.4],
  [Resume, 3.8],
  [Install, 5.2],
  [End, 4.5],
];
export const TOTAL_SECONDS = SCENES.reduce((sum, [, d]) => sum + d, 0);

export const Trailer: React.FC = () => {
  const { fps } = useVideoConfig();
  let start = 0;
  return (
    <AbsoluteFill>
      <Paper />
      {SCENES.map(([Body, dur], i) => {
        const from = Math.round(start * fps);
        start += dur;
        const last = i === SCENES.length - 1;
        return (
          <Sequence key={i} from={from} durationInFrames={Math.round(dur * fps)}>
            {last ? <Body /> : <Scene dur={dur}><Body /></Scene>}
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
