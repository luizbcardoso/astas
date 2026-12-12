import { useI18n } from "vue-i18n";

export function useTime() {
  const { t, d } = useI18n();
  const when = (value?: string | null) => (value ? d(new Date(value), { dateStyle: "medium", timeStyle: "short" }) : "—");
  function lasted(from: string | null, until: string | null) {
    if (!from) return "—";
    const seconds = Math.round(((until ? Date.parse(until) : Date.now()) - Date.parse(from)) / 1000);
    if (seconds < 60) return t("admin.time.seconds", { n: seconds });
    const minutes = Math.round(seconds / 60);
    return minutes < 60 ? t("admin.time.minutes", { n: minutes }) : t("admin.time.hours", { h: Math.floor(minutes / 60), m: minutes % 60 });
  }
  return { when, lasted };
}
