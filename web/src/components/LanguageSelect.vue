<script setup lang="ts">
import { SelectRoot } from "reka-ui";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import RoundFlag from "@/components/RoundFlag.vue";
import { useLanguage } from "@/composables/useLanguage";
import { SelectContent, SelectItem, SelectTrigger } from "@/ui/select";

const { t } = useI18n();
const { options, language } = useLanguage();
const chosen = computed(() => options.value.find((option) => option.value === language.value) ?? options.value[0]);
</script>

<template>
  <SelectRoot v-model="language">
    <SelectTrigger id="idioma" class="cursor-pointer select-none" :aria-label="t('settings.language')">
      <RoundFlag :country="chosen.country" class="size-5" />
      <span class="min-w-0 flex-1 truncate">{{ chosen.label }}</span>
    </SelectTrigger>
    <SelectContent>
      <SelectItem v-for="option in options" :key="option.value" :value="option.value" :text-value="option.label" class="not-first:mt-1 py-2.5 pr-9 pl-2.5 [&>.absolute]:right-2.5 [&>.absolute]:left-auto">
        <span class="flex items-center gap-3"><RoundFlag :country="option.country" class="size-5" />{{ option.label }}</span>
      </SelectItem>
    </SelectContent>
  </SelectRoot>
</template>
