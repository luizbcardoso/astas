<script setup lang="ts">
import { computed } from "vue";
import type { Area } from "@/api";
import { AREA_VAR } from "@/areas";
import { useDashboard } from "@/composables/useDashboard";

/** What the dot before a topic means: its large area. The code is always written, so the dot is a second cue. */
const props = defineProps<{ areas: (Area | null)[] }>();
const { t } = useDashboard();
const shown = computed(() => [...new Set(props.areas.filter((area): area is Area => Boolean(area)))]);
</script>

<template>
  <p v-if="shown.length" class="flex flex-wrap items-center gap-x-4 gap-y-1 text-body-sm text-muted-foreground">
    <span>{{ t("areas.legend") }}</span>
    <span v-for="area in shown" :key="area" class="inline-flex items-center gap-1.5">
      <span aria-hidden="true" class="size-2.5 rounded-full" :style="{ backgroundColor: AREA_VAR[area] }" />{{ t(`areas.${area}`) }}
    </span>
  </p>
</template>
