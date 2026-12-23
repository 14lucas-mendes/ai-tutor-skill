import { createContext, useContext } from "react";
import LABELS from "./labels.json";

// The fixed texts of the frame and of the scenes, per lesson language. Python picks the language
// (scripts/lesson_language.py) and sends it in the props; texts of the lesson itself come from the script.

export type LabelKey = keyof (typeof LABELS)["pt"];

export const LanguageContext = createContext("pt");

/** `label("running", { n: 3 })`: the text of `key` in the lesson's language, with its values filled in. */
export const useLabel = (): ((key: LabelKey, values?: Record<string, number>) => string) => {
  const language = useContext(LanguageContext);
  const labels = (LABELS as Record<string, Record<LabelKey, string>>)[language] ?? LABELS.pt;
  return (key, values = {}) => labels[key].replace(/\{(\w+)\}/g, (_, name: string) => String(values[name] ?? ""));
};
