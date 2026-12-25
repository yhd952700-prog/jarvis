// English dictionary lazy chunk entry: the 7590-entry dictionary
// ships as ui2-clean/assets/en-dict.js (synced to ui2-workbench)
// and is dynamic-imported by i18n.ts only in English mode, keeping
// ~560KB out of the first-screen islands bundle (Chinese default
// pays zero). Source of truth stays locales/en.json.
import en from "./en.json";

export const dict = en as Record<string, string>;
