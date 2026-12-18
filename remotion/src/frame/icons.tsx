// Thin-stroke icons: 24x24, stroke 2, no fill, round caps. Never emoji.
import React from "react";

type IconProps = { size?: number; color: string };

const Svg: React.FC<IconProps & { children: React.ReactNode }> = ({ size = 24, color, children }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={2}
    strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0, display: "block" }}>
    {children}
  </svg>
);

export const IconCheck: React.FC<IconProps> = (p) => <Svg {...p}><path d="M5 12.5l4.5 4.5L19 7.5" /></Svg>;

export const IconDot: React.FC<IconProps> = (p) => <Svg {...p}><circle cx={12} cy={12} r={4} /></Svg>;

export const IconVoice: React.FC<IconProps> = (p) => (
  <Svg {...p}><path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2" /></Svg>
);

export const IconQuestion: React.FC<IconProps> = (p) => (
  <Svg {...p}><circle cx={12} cy={12} r={9} /><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6" /><path d="M12 17h.01" /></Svg>
);

export const IconLight: React.FC<IconProps> = (p) => (
  <Svg {...p}><path d="M9 18h6M10 21h4" /><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z" /></Svg>
);

export const IconLink: React.FC<IconProps> = (p) => (
  <Svg {...p}><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1" /><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" /></Svg>
);

export const IconBoard: React.FC<IconProps> = (p) => (
  <Svg {...p}><rect x={3} y={4} width={18} height={13} rx={2} /><path d="M8 21l4-4 4 4" /></Svg>
);

export const IconCode: React.FC<IconProps> = (p) => <Svg {...p}><path d="M9 8l-4 4 4 4M15 8l4 4-4 4" /></Svg>;
