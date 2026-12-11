import { reactive } from "vue";
import { createI18n } from "vue-i18n";
import { en as fuseEn, ptBR as fusePtBR, type FuseLocale } from "@/lib/locale";
import en from "@/locales/en.json";
import ptBR from "@/locales/pt-BR.json";

export type Language = "pt-BR" | "en";
export const LANGUAGES: Language[] = ["pt-BR", "en"];
const STORAGE_KEY = "astas-language";

export const i18n = createI18n({
  legacy: false,
  locale: "pt-BR",
  fallbackLocale: "pt-BR",
  messages: { "pt-BR": ptBR, en },
});

/** FUSE's own strings (close buttons, landmarks); a reactive copy so components follow the switch. */
export const fuseLocale: FuseLocale = reactive({ ...fusePtBR });

export function isLanguage(value: unknown): value is Language {
  return LANGUAGES.includes(value as Language);
}

export function storedLanguage(): Language | null {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return isLanguage(value) ? value : null;
  } catch {
    return null;
  }
}

export function setLanguage(language: Language): void {
  i18n.global.locale.value = language;
  Object.assign(fuseLocale, language === "en" ? fuseEn : fusePtBR);
  document.documentElement.lang = language;
  try {
    localStorage.setItem(STORAGE_KEY, language);
  } catch {
    /* private mode: the choice lasts for this page only */
  }
}

/** Text from the collection in the other language (titles, names) needs its own lang attribute (WCAG 3.1.2). */
export function localized(value: { pt?: string; en?: string } | null | undefined, language: Language) {
  const key = language === "en" ? "en" : "pt";
  const text = value?.[key] ?? value?.pt ?? value?.en ?? "";
  const lang = value?.[key] ? language : value?.pt ? "pt-BR" : value?.en ? "en" : "pt-BR";
  return { text, lang };
}
