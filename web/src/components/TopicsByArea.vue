<script setup lang="ts">
import { computed } from "vue";
import type { MapPoint, TopicSummary } from "@/api";
import AreaSeal from "@/components/AreaSeal.vue";
import TopicMap from "@/components/TopicMap.vue";
import { useDashboard } from "@/composables/useDashboard";

const props = defineProps<{ topics: TopicSummary[]; points?: MapPoint[] }>();
const { t, to, text, number } = useDashboard();

const areas = computed(() => [...new Set(props.topics.map((topic) => topic.area))].map((area) => {
  const topics = props.topics.filter((topic) => topic.area === area).sort((a, b) => b.works - a.works);
  return {
    key: area ?? "none", area,
    works: topics.reduce((sum, topic) => sum + topic.works, 0), count: topics.length, largest: topics[0],
  };
}).sort((a, b) => b.works - a.works));
</script>

<template>
  <ul class="grid gap-4 tablet:grid-cols-2">
    <li v-for="area in areas" :key="area.key" class="flex gap-4 rounded-2xl border border-border p-5">
      <AreaSeal :area="area.area" class="size-11 shrink-0" />
      <div class="flex min-w-0 flex-col gap-1">
        <h3 class="text-body-md font-semibold">{{ t(`areas.${area.key}`) }}</h3>
        <p class="text-body-sm text-muted-foreground">{{ t("home.areaSize", { works: t("topics.size", { n: number(area.works) }, area.works), topics: t("home.areaTopics", area.count) }) }}</p>
        <RouterLink :to="to('topic', { code: area.largest.code })" class="rounded-sm py-0.5 text-body-sm font-medium text-pretty text-primary-text transition-opacity outline-none hover:opacity-80 focus-visible:ring-2 focus-visible:ring-ring" :lang="text(area.largest.label).lang">{{ text(area.largest.label).text }}</RouterLink>
      </div>
    </li>
    <li v-if="points?.length" aria-hidden="true" class="overflow-hidden rounded-2xl border border-border">
      <RouterLink :to="to('topics')" aria-hidden="true" tabindex="-1" class="block p-2"><TopicMap :points="points" :topics="topics" preview /></RouterLink>
    </li>
  </ul>
</template>
