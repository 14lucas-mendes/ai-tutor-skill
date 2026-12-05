import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import {
  C, Code, Cuboid, FONT, IsoFloor, P, Reveal, Title, cueTime, itemTimes, text, useEnter, useSceneTime,
  type Faces, type Fields, type SceneComponentProps, type TimedStep,
} from "../style";

// Fixed places (world px): the class at the back left, objects in up to three slots.
const CLASS_BOX = { x: 40, y: 150, w: 150, d: 150, h: 120 };
const OBJECT_BOX = { w: 90, d: 90, h: 70 };
const SLOTS = [{ x: 270, y: 40 }, { x: 270, y: 270 }, { x: 40, y: 380 }];
const FROM = { x: 70, y: 180 }; // objects start inside the class
const HOP_SECONDS = 1.2;
const PRESS_SECONDS = 0.45;
const DROP_HEIGHT = 260;
// Upright cards (layout px), placed so none covers a block; `anchor` is the block corner the line goes to.
const CLASS_CARD = { x: 820, y: 140 };
const SLOT_CARDS = [{ x: 1050, y: 300 }, { x: 1000, y: 480 }, { x: 430, y: 600 }];
const CARD_W = 210;

const CLASS_FACES: Faces = { top: "#3a2f63", left: "#2b2448", right: "#211c38", edge: C.purple };
const OBJECT_FACES: Faces[] = [
  { top: "#2f5a5c", left: "#22403f", right: "#1a3131", edge: C.teal },
  { top: "#5f4a2a", left: "#46371f", right: "#352a18", edge: C.amber },
  { top: "#2c3d63", left: "#223050", right: "#1a2540", edge: C.blue },
];

type Block = { id: string; name: string; role: string; fields: string[]; values: [string, string][] };

const blocksOf = (value: unknown): Block[] =>
  (Array.isArray(value) ? (value as Fields[]) : []).map((block) => ({
    id: text(block.id),
    name: text(block.name),
    role: text(block.role),
    fields: Array.isArray(block.fields) ? block.fields.map((field) => text(field)) : [],
    values: Array.isArray(block.values) ? (block.values as unknown[][]).map((pair) => [text(pair[0]), text(pair[1])] as [string, string]) : [],
  }));

/** Scene second when each block is first shown: its cue, else 0.8 s after the block listed before it. */
const showTimes = (steps: TimedStep[]): Map<string, number> => {
  const times = new Map<string, number>();
  steps.forEach((step) => {
    const items = Array.isArray(step.step.show) ? step.step.show : [];
    const at = itemTimes(step, items, 0.8);
    items.forEach((item, index) => {
      const id = typeof item === "string" ? item : text((item as Fields).id);
      if (!times.has(id)) times.set(id, at[index]);
    });
  });
  return times;
};

const valueColor = (value: string) => (/^["']/.test(value) ? C.green : /^-?\d/.test(value) ? C.amber : C.text);
const fit = (label: string, room: number, size: number) => (label.length * 0.6 * size > room ? `${label.slice(0, Math.floor(room / (0.6 * size)) - 1)}…` : label);

/** A card standing upright, facing the viewer, joined to its block by a dashed line. */
const UprightCard: React.FC<{
  at: number; x: number; y: number; anchor: [number, number]; color: string; tag: string; name: string;
  rows: [string, string | null][]; lit: Set<string>;
}> = ({ at, x, y, anchor, color, tag, name, rows, lit }) => {
  const p = useEnter(at);
  const height = 48 + rows.length * 26;
  const top = Math.min(y, 712 - height);
  const from: [number, number] = anchor[0] < x ? [x, top + height / 2] : anchor[1] < top ? [x + CARD_W / 2, top] : [x, top + height / 2];
  return (
    <>
      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0, opacity: p, overflow: "visible" }}>
        <line x1={from[0]} y1={from[1]} x2={anchor[0]} y2={anchor[1]} stroke={color} strokeWidth={1.5} strokeDasharray="3 4" />
        <circle cx={anchor[0]} cy={anchor[1]} r={4} fill={color} />
      </svg>
      <Reveal at={at} dy={16} style={{
        position: "absolute", left: x, top, width: CARD_W, padding: "12px 14px", borderRadius: 12, boxSizing: "border-box",
        background: "linear-gradient(180deg, rgba(38,40,47,0.96), rgba(26,28,33,0.96))", border: `1px solid ${color}77`,
        boxShadow: `0 20px 40px rgba(0,0,0,0.5), 0 0 24px ${color}22`,
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 6 }}>
          <span style={{ fontFamily: FONT, fontSize: 19, fontWeight: 600, color: C.text }}>{name}</span>
          <span style={{ fontFamily: FONT, fontSize: 14, letterSpacing: "0.12em", color }}>{tag}</span>
        </div>
        {rows.map(([field, value]) => (
          <div key={field} style={{
            display: "flex", justifyContent: "space-between", alignItems: "center", height: 24, marginBottom: 2, padding: "0 6px", borderRadius: 5,
            fontFamily: FONT, fontSize: 14, background: lit.has(field) ? "rgba(122,162,247,0.28)" : "transparent",
            outline: lit.has(field) ? `1px solid ${C.blue}` : "none",
          }}>
            <span style={{ color: C.muted }}>{field}</span>
            {value === null ? <span style={{ width: 70, borderBottom: `1px dashed ${C.faint}` }} /> : <span style={{ color: valueColor(value) }}>{value}</span>}
          </div>
        ))}
      </Reveal>
    </>
  );
};

/**
 * A class drawn as a box at the back; each object hops out of it to its slot while the class "stamps"
 * (squashes 14%). Every block has an upright card with its fields; `highlight` lights a field; `chips`
 * stack in the left column.
 */
export const BoardScene: React.FC<SceneComponentProps> = ({ scene, theme }) => {
  const now = useSceneTime();
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const blocks = blocksOf(scene.scene.blocks);
  const model = blocks.find((block) => block.role === "class");
  const objects = blocks.filter((block) => block.role === "object").slice(0, SLOTS.length);
  const times = showTimes(scene.steps);
  const classAt = model && times.has(model.id) ? times.get(model.id)! : Infinity;

  const drop = classAt === Infinity ? 0 : spring({ frame: frame - Math.round(classAt * fps), fps, config: { damping: 11, mass: 0.7 } });
  const pulse = (at: number) =>
    interpolate(now, [at, at + PRESS_SECONDS / 2, at + PRESS_SECONDS], [0, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const press = objects.reduce((sum, block) => sum + (times.has(block.id) ? pulse(times.get(block.id)!) : 0), 0);
  const classH = CLASS_BOX.h * (1 - 0.14 * Math.min(1, press));

  const placed = objects.map((block, index) => {
    const at = times.get(block.id);
    const slot = SLOTS[index];
    const linear = at === undefined ? 0 : Math.min(1, Math.max(0, (now - at) / HOP_SECONDS));
    const e = 0.5 - 0.5 * Math.cos(Math.PI * linear);
    return {
      block, index, at, slot, e, faces: OBJECT_FACES[index],
      x: FROM.x + (slot.x - FROM.x) * e, y: FROM.y + (slot.y - FROM.y) * e, z: Math.sin(Math.PI * e) * 70,
      visible: at !== undefined && now >= at,
    };
  });

  // Fields lit by `highlight`, from their cue on.
  const lit = new Map<string, Set<string>>();
  scene.steps.forEach((step) => {
    const highlight = step.step.highlight as Fields | undefined;
    if (highlight && now >= cueTime(step, highlight)) {
      const id = text(highlight.id);
      lit.set(id, new Set([...(lit.get(id) ?? []), text(highlight.field)]));
    }
  });

  const chips: { label: string; text: string; code: string; at: number }[] = [];
  scene.steps.forEach((step) => {
    const list = Array.isArray(step.step.chips) ? (step.step.chips as Fields[]) : [];
    const at = itemTimes(step, list, 0.6);
    list.forEach((chip, k) => {
      chips.push({ label: text(chip.label), text: text(chip.text), code: text(chip.code), at: at[k] });
    });
  });
  const chipColors = [theme.accent, C.teal, C.blue, C.amber, C.green];
  const center = (x: number, y: number) => P(x + CLASS_BOX.w / 2, y + CLASS_BOX.d / 2);
  const [mx, my] = center(CLASS_BOX.x, CLASS_BOX.y);
  const floor = useEnter(0.2);
  // Draw from back to front.
  const order = [...placed].sort((a, b) => a.slot.x + a.slot.y - (b.slot.x + b.slot.y));

  return (
    <>
      <Title text={text(scene.scene.title)} at={0.1} size={36} />
      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
        <defs>
          <radialGradient id="board-shadow"><stop offset="0%" stopColor="rgba(0,0,0,0.55)" /><stop offset="100%" stopColor="rgba(0,0,0,0)" /></radialGradient>
        </defs>
        <IsoFloor size={440} opacity={floor} />
        {placed.filter((o) => o.visible).map((o) => {
          const [sx, sy] = P(o.slot.x + OBJECT_BOX.w / 2, o.slot.y + OBJECT_BOX.d / 2);
          const length = 300;
          return (
            <path key={`trail-${o.block.id}`} d={`M ${mx} ${my} Q ${(mx + sx) / 2} ${Math.min(my, sy) - 10} ${sx} ${sy}`}
                  stroke={o.faces.edge} strokeWidth={2} fill="none" strokeDasharray={`6 7`} opacity={0.7}
                  strokeDashoffset={length * (1 - o.e)} />
          );
        })}
        {drop > 0 ? <ellipse cx={mx} cy={my + 6} rx={150} ry={80} fill="url(#board-shadow)" opacity={Math.min(1, drop)} /> : null}
        {model && drop > 0 ? (
          <Cuboid x={CLASS_BOX.x} y={CLASS_BOX.y} z={(1 - drop) * DROP_HEIGHT} w={CLASS_BOX.w} d={CLASS_BOX.d} h={classH}
            faces={CLASS_FACES} opacity={Math.min(1, drop * 1.5)} dashed
            leftFace={<>
              <text x={14} y={28} fontFamily={FONT} fontSize={14} letterSpacing={2} fill={C.purple}>CLASSE</text>
              <text x={14} y={66} fontFamily={FONT} fontSize={Math.max(14, Math.min(26, 128 / (model.name.length * 0.6)))} fontWeight={600} fill={C.text}>{model.name}</text>
            </>}
            rightFace={<>
              {model.fields.slice(0, 3).map((field, index) => (
                <g key={field}>
                  <text x={14} y={30 + index * 28} fontFamily={FONT} fontSize={14} fill={C.muted}>{fit(field, 122, 14)}</text>
                  <line x1={14} y1={36 + index * 28} x2={136} y2={36 + index * 28} stroke={C.faint} strokeDasharray="3 3" />
                </g>
              ))}
              {model.fields.length > 3 ? <text x={14} y={114} fontFamily={FONT} fontSize={14} fill={C.muted}>…</text> : null}
            </>}
          />
        ) : null}
        {order.filter((o) => o.visible).map((o) => {
          const [sx, sy] = P(o.x + OBJECT_BOX.w / 2, o.y + OBJECT_BOX.d / 2);
          return (
            <g key={o.block.id}>
              <ellipse cx={sx} cy={sy + 4} rx={80} ry={44} fill="url(#board-shadow)" opacity={o.e} />
              <Cuboid x={o.x} y={o.y} z={o.z} w={OBJECT_BOX.w} d={OBJECT_BOX.d} h={OBJECT_BOX.h} faces={o.faces} opacity={Math.min(1, o.e * 4 + 0.2)}
                leftFace={<>
                  <text x={10} y={24} fontFamily={FONT} fontSize={14} letterSpacing={1} fill={o.faces.edge}>OBJETO</text>
                  <text x={10} y={52} fontFamily={FONT} fontSize={Math.max(14, Math.min(20, 76 / (o.block.name.length * 0.6)))} fontWeight={600} fill={C.text}>{fit(o.block.name, 78, 14)}</text>
                </>}
              />
            </g>
          );
        })}
      </svg>

      {model && classAt !== Infinity ? (
        <UprightCard at={classAt + 0.8} x={CLASS_CARD.x} y={CLASS_CARD.y} anchor={P(CLASS_BOX.x + CLASS_BOX.w, CLASS_BOX.y, CLASS_BOX.h)}
          color={C.purple} tag="CLASSE" name={model.name} rows={model.fields.map((field) => [field, null])} lit={lit.get(model.id) ?? new Set()} />
      ) : null}
      {placed.filter((o) => o.at !== undefined).map((o) => {
        const anchor = o.index === 2
          ? P(o.slot.x + OBJECT_BOX.w, o.slot.y + OBJECT_BOX.d, 0)
          : P(o.slot.x + OBJECT_BOX.w, o.slot.y, OBJECT_BOX.h / 2);
        return (
          <UprightCard key={o.block.id} at={(o.at as number) + HOP_SECONDS} x={SLOT_CARDS[o.index].x} y={SLOT_CARDS[o.index].y} anchor={anchor}
            color={o.faces.edge} tag="OBJETO" name={o.block.name} rows={o.block.values} lit={lit.get(o.block.id) ?? new Set()} />
        );
      })}

      <div style={{ position: "absolute", left: 44, top: 180, width: 330, display: "flex", flexDirection: "column", gap: 18 }}>
        {chips.map((chip, index) => (
          <Reveal key={index} at={chip.at} dy={14}>
            <div style={{ display: "inline-block", fontFamily: FONT, fontSize: 14, fontWeight: 600, color: "#111", background: chipColors[index % chipColors.length], padding: "4px 10px", borderRadius: 5, boxShadow: `0 0 18px ${chipColors[index % chipColors.length]}55` }}>
              {chip.label}
            </div>
            <div style={{ fontFamily: FONT, fontSize: 15, lineHeight: 1.45, color: C.muted, marginTop: 8 }}>{chip.text}</div>
            {chip.code ? (
              <div style={{ fontFamily: FONT, fontSize: 15, padding: "9px 12px", marginTop: 8, borderRadius: 9, background: C.panel, border: `1px solid ${C.border}`, whiteSpace: "pre" }}>
                <Code line={chip.code} />
              </div>
            ) : null}
          </Reveal>
        ))}
      </div>
    </>
  );
};
