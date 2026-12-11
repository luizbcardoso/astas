import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { localized, type Language } from "@/i18n";

/** What every dashboard page needs: the slug, links that keep `?lang`, localized text and number formats. */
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

  return { t, slug, language, to, text, number, percent, degree };
}
