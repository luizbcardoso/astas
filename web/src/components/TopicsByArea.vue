<script setup lang="ts">
import { computed } from "vue";
import type { Area, MapPoint, TopicSummary } from "@/api";
import AreaSeal from "@/components/AreaSeal.vue";
import TopicMap from "@/components/TopicMap.vue";
import { useDashboard } from "@/composables/useDashboard";

const props = defineProps<{ topics: TopicSummary[]; points?: MapPoint[] }>();
const { t, to, text, number } = useDashboard();

// The four OpenAlex domains always get a card, even with no topic, so the program's profile is read against all of
// them; any other area a topic carries (multidisciplinary, none) is added after them.
const DOMAINS: Area[] = ["life_sciences", "physical_sciences", "health_sciences", "social_sciences"];

const areas = computed(() => {
  const present = props.topics.map((topic) => topic.area).filter((area) => !area || !DOMAINS.includes(area));
  return [...new Set<Area | null>([...DOMAINS, ...present])].map((area) => {
    const topics = props.topics.filter((topic) => topic.area === area).sort((a, b) => b.works - a.works);
    return {
      key: area ?? "none", area,
      works: topics.reduce((sum, topic) => sum + topic.works, 0), count: topics.length, largest: topics[0],
    };
  }).sort((a, b) => b.works - a.works || b.count - a.count);
});
</script>

<template>
  <div class="flex flex-col gap-4">
    <ul class="grid gap-4 tablet:grid-cols-2">
      <li v-for="area in areas" :key="area.key" class="flex gap-4 rounded-2xl border border-border p-5" :data-area="area.key">
        <AreaSeal :area="area.area" class="size-11 shrink-0" />
        <div class="flex min-w-0 flex-col gap-1">
          <h3 class="text-body-md font-semibold">{{ t(`areas.${area.key}`) }}</h3>
          <template v-if="area.largest">
            <p class="text-body-sm text-muted-foreground">{{ t("home.areaSize", { works: t("topics.size", { n: number(area.works) }, area.works), topics: t("home.areaTopics", area.count) }) }}</p>
            <RouterLink :to="to('topic', { code: area.largest.code })" class="rounded-sm py-0.5 text-body-sm font-medium text-pretty text-primary-text transition-opacity outline-none hover:opacity-80 focus-visible:ring-2 focus-visible:ring-ring" :lang="text(area.largest.label).lang">{{ text(area.largest.label).text }}</RouterLink>
          </template>
          <p v-else class="text-body-sm text-muted-foreground">{{ t("home.areaEmpty", { works: t("topics.size", { n: number(0) }, 0) }) }}</p>
        </div>
      </li>
    </ul>
    <RouterLink v-if="points?.length" :to="to('topics')" aria-hidden="true" tabindex="-1" class="block rounded-2xl border border-border p-2">
      <div class="mx-auto max-w-2xl"><TopicMap :points="points" :topics="topics" preview /></div>
    </RouterLink>
  </div>
</template>
