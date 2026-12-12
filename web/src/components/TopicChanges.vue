<script setup lang="ts">
import { computed } from "vue";
import type { Overview } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

const props = defineProps<{ overview: Overview }>();
const { t, to, text, percent } = useDashboard();

const LAST_POINT = 78;
const most = computed(() => Math.max(...props.overview.topics.flatMap((topic) => topic.periods.map((period) => period.share)), 0.01) * 1.05);
const height = (share: number) => 100 - (100 * share) / most.value;
const left = (index: number) => (LAST_POINT * index) / Math.max(props.overview.periods.length - 1, 1);
const lines = computed(() => props.overview.topics.map((topic) => ({
  code: topic.code,
  points: topic.periods.map((period, index) => `${left(index)},${height(period.share)}`).join(" "),
})));
const changes = computed(() => {
  const { grew, shrank } = props.overview;
  const topics = [...grew.map((topic) => ({ ...topic, grew: true })), ...shrank.map((topic) => ({ ...topic, grew: false }))].sort((a, b) => b.last - a.last);
  return topics.map((topic, index) => {
    const [from, until] = [height(topic.last), (100 * (index + 0.5)) / topics.length];
    return {
      ...topic,
      points: lines.value.find((line) => line.code === topic.code)?.points,
      leader: `M${LAST_POINT},${from} C${LAST_POINT + 12},${from} ${LAST_POINT + 8},${until} 100,${until}`,
    };
  });
});
const others = computed(() => lines.value.filter((line) => !changes.value.some((topic) => topic.code === line.code)));
</script>

<template>
  <div class="grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] gap-x-3 tablet:grid-cols-[minmax(0,1fr)_18rem]">
    <div class="relative min-h-80 border-b border-foreground/60">
      <span v-for="(period, index) in overview.periods" :key="period" aria-hidden="true" class="absolute inset-y-0 w-px bg-border" :style="{ left: `${left(index)}%` }" />
      <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none" class="absolute inset-0 size-full overflow-visible [&_*]:[vector-effect:non-scaling-stroke]" fill="none" stroke-linejoin="round" stroke-linecap="round">
        <polyline v-for="line in others" :key="line.code" :points="line.points" class="stroke-foreground/20" stroke-width="1.5" />
        <g v-for="topic in changes" :key="topic.code" :class="topic.grew ? 'stroke-primary' : 'stroke-foreground'">
          <path :d="topic.leader" stroke-width="1" opacity="0.5" />
          <polyline :points="topic.points" :stroke-width="topic.grew ? 3 : 2" />
        </g>
      </svg>
    </div>
    <ul class="grid auto-rows-fr">
      <li v-for="topic in changes" :key="topic.code" class="flex items-center">
        <RouterLink :to="to('topic', { code: topic.code })" class="group flex flex-1 flex-col gap-0.5 rounded-sm py-2 outline-none focus-visible:ring-2 focus-visible:ring-ring">
          <span class="text-body-sm font-semibold tabular-nums tablet:text-body-md" :class="topic.grew && 'text-primary-text'">{{ t(topic.grew ? "home.grew" : "home.shrank", { first: percent(topic.first), last: percent(topic.last) }) }}</span>
          <span class="text-body-sm text-pretty transition-colors group-hover:text-primary-text" :lang="text(topic.label).lang">{{ text(topic.label).text }}</span>
        </RouterLink>
      </li>
    </ul>
    <ol class="relative mt-2 h-10 text-caption text-muted-foreground tabular-nums tablet:h-5 tablet:text-body-sm">
      <li
        v-for="(period, index) in overview.periods" :key="period" class="absolute max-tablet:w-9"
        :class="[index === 0 ? '' : '-translate-x-1/2', index > 0 && index < overview.periods.length - 1 && 'max-tablet:sr-only']" :style="{ left: `${left(index)}%` }"
      >
        {{ period }}
      </li>
    </ol>
  </div>
</template>
