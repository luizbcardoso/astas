<script setup lang="ts">
import { computed } from "vue";
import type { Overview } from "@/api";
import { AREA_VAR, landOf } from "@/areas";
import { useDashboard } from "@/composables/useDashboard";

const props = defineProps<{ overview: Overview }>();
const { t, to, text, percent } = useDashboard();

const THICKEST = 88;
const THINNEST = 3;
const COLUMNS = "grid grid-cols-[3rem_minmax(0,1fr)_4rem] items-center gap-x-3 sm:grid-cols-[minmax(0,17rem)_3rem_minmax(0,1fr)_4.5rem] sm:gap-x-4";

const topics = computed(() => {
  const { grew, shrank, topics: all } = props.overview;
  const changes = [...grew.map((topic) => ({ ...topic, grew: true })), ...shrank.map((topic) => ({ ...topic, grew: false }))]
    .map((topic) => ({ ...topic, shares: all.find(({ code }) => code === topic.code)?.periods.map(({ share }) => share) ?? [topic.first, topic.last] }));
  const most = Math.max(...changes.flatMap(({ shares }) => shares), 0.01);
  return changes.map((topic) => {
    const halves = topic.shares.map((share) => Math.max((THICKEST * share) / most, THINNEST) / 2);
    const height = 2 * Math.max(...halves);
    return { ...topic, height, path: `${bank(halves, height / 2, -1)}L${bank(halves, height / 2, 1).slice(1)}Z`, color: `color-mix(in srgb, ${topic.area ? landOf(AREA_VAR[topic.area]) : "var(--muted-foreground)"} 62.5%, var(--background))` };
  });
});

function bank(halves: number[], middle: number, side: 1 | -1) {
  const points = halves.map((half, index) => ({ x: (100 * index) / Math.max(halves.length - 1, 1), y: middle + side * half }));
  if (side > 0) points.reverse();
  return points.map(({ x, y }, index) => {
    if (!index) return `M${x},${y}`;
    const bend = (points[index - 1].x + x) / 2;
    return `C${bend},${points[index - 1].y} ${bend},${y} ${x},${y}`;
  }).join("");
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <ul class="flex flex-col gap-3">
      <li v-for="topic in topics" :key="topic.code">
        <RouterLink :to="to('topic', { code: topic.code })" class="group gap-y-2 rounded-lg py-2 outline-none focus-visible:ring-2 focus-visible:ring-ring" :class="COLUMNS">
          <span class="text-body-sm font-medium text-pretty transition-colors group-hover:text-primary-text max-sm:col-span-3" :lang="text(topic.label).lang">{{ text(topic.label).text }}</span>
          <span class="sr-only">{{ t(topic.grew ? "home.grew" : "home.shrank", { first: percent(topic.first), last: percent(topic.last) }) }}</span>
          <span aria-hidden="true" class="text-right text-body-sm text-muted-foreground tabular-nums">{{ percent(topic.first) }}</span>
          <svg aria-hidden="true" :viewBox="`0 0 100 ${topic.height}`" preserveAspectRatio="none" class="w-full" :style="{ height: `${topic.height}px` }"><path :d="topic.path" :fill="topic.color" /></svg>
          <span aria-hidden="true" class="text-body-lg font-semibold tabular-nums">{{ percent(topic.last) }}</span>
        </RouterLink>
      </li>
    </ul>
    <div :class="COLUMNS">
      <ol class="col-start-2 flex justify-between text-[0.6875rem] text-muted-foreground tabular-nums sm:col-start-3 sm:text-body-sm"><li v-for="period in overview.periods" :key="period">{{ period }}</li></ol>
    </div>
  </div>
</template>
