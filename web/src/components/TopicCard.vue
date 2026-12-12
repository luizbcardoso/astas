<script setup lang="ts">
import type { Area, Label } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import { useDashboard } from "@/composables/useDashboard";

defineProps<{ topic: { code: string; label: Label; area?: Area | null; works?: number } }>();
const { t, to, text, number } = useDashboard();
</script>

<template>
  <RouterLink
    :to="to('topic', { code: topic.code })" :style="{ '--tone': topic.area ? AREA_VAR[topic.area] : 'var(--muted-foreground)' }"
    class="relative isolate flex flex-1 flex-col justify-between gap-4 overflow-hidden rounded-xl bg-[color-mix(in_oklab,var(--tone)_24%,var(--background))] p-5 pr-24 outline-none transition-colors duration-75 hover:bg-[color-mix(in_oklab,var(--tone)_32%,var(--background))] focus-visible:ring-2 focus-visible:ring-ring"
  >
    <component :is="AREA_ICON[topic.area]" v-if="topic.area" aria-hidden="true" class="absolute -right-6 -bottom-6 -z-10 size-32 text-(--tone) opacity-35" />
    <span class="text-body-md font-medium text-pretty" :lang="text(topic.label).lang">{{ text(topic.label).text }}</span>
    <span v-if="topic.works" class="text-body-sm tabular-nums">{{ t("topics.size", { n: number(topic.works) }, topic.works) }}</span>
  </RouterLink>
</template>
