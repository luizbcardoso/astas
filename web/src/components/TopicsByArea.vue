<script setup lang="ts">
import { computed } from "vue";
import type { MapPoint, TopicSummary } from "@/api";
import AreaSeal from "@/components/AreaSeal.vue";
import TopicMap from "@/components/TopicMap.vue";
import { useDashboard } from "@/composables/useDashboard";
import { Button } from "@/ui/button";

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
  <div class="grid items-center gap-x-12 gap-y-8 tablet:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
    <div class="flex flex-col items-start gap-7">
      <ul class="flex flex-col gap-7">
        <li v-for="area in areas" :key="area.key" class="flex gap-4">
          <AreaSeal :area="area.area" class="size-11" />
          <div class="flex flex-col gap-1">
            <h3 class="text-body-md font-semibold">{{ t(`areas.${area.key}`) }}</h3>
            <p class="text-body-sm text-muted-foreground">{{ t("home.areaSize", { works: t("topics.size", { n: number(area.works) }, area.works), topics: t("home.areaTopics", area.count) }) }}</p>
            <RouterLink :to="to('topic', { code: area.largest.code })" class="rounded-sm py-0.5 text-body-sm font-medium text-pretty text-primary-text transition-opacity outline-none hover:opacity-80 focus-visible:ring-2 focus-visible:ring-ring" :lang="text(area.largest.label).lang">{{ text(area.largest.label).text }}</RouterLink>
          </div>
        </li>
      </ul>
      <Button as-child variant="outline"><RouterLink :to="to('topics')">{{ t("home.allTopics", { n: topics.length }) }}</RouterLink></Button>
    </div>
    <RouterLink v-if="points?.length" :to="to('topics')" aria-hidden="true" tabindex="-1" class="max-tablet:order-first"><TopicMap :points="points" :topics="topics" preview /></RouterLink>
  </div>
</template>
