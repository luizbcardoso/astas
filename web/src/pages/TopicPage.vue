<script setup lang="ts">
import { ArrowUpRight } from "@lucide/vue";
import { computed, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { api } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import AreaSeal from "@/components/AreaSeal.vue";
import ArticleList from "@/components/ArticleList.vue";
import FacetFlow from "@/components/FacetFlow.vue";
import OpenAlexPath from "@/components/OpenAlexPath.vue";
import PageCrumbs from "@/components/PageCrumbs.vue";
import PageState from "@/components/PageState.vue";
import SdgList from "@/components/SdgList.vue";
import TopicEvolution from "@/components/TopicEvolution.vue";
import WordCloud from "@/components/WordCloud.vue";
import WorkItem from "@/components/WorkItem.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useResource } from "@/composables/useResource";
import { Button } from "@/ui/button";
import { PageHeader } from "@/ui/page-header";
import { Pagination } from "@/ui/pagination";
import { SectionHeader } from "@/ui/section-header";

const { t, slug, to, text, language } = useDashboard();
const route = useRoute();
const code = computed(() => String(route.params.code).toUpperCase());
const page = ref(1);
watch(code, () => (page.value = 1));
const { data, state, reload } = useResource(() => [slug.value, code.value, page.value], () => api.topic(slug.value, code.value, page.value));
const { data: map } = useResource(slug, () => api.map(slug.value));
const { data: list } = useResource(slug, () => api.topics(slug.value));
const shown = computed(() => state.value === "ready" || (state.value === "loading" && data.value?.code === code.value));
const label = computed(() => text(data.value?.label));
const lineAi = computed(() => data.value?.lines.lines.reduce((sum, line) => sum + line.ai, 0) ?? 0);
const facets = computed(() => (["nanosystem", "application"] as const)
  .map((kind) => ({ kind, items: (data.value?.facets[kind] ?? []).map((item) => ({ name: t(`facets.values.${item.key}`, item.value), works: item.works })) }))
  .filter((facet) => facet.items.length));

const keywords = computed(() => data.value?.keywords?.[language.value === "en" ? "en" : "pt"] ?? []);

const VAGUE = ["no_specific_nanosystem", "other_nanomaterial"];
const summary = computed(() => {
  const [nanosystem, application] = (["nanosystem", "application"] as const).map((kind) => {
    const most = data.value?.facets[kind].find((item) => !VAGUE.includes(item.key));
    const name = most && t(`facets.values.${most.key}`, most.value);
    return name && name[0].toLowerCase() + name.slice(1);
  });
  return nanosystem && application ? t("topics.about", { nanosystem, application }) : "";
});

const NEAR = 3;
const near = computed(() => {
  const middle = (of: string) => {
    const points = map.value?.points.filter((point) => point.code === of) ?? [];
    return points.length ? { x: points.reduce((sum, point) => sum + point.x, 0) / points.length, y: points.reduce((sum, point) => sum + point.y, 0) / points.length } : undefined;
  };
  const here = middle(code.value);
  if (!here) return [];
  return (list.value?.topics ?? []).filter((topic) => topic.code !== code.value)
    .flatMap((topic) => {
      const there = middle(topic.code);
      return there ? [{ ...topic, distance: Math.hypot(there.x - here.x, there.y - here.y) }] : [];
    })
    .sort((a, b) => a.distance - b.distance).slice(0, NEAR);
});
</script>

<template>
  <article class="flex flex-col gap-14">
    <PageCrumbs v-if="!shown" parent="topics" :current="code" />

    <PageState v-if="!shown" :state="state" @retry="reload" />
    <template v-if="shown && data">
      <div class="grid items-center gap-x-12 gap-y-6 desktop:grid-cols-[minmax(0,1fr)_26rem]">
        <PageHeader :title="label.text" :lang="label.lang" :bordered="false" class="[&_h1]:max-w-3xl [&_h1]:text-pretty">
          <template #breadcrumb><PageCrumbs parent="topics" :current="code" :lang="language" /></template>
          <template v-if="data.area" #avatar><AreaSeal :area="data.area" class="size-14" /></template>
          <template #meta>
            <span :lang="language">{{ t("topics.size", data.works) }}</span>
            <span v-if="data.area" :lang="language">{{ t(`areas.${data.area}`) }}</span>
            <span :lang="language">{{ t("topics.aiName") }}</span>
          </template>
          <p v-if="summary" class="max-w-prose text-body-lg text-pretty" :lang="language">{{ summary }}</p>
        </PageHeader>
        <figure v-if="keywords.length" class="flex flex-col gap-2 max-desktop:max-w-md">
          <WordCloud :words="keywords" :area="data.area" />
          <figcaption class="text-center text-balance text-caption text-muted-foreground">{{ t("topics.keywords") }}</figcaption>
        </figure>
      </div>

      <section v-if="data.trend.periods.length" class="flex flex-col gap-6 border-t border-border pt-10">
        <SectionHeader :title="t('topics.evolution')" :description="t('topics.evolutionNote')" :bordered="false" class="max-w-prose" />
        <TopicEvolution :topic="data" />
        <p class="max-w-prose text-body-sm text-pretty text-muted-foreground">{{ t("topics.coverage", { year: data.trend.last_year ?? "—" }) }}</p>
      </section>

      <section v-if="facets.length" class="flex flex-col gap-6 border-t border-border pt-10">
        <SectionHeader :title="t('facets.title')" :description="t('facets.note')" :bordered="false" class="max-w-prose" />
        <FacetFlow :works="data.works" :facets="facets" />
      </section>

      <section class="flex flex-col gap-3 border-t border-border pt-10">
        <SectionHeader :title="t('topics.worksOf', { n: data.total })" :bordered="false" />
        <ul>
          <WorkItem v-for="(work, index) in data.items" :key="work.id" :work="work" :same-year="index > 0 && work.year === data.items[index - 1].year" hide-topic />
        </ul>
        <Pagination v-if="data.total > data.page_size" v-model="page" :total="data.total" :items-per-page="data.page_size" variant="spread" />
      </section>

      <div class="grid gap-x-12 gap-y-14 border-t border-border pt-10 desktop:grid-cols-2">
        <section v-if="data.lines.lines.some((line) => line.works)" class="flex flex-col gap-6">
          <SectionHeader :title="t('lines.title')" :description="t('lines.topicNote')" :bordered="false" />
          <ul class="-mx-3 -mt-2 flex flex-col">
            <li v-for="line in data.lines.lines.filter((item) => item.works)" :key="line.id" class="flex">
              <RouterLink :to="to('works', {}, { line: line.id, topic: data.code })" class="flex flex-1 flex-col gap-0.5 rounded-lg px-3 py-2 outline-none transition-colors duration-75 hover:bg-foreground/[0.07] focus-visible:ring-2 focus-visible:ring-ring">
                <span class="text-body-sm font-medium text-pretty" :lang="text(line.label).lang">{{ text(line.label).text }}</span>
                <span class="text-body-sm text-muted-foreground tabular-nums">{{ t("topics.size", line.works) }}</span>
              </RouterLink>
            </li>
          </ul>
          <div v-if="lineAi || data.lines.none.works" class="flex flex-col gap-1 text-body-sm text-pretty text-muted-foreground">
            <p v-if="data.lines.none.works">{{ t("lines.none", data.lines.none.works) }}</p>
            <p v-if="lineAi">{{ t("lines.ai", lineAi) }}</p>
          </div>
        </section>
        <section class="flex flex-col items-start gap-6">
          <SectionHeader :title="t('topics.sdgs')" :description="data.sdgs.length ? t('topics.sdgsNote') : t('topics.noSdgs')" :bordered="false" />
          <SdgList v-if="data.sdgs.length" :sdgs="data.sdgs" :topic="data.code" class="-mx-3 -mt-2" />
          <Button as-child variant="outline"><RouterLink :to="to('method')">{{ t("sdg.how") }}<ArrowUpRight aria-hidden="true" /></RouterLink></Button>
        </section>
      </div>

      <div class="grid gap-x-12 gap-y-14 border-t border-border pt-10 desktop:grid-cols-2">
        <section id="world" class="flex flex-col gap-6">
          <SectionHeader :title="t('topics.world')" :description="t('topics.worldNote')" :bordered="false" />
          <ul class="flex flex-col gap-5">
            <li v-for="item in data.openalex" :key="item.path.join()"><OpenAlexPath :path="item.path" :works="item.works" /></li>
          </ul>
        </section>
        <section class="flex flex-col gap-3">
          <SectionHeader :title="t('topics.literature')" :description="data.literature.length ? t('topics.literatureNote') : t('topics.noLiterature')" :bordered="false" />
          <ArticleList v-if="data.literature.length" :items="data.literature" />
        </section>
      </div>

      <section v-if="near.length" class="flex flex-col gap-4 border-t border-border pt-10">
        <SectionHeader :title="t('topics.near')" :description="t('topics.nearNote')" :bordered="false" />
        <ul class="grid gap-4 tablet:grid-cols-3">
          <li v-for="topic in near" :key="topic.code" class="flex" :style="{ '--tone': topic.area ? AREA_VAR[topic.area] : 'var(--muted-foreground)' }">
            <RouterLink :to="to('topic', { code: topic.code })" class="relative isolate flex flex-1 tablet:min-h-36 flex-col justify-between gap-4 overflow-hidden rounded-xl bg-[color-mix(in_oklab,var(--tone)_24%,var(--background))] p-5 pr-24 outline-none transition-colors duration-75 hover:bg-[color-mix(in_oklab,var(--tone)_32%,var(--background))] focus-visible:ring-2 focus-visible:ring-ring">
              <component :is="AREA_ICON[topic.area]" v-if="topic.area" aria-hidden="true" class="absolute -right-6 -bottom-6 -z-10 size-32 text-(--tone) opacity-35" />
              <span class="text-body-md font-medium text-pretty" :lang="text(topic.label).lang">{{ text(topic.label).text }}</span>
              <span class="text-body-sm tabular-nums">{{ t("topics.size", topic.works) }}</span>
            </RouterLink>
          </li>
        </ul>
      </section>
    </template>
  </article>
</template>
