import { C } from "./tokens";
import type { Theme } from "./types";

/** One theme per discipline; the accent and the label in the top path change, nothing else. */
export const THEMES: Record<string, Theme> = {
  programacao: { id: "programacao", label: "Python", accent: C.purple },
};

export const themeFor = (id: string): Theme => THEMES[id] ?? THEMES.programacao;
