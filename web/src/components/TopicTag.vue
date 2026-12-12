<script setup lang="ts">
import { RouterLink } from "vue-router";
import type { Area, Label, Localized } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import { useDashboard } from "@/composables/useDashboard";

const props = defineProps<{ code: string; label?: Label | Localized; area?: Area | null; plain?: boolean; hideCode?: boolean; size?: "sm" | "md" }>();
const { to, text } = useDashboard();
</script>

<template>
  <component
    :is="props.plain ? 'span' : RouterLink"
    :to="props.plain ? undefined : to('topic', { code })"
    class="inline-flex max-w-full items-center gap-2 rounded-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
    :class="[props.size === 'md' ? 'text-body-md font-medium' : 'text-body-sm', props.plain ? '' : 'transition-colors duration-75 hover:text-primary-text']"
  >
    <span class="flex min-w-0 items-start gap-2">
      <component :is="AREA_ICON[area]" v-if="area" aria-hidden="true" class="mt-[0.5lh] size-4 shrink-0 -translate-y-1/2" :style="{ color: AREA_VAR[area] }" />
      <span v-if="!hideCode" class="font-semibold tabular-nums">{{ code }}</span>
      <span v-if="label" class="min-w-0" :lang="text(label).lang">{{ text(label).text }}</span>
    </span>
    <slot />
  </component>
</template>
