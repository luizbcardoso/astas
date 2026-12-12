<script setup lang="ts">
import { Moon, Sun } from "@lucide/vue";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useColorMode } from "@/composables/useColorMode";
import { ToggleGroup, ToggleGroupItem } from "@/ui/toggle";

const { t } = useI18n();
const { isDark, setTheme } = useColorMode();
const theme = computed({
  get: () => (isDark.value ? "dark" : "light"),
  set: (value: unknown) => {
    if (value === "light" || value === "dark") setTheme(value);
  },
});
</script>

<template>
  <ToggleGroup v-model="theme" type="single" variant="segmented" size="sm" :aria-label="t('settings.theme')" class="bg-obsidian-200 dark:bg-muted">
    <ToggleGroupItem value="light" :aria-label="t('settings.light')" class="size-7 min-w-0 px-0"><Sun aria-hidden="true" class="size-4" /></ToggleGroupItem>
    <ToggleGroupItem value="dark" :aria-label="t('settings.dark')" class="size-7 min-w-0 px-0"><Moon aria-hidden="true" class="size-4" /></ToggleGroupItem>
  </ToggleGroup>
</template>
