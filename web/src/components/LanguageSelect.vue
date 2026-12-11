<script setup lang="ts">
import { Languages } from "@lucide/vue";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { isLanguage, setLanguage } from "@/i18n";
import { Select } from "@/ui/select";

/** Language as one Select bar at the foot of the sidebar, as on the FUSE site. Names stay in their own language. */
const { t, locale } = useI18n();
const route = useRoute();
const router = useRouter();
const options = computed(() => [
  { value: "pt-BR", label: t("settings.pt") },
  { value: "en", label: t("settings.en") },
]);
const language = computed({
  get: () => locale.value,
  set: (value: string | undefined) => {
    if (!isLanguage(value) || value === locale.value) return;
    setLanguage(value);
    router.replace({ query: { ...route.query, lang: value } });
  },
});
</script>

<template>
  <Select id="idioma" v-model="language" :options="options" :aria-label="t('settings.language')">
    <template #icon><Languages aria-hidden="true" /></template>
  </Select>
</template>
