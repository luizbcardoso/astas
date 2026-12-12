<script setup lang="ts">
import { computed } from "vue";
import type { Sdg } from "@/api";
import SdgList from "@/components/SdgList.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { ink } from "@/ink";

type Goal = Sdg & { works: number };
const props = defineProps<{ sdgs: Goal[] }>();
const { t, to, text } = useDashboard();
const isPhone = useMediaQuery("(max-width: 639.98px)");

const GOALS = 17;
const RADIUS = 90;
const BAND = 32;
const STEM = 16;
const REACH = 112;
const ROW = 84;
const LEAST = 240;

const at = (id: number, radius: number) => {
  const angle = ((id - 0.5) / GOALS) * 2 * Math.PI;
  return { x: radius * Math.sin(angle), y: -radius * Math.cos(angle) };
};
const slices = computed(() => Array.from({ length: GOALS }, (_, index) => ({
  id: index + 1, color: props.sdgs.find((sdg) => sdg.id === index + 1)?.color, turn: (360 / GOALS) * (index + 0.04) - 90, middle: at(index + 1, RADIUS - BAND / 2),
})));
const sides = computed(() => {
  const right = props.sdgs.filter((sdg) => sdg.id <= GOALS / 2).sort((a, b) => a.id - b.id);
  const left = props.sdgs.filter((sdg) => sdg.id > GOALS / 2 + 1).sort((a, b) => b.id - a.id);
  const bottom = props.sdgs.filter((sdg) => sdg.id === Math.ceil(GOALS / 2));
  (left.length < right.length ? left : right).push(...bottom);
  return { left, right };
});
const height = computed(() => Math.max(LEAST, ROW * Math.max(sides.value.left.length, sides.value.right.length)));
const labels = computed(() => [...place(sides.value.left, -1), ...place(sides.value.right, 1)]);

function place(goals: Goal[], side: 1 | -1) {
  const rows: number[] = [];
  goals.forEach((goal, index) => rows.push(Math.max(at(goal.id, RADIUS + STEM).y, index ? rows[index - 1] + ROW : (ROW - height.value) / 2)));
  for (let index = rows.length - 1; index >= 0; index--) rows[index] = Math.min(rows[index], index < rows.length - 1 ? rows[index + 1] - ROW : (height.value - ROW) / 2);
  return goals.map((goal, index) => {
    const [from, bend] = [at(goal.id, RADIUS + 2), at(goal.id, RADIUS + STEM)];
    return { goal, side, y: rows[index], line: `M${from.x} ${from.y}C${bend.x} ${bend.y} ${side * (REACH - STEM)} ${rows[index]} ${side * REACH} ${rows[index]}` };
  });
}
</script>

<template>
  <div class="flex max-w-2xl flex-col gap-6">
    <div class="relative h-48 sm:h-(--height)" :style="{ '--height': `${height}px` }">
      <svg aria-hidden="true" :viewBox="`${-RADIUS} ${-RADIUS} ${2 * RADIUS} ${2 * RADIUS}`" :width="2 * RADIUS" :height="2 * RADIUS" class="absolute top-1/2 left-1/2 -translate-1/2 overflow-visible" fill="none">
        <path v-for="label in labels" :key="label.goal.id" :d="label.line" :stroke="label.goal.color" stroke-width="1.5" class="max-sm:hidden" />
        <g v-for="slice in slices" :key="slice.id">
          <circle :r="RADIUS - BAND / 2" :stroke-width="BAND" :pathLength="GOALS" :stroke-dasharray="`0.92 ${GOALS}`" :transform="`rotate(${slice.turn})`" class="stroke-foreground/10" :style="{ stroke: slice.color }" />
          <text v-if="slice.color" :x="slice.middle.x" :y="slice.middle.y" text-anchor="middle" dominant-baseline="central" class="text-body-sm font-semibold tabular-nums" :style="{ fill: ink(slice.color) }">{{ slice.id }}</text>
        </g>
      </svg>
      <p class="absolute inset-0 flex flex-col items-center justify-center text-center"><span class="text-3xl leading-none font-semibold tabular-nums">{{ sdgs.length }}</span><span class="mt-1 max-w-20 text-body-sm leading-tight text-muted-foreground">{{ t("home.sdgsOf", { n: GOALS }) }}</span></p>
      <ul v-if="!isPhone">
        <li
          v-for="label in labels" :key="label.goal.id" class="absolute flex -translate-y-1/2" :class="label.side < 0 ? 'left-0 justify-end text-right' : 'right-0'"
          :style="{ top: `calc(50% + ${label.y}px)`, width: `calc(50% - ${REACH}px)` }"
        >
          <RouterLink :to="to('works', {}, { sdg: label.goal.id })" class="flex flex-col rounded-lg px-2 py-1 outline-none transition-colors duration-75 hover:bg-foreground/[0.07] focus-visible:ring-2 focus-visible:ring-ring">
            <span class="text-body-sm leading-tight font-medium text-balance" :lang="text(label.goal.name).lang">{{ text(label.goal.name).text }}</span>
            <span class="text-body-sm text-muted-foreground tabular-nums">{{ t("sdg.works", label.goal.works) }}</span>
          </RouterLink>
        </li>
      </ul>
    </div>
    <SdgList v-if="isPhone" :sdgs="sdgs" class="-mx-3" />
  </div>
</template>
