<script setup lang="ts">
import { CircleDashed } from "@lucide/vue";
import { computed } from "vue";
import { api } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import PageCrumbs from "@/components/PageCrumbs.vue";
import PageState from "@/components/PageState.vue";
import TopicMap from "@/components/TopicMap.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { useResource } from "@/composables/useResource";
import { PageHeader } from "@/ui/page-header";

const { t, slug, number } = useDashboard();
const isPhone = useMediaQuery("(max-width: 767.98px)");
const { data, state, reload } = useResource(slug, async () => {
  const [{ topics }, map] = await Promise.all([api.topics(slug.value), api.map(slug.value)]);
  return { topics, map };
});
const sum = (topics: { works: number }[]) => topics.reduce((total, topic) => total + topic.works, 0);
const inTopics = computed(() => sum(data.value?.topics ?? []));
const areas = computed(() => [...new Set(data.value?.topics.map((topic) => topic.area))].map((area) => ({
  key: area ?? "none", icon: area ? AREA_ICON[area] : CircleDashed, color: area ? AREA_VAR[area] : "var(--muted-foreground)",
  works: sum(data.value!.topics.filter((topic) => topic.area === area)),
})));
</script>

<template>
  <article class="flex flex-col gap-8">
    <PageHeader :title="t('pages.topics')" :description="t(isPhone ? 'topics.lead' : 'topics.mapNote')">
      <template #breadcrumb><PageCrumbs :current="t('nav.topics')" /></template>
      <template v-if="!isPhone && areas.length" #meta>
        <ul :aria-label="t('areas.legend')" class="flex flex-wrap gap-x-6 gap-y-2">
          <li v-for="area in areas" :key="area.key" class="flex items-center gap-2">
            <component :is="area.icon" aria-hidden="true" :style="{ color: area.color }" />
            <span><span class="font-medium text-foreground">{{ t(`areas.${area.key}`) }}</span> <span class="tabular-nums">{{ t("topics.size", area.works) }}</span></span>
          </li>
        </ul>
      </template>
    </PageHeader>

    <PageState :state="state" @retry="reload" />
    <section v-if="state === 'ready' && data" :aria-label="t('topics.map')" class="flex flex-col gap-12 tablet:pt-6">
      <TopicMap :points="data.map.points" :topics="data.topics" />
      <p class="text-body-sm text-muted-foreground">
        {{ t("topics.mapCount", { shown: number(inTopics), total: number(data.map.works) }) }} {{ t("topics.listNote") }}
      </p>
    </section>
  </article>
</template>
