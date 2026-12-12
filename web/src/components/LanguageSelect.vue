<script setup lang="ts">
import { SelectRoot } from "reka-ui";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import RoundFlag from "@/components/RoundFlag.vue";
import { isLanguage, setLanguage } from "@/i18n";
import { SelectContent, SelectItem, SelectTrigger } from "@/ui/select";

/** Language as one Select bar at the foot of the sidebar, as on the FUSE site. Names stay in their own language. */
const { t, locale } = useI18n();
const route = useRoute();
const router = useRouter();
const options = computed(() => [
  { value: "pt-BR", label: t("settings.pt"), country: "br" as const },
  { value: "en", label: t("settings.en"), country: "gb" as const },
]);
const chosen = computed(() => options.value.find((option) => option.value === locale.value) ?? options.value[0]);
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
  <SelectRoot v-model="language">
    <SelectTrigger id="idioma" class="cursor-pointer select-none" :aria-label="t('settings.language')">
      <RoundFlag :country="chosen.country" class="size-5" />
      <span class="min-w-0 flex-1 truncate">{{ chosen.label }}</span>
    </SelectTrigger>
    <SelectContent>
      <SelectItem v-for="option in options" :key="option.value" :value="option.value" :text-value="option.label" class="pr-8 pl-2 [&>.absolute]:right-2 [&>.absolute]:left-auto">
        <span class="flex items-center gap-2"><RoundFlag :country="option.country" class="size-5" />{{ option.label }}</span>
      </SelectItem>
    </SelectContent>
  </SelectRoot>
</template>
