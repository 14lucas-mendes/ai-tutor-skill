import { C } from "./tokens";
import type { Theme } from "./types";

/** One theme per discipline; only the accent changes. The subject is named by the script's `path`. */
export const THEMES: Record<string, Theme> = {
  programacao: { id: "programacao", accent: C.purple },
};

export const themeFor = (id: string): Theme => THEMES[id] ?? THEMES.programacao;
