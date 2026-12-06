import React from "react";

// Isometric projection drawn in plain SVG (no CSS 3D), as in the approved v3 test.
// A world point (x, y, z) in px goes to the 1280x720 layout; z grows upwards.
export const ISO_ORIGIN: [number, number] = [760, 232];

export const P = (x: number, y: number, z = 0): [number, number] => [
  ISO_ORIGIN[0] + (x - y) * 0.866,
  ISO_ORIGIN[1] + (x + y) * 0.5 - z,
];

/** SVG `points` text for a polygon. */
export const pts = (points: [number, number][]): string => points.map((p) => p.map((n) => n.toFixed(1)).join(",")).join(" ");

export type Faces = { top: string; left: string; right: string; edge: string };

/**
 * A box with its three visible faces. Text on a face goes in `leftFace`, `rightFace` or `topFace`,
 * drawn in face coordinates (x along the width, y downwards from the top edge).
 */
export const Cuboid: React.FC<{
  x: number; y: number; z: number; w: number; d: number; h: number; faces: Faces; opacity?: number; dashed?: boolean;
  leftFace?: React.ReactNode; rightFace?: React.ReactNode; topFace?: React.ReactNode;
}> = ({ x, y, z, w, d, h, faces, opacity = 1, dashed, leftFace, rightFace, topFace }) => {
  const zt = z + h;
  const top = [P(x, y, zt), P(x + w, y, zt), P(x + w, y + d, zt), P(x, y + d, zt)];
  const left = [P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, zt), P(x, y + d, zt)];
  const right = [P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, zt), P(x + w, y, zt)];
  const [lx, ly] = P(x, y + d, zt);
  const [rx, ry] = P(x + w, y + d, zt);
  const [tx, ty] = P(x, y, zt);
  const stroke = { stroke: faces.edge, strokeWidth: 1.4, strokeLinejoin: "round" as const, strokeDasharray: dashed ? "5 4" : undefined };
  return (
    <g opacity={opacity}>
      <polygon points={pts(left)} fill={faces.left} {...stroke} />
      <polygon points={pts(right)} fill={faces.right} {...stroke} />
      <polygon points={pts(top)} fill={faces.top} {...stroke} />
      {leftFace ? <g transform={`matrix(0.866,0.5,0,1,${lx},${ly})`}>{leftFace}</g> : null}
      {rightFace ? <g transform={`matrix(0.866,-0.5,0,1,${rx},${ry})`}>{rightFace}</g> : null}
      {topFace ? <g transform={`matrix(0.866,0.5,-0.866,0.5,${tx},${ty})`}>{topFace}</g> : null}
    </g>
  );
};

/** The floor: a square of `size` px with a grid every 40 px. */
export const IsoFloor: React.FC<{ size: number; opacity?: number }> = ({ size, opacity = 1 }) => {
  const lines: React.ReactNode[] = [];
  for (let i = 40; i < size; i += 40) {
    const [a, b] = [P(i, 0), P(i, size)];
    const [c, d] = [P(0, i), P(size, i)];
    lines.push(<line key={`a${i}`} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke="rgba(255,255,255,0.06)" />);
    lines.push(<line key={`b${i}`} x1={c[0]} y1={c[1]} x2={d[0]} y2={d[1]} stroke="rgba(255,255,255,0.06)" />);
  }
  return (
    <g opacity={opacity}>
      <polygon points={pts([P(0, 0), P(size, 0), P(size, size), P(0, size)])} fill="rgba(255,255,255,0.025)" stroke="rgba(255,255,255,0.12)" />
      {lines}
    </g>
  );
};
