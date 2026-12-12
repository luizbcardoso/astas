import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { localized, type Language } from "@/i18n";

export function useDashboard() {
  const { t, locale } = useI18n();
  const route = useRoute();
  const slug = computed(() => String(route.params.slug));
  const language = computed(() => locale.value as Language);

  const to = (name: string, params: Record<string, string | number> = {}, query: Record<string, string | number> = {}) => ({
    name,
    params: { slug: slug.value, ...params },
    query: { ...(route.query.lang ? { lang: route.query.lang } : {}), ...query },
  });
  const text = (value: { pt?: string; en?: string } | null | undefined) => localized(value, language.value);
  const number = (value: number) => value.toLocaleString(language.value);
  const percent = (value: number) =>
    (value * 100).toLocaleString(language.value, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%";
  const degree = (value: string) => t(`works.degree.${value}`);

  const span = (periods: string[]) => {
    const [first, last] = [periods[0], periods[periods.length - 1]].map((period) => period?.replace("–", "\u2060–\u2060") ?? "—");
    return { first, last };
  };
  return { span, t, slug, language, to, text, number, percent, degree };
}
