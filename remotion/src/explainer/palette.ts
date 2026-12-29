// Flat colors of the explainer template: dark navy ground, light things in front. Amber = goes in or matters
// now, cyan = work and structure, orange = comes out, gray = names and signs that only support.
export const P = {
  ground: "#0C1230", glow: "#111A40", card: "#17204A", deep: "#0F1739", edge: "#2C3768",
  amber: "#F2B33D", cyan: "#6FD0E6", orange: "#F08B5B", gray: "#A3AECF", purple: "#C792EA", green: "#A5D6A0",
  text: "#F5F8FF", dark: "#1B1430",
};
export const TONES: Record<string, string> = { amber: P.amber, cyan: P.cyan, orange: P.orange, gray: P.gray };
/** Kinds of code piece (KINDS in scripts/code_colors.py) and the tones of words the story already showed. */
export const SYNTAX: Record<string, string> = {
  keyword: P.purple, func: P.cyan, builtin: P.cyan, class: P.cyan, string: P.green, number: P.orange, comment: P.gray,
  ...Object.fromEntries(Object.entries(TONES).map(([tone, color]) => [`tone:${tone}`, color])),
};
