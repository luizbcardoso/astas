<script setup lang="ts">
import { computed } from "vue";
import type { TopicDetail } from "@/api";
import OriginBadge from "@/components/OriginBadge.vue";
import { useDashboard } from "@/composables/useDashboard";
import { TREND_COLUMNS, useTrend } from "@/composables/useTrend";

const props = defineProps<{ topic: TopicDetail }>();
const { t, number, percent } = useDashboard();
const { share, ratio, inWords, columnName } = useTrend();

const LAST_POINT = 82;
const HEADROOM = 1.18;
const STROKE = { program: "stroke-primary [stroke-width:3.5]", world: "stroke-foreground [stroke-width:2]", brazil: "stroke-foreground/60 [stroke-width:2] [stroke-dasharray:7_6]" };
const left = (index: number) => (LAST_POINT * index) / Math.max(props.topic.trend.periods.length - 1, 1);

const series = computed(() => {
  const { periods } = props.topic.trend;
  return TREND_COLUMNS.map((key) => ({
    key, change: ratio(periods, key),
    values: periods.map((period) => (period[key] === null ? "—" : key === "program" ? percent(period[key]) : share(period[key]))).join(" → "),
    growth: periods.map((period) => (periods[0][key] && period[key] !== null ? period[key] / periods[0][key] : null)),
  })).sort((a, b) => (b.change ?? -1) - (a.change ?? -1));
});
const most = computed(() => HEADROOM * Math.max(1, ...series.value.flatMap((line) => line.growth.map((value) => value ?? 0))));
const lines = computed(() => series.value.map((line, place) => {
  const points = line.growth.flatMap((value, index) => (value === null ? [] : [{ x: left(index), y: 100 - (100 * value) / most.value }]));
  const until = (100 * (place + 0.5)) / series.value.length;
  const end = points[points.length - 1];
  return {
    ...line, points: points.map(({ x, y }) => `${x},${y}`).join(" "),
    leader: line.change === null ? undefined : `M${LAST_POINT},${end.y} C${LAST_POINT + 10},${end.y} ${LAST_POINT + 8},${until} 100,${until}`,
  };
}));
const works = (period: string) => props.topic.periods.find((cell) => cell.period === period)?.works ?? 0;
</script>

<template>
  <div class="grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] gap-x-3 min-[640px]:grid-cols-[minmax(0,1fr)_15rem] tablet:grid-cols-[minmax(0,1fr)_18rem]">
    <div class="relative min-h-72 border-b border-foreground/60">
      <span v-for="(period, index) in topic.trend.periods" :key="period.period" aria-hidden="true" class="absolute inset-y-0 w-px bg-border" :style="{ left: `${left(index)}%` }" />
      <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none" class="absolute inset-0 size-full overflow-visible [&_*]:[vector-effect:non-scaling-stroke]" fill="none" stroke-linejoin="round" stroke-linecap="round">
        <g v-for="line in [...lines].reverse()" :key="line.key">
          <path v-if="line.leader" :d="line.leader" stroke-width="1" class="stroke-foreground/35" />
          <polyline :points="line.points" :class="STROKE[line.key]" />
        </g>
      </svg>
    </div>
    <ul class="grid auto-rows-fr">
      <li v-for="line in lines" :key="line.key" class="flex items-center gap-3 py-2">
        <OriginBadge :origin="line.key" class="max-[639.98px]:hidden" />
        <div class="flex min-w-0 flex-col">
          <h3 class="text-body-sm text-muted-foreground">{{ columnName(line.key) }}</h3>
          <p class="text-body-md font-semibold first-letter:uppercase tablet:text-body-lg" :class="line.key === 'program' && 'text-primary-text'">{{ inWords(line.change) }}</p>
          <p class="text-body-sm text-muted-foreground tabular-nums">{{ line.values }}</p>
        </div>
      </li>
    </ul>
    <ol class="relative mt-2 h-14 text-caption text-muted-foreground tabular-nums min-[640px]:h-10 min-[640px]:text-body-sm">
      <li
        v-for="(period, index) in topic.trend.periods" :key="period.period" class="absolute max-[639.98px]:w-14"
        :class="[index === 0 ? '' : '-translate-x-1/2 text-center', index > 0 && index < topic.trend.periods.length - 1 && 'max-[639.98px]:sr-only']" :style="{ left: `${left(index)}%` }"
      >
        <span class="block">{{ period.period }}</span>
        <span class="block">{{ t("topics.size", { n: number(works(period.period)) }, works(period.period)) }}</span>
      </li>
    </ol>
  </div>
</template>
