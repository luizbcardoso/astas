<script setup lang="ts">
import { computed, ref } from "vue";
import { api } from "@/api";
import PageState from "@/components/PageState.vue";
import TopicGrowth from "@/components/TopicGrowth.vue";
import WorksMosaic from "@/components/WorksMosaic.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useResource } from "@/composables/useResource";
import { Button } from "@/ui/button";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";

const { t, slug, to, number, span } = useDashboard();
const { data, state, reload } = useResource(slug, async () => {
  const [world, { topics, periods }] = await Promise.all([api.world(slug.value), api.topics(slug.value)]);
  return { ...world, periods, named: Object.fromEntries(topics.map((topic) => [topic.code, topic])) };
});
const ROWS = 8;
const sparse = computed(() => [...(data.value?.sparse.works ?? [])].sort((a, b) => a.world - b.world));
const all = ref(false);
// No OpenAlex series yet (the trends job has not run for this program): one plain notice instead of empty counts
const trends = computed(() => !!data.value && (data.value.sparse.checked > 0 || data.value.sparse.last_year !== null));
</script>

<template>
  <article class="flex flex-col gap-16">
    <PageHeader :title="t('pages.world')" :description="t('world.lead')" :bordered="false">
      <template v-if="data" #meta>
        <p>{{ trends ? t("world.coverage", { year: data.sparse.last_year }) : t("world.noTrends") }} <RouterLink :to="to('method')" class="font-semibold text-primary-text transition-opacity hover:opacity-80">{{ t("sdg.how") }}</RouterLink></p>
      </template>
    </PageHeader>

    <PageState :state="state" @retry="reload" />
    <template v-if="state === 'ready' && data">
      <section class="flex flex-col gap-6">
        <SectionHeader :title="t('world.byTopic')" :description="t('world.byTopicNote', span(data.periods))" :bordered="false" class="max-w-prose" />
        <TopicGrowth v-if="trends" :topics="data.topics" :named="data.named" />
        <p v-else class="max-w-prose text-body-sm text-muted-foreground">{{ t("world.noTrends") }}</p>
      </section>

      <section class="flex flex-col gap-6">
        <SectionHeader :title="t('world.where')" :description="t('world.classified', { n: number(data.classified) })" :bordered="false" class="max-w-prose" />
        <WorksMosaic :domains="data.domains" :fields="data.fields" :total="data.classified" />
      </section>

      <section class="flex flex-col gap-4">
        <SectionHeader :title="t('world.sparse')" :description="trends ? t('world.sparseNote', { threshold: number(data.sparse.threshold), window: data.sparse.window, checked: number(data.sparse.checked), n: number(sparse.length) }) : undefined" :bordered="false" class="max-w-prose" />
        <p v-if="!trends" class="max-w-prose text-body-sm text-muted-foreground">{{ t("world.noTrends") }}</p>
        <template v-else-if="sparse.length">
          <ul class="border-t border-border">
            <li v-for="work in all ? sparse : sparse.slice(0, ROWS)" :key="work.id" class="border-b border-border last:border-b-0">
              <div class="relative my-1.5 grid gap-x-6 gap-y-1 rounded-lg p-3 transition-colors duration-75 hover:bg-foreground/[0.07] tablet:grid-cols-[4rem_minmax(0,1fr)_auto]">
                <p class="text-body-md font-medium text-muted-foreground tabular-nums">{{ work.year }}</p>
                <div class="min-w-0">
                  <RouterLink :to="to('work', { id: work.id })" lang="pt-BR" class="text-body-md font-semibold text-foreground outline-none after:absolute after:inset-0 after:rounded-lg hover:text-primary-text focus-visible:after:ring-2 focus-visible:after:ring-ring">{{ work.title }}</RouterLink>
                  <p class="mt-1 text-body-sm text-muted-foreground" lang="en">{{ work.topic }}</p>
                </div>
                <p class="text-body-sm text-muted-foreground tablet:text-right"><span class="text-body-md font-semibold text-foreground tabular-nums">{{ number(work.world) }}</span> {{ t("world.worldCount", work.world) }}</p>
              </div>
            </li>
          </ul>
          <Button v-if="sparse.length > ROWS" variant="outline" class="self-start" :aria-expanded="all" @click="all = !all">{{ all ? t("works.less") : t("works.showAll", { n: number(sparse.length) }) }}</Button>
        </template>
        <p v-else class="text-body-sm text-muted-foreground">{{ t("world.noSparse") }}</p>
      </section>
    </template>
  </article>
</template>
