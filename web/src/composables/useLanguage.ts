import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { isLanguage, setLanguage } from "@/i18n";

export function useLanguage() {
  const { t, locale } = useI18n();
  const route = useRoute();
  const router = useRouter();
  const options = computed(() => [
    { value: "pt-BR", label: t("settings.pt"), country: "br" as const },
    { value: "en", label: t("settings.en"), country: "gb" as const },
  ]);
  const language = computed({
    get: () => locale.value,
    set: (value: string | undefined) => {
      if (!isLanguage(value) || value === locale.value) return;
      setLanguage(value);
      router.replace({ query: { ...route.query, lang: value } });
    },
  });
  return { options, language };
}
