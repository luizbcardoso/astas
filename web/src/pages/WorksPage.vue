<script setup lang="ts">
import { SearchX, SlidersHorizontal } from "@lucide/vue";
import { computed, inject, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "@/api";
import InviteLink from "@/components/InviteLink.vue";
import PageState from "@/components/PageState.vue";
import SearchForm from "@/components/SearchForm.vue";
import TopicTag from "@/components/TopicTag.vue";
import WorkItem from "@/components/WorkItem.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { useResource } from "@/composables/useResource";
import { PROGRAM } from "@/program";
import { Button } from "@/ui/button";
import { Col, Grid } from "@/ui/grid";
import { Card } from "@/ui/card";
import { EmptyState } from "@/ui/empty-state";
import { PageHeader } from "@/ui/page-header";
import { Pagination } from "@/ui/pagination";
import { BarList } from "@/charts/bar-list";
import { Select } from "@/ui/select";
import { Sheet, SheetClose, SheetContent, SheetFooter, SheetHeader, SheetTrigger } from "@/ui/sheet";

/** Filters live in the URL, so a search can be shared and the back button works. */
const { t, slug, text, number } = useDashboard();
const route = useRoute();
const router = useRouter();
const param = (key: string) => (typeof route.query[key] === "string" ? String(route.query[key]) : "");
const filters = computed(() => ({
  q: param("q"), topic: param("topic"), degree: param("degree"), sdg: param("sdg"), line: param("line"),
  year_from: param("year_from"), year_to: param("year_to"), page: Number(param("page")) || 1,
}));
const program = inject(PROGRAM);
const overview = useResource(slug, () => api.overview(slug.value));
const { data, state, reload } = useResource(() => JSON.stringify(filters.value), () => api.works(slug.value, filters.value));
const topicsLoad = useResource(slug, () => api.topics(slug.value));

/** The empty state's action: a search with no result drops the words first, otherwise every filter. */
function clear() {
  router.replace({ query: filters.value.q ? { ...route.query, q: undefined, page: undefined } : (route.query.lang ? { lang: route.query.lang } : {}) });
}
function clearFilters() {
  router.replace({ query: { ...(route.query.lang ? { lang: route.query.lang } : {}), ...(filters.value.q ? { q: filters.value.q } : {}) } });
}
const whereOf = (code: string) => data.value?.topics.find((item) => item.code === code);

function update(key: string, value: string | number | undefined) {
  const query = { ...route.query, [key]: value || undefined, ...(key === "page" ? {} : { page: undefined }) };
  router.replace({ query });
}

const topicOptions = computed(() => [
  { value: "all", label: t("works.anyTopic") },
  ...(topicsLoad.data.value?.topics ?? [])
    .slice()
    .sort((a, b) => a.code.localeCompare(b.code))
    .map((topic) => ({ value: topic.code, label: `${topic.code} · ${text(topic.label).text}` })),
]);
const degreeOptions = computed(() => [
  { value: "all", label: t("works.degree.all") },
  { value: "master", label: t("works.degree.master") },
  { value: "doctorate", label: t("works.degree.doctorate") },
]);
const sdgOptions = computed(() => [
  { value: "all", label: t("works.anySdg") },
  ...(overview.data.value?.sdgs ?? []).slice().sort((a, b) => a.id - b.id)
    .map((sdg) => ({ value: String(sdg.id), label: t("sdg.tag", { id: sdg.id, name: text(sdg.short).text }) })),
]);
const lineOptions = computed(() => [
  { value: "all", label: t("works.anyLine") },
  ...(overview.data.value?.lines.lines ?? []).map((line) => ({ value: String(line.id), label: text(line.label).text })),
]);
const years = computed(() => {
  const stats = overview.data.value?.stats;
  if (!stats?.first_year || !stats.last_year) return [];
  return Array.from({ length: stats.last_year - stats.first_year + 1 }, (_, i) => String(stats.first_year! + i));
});
const yearOptions = (none: string) => [{ value: "all", label: none }, ...years.value.map((year) => ({ value: year, label: year }))];
const partial = (work: { matched: number; missing: string[] }) =>
  data.value && data.value.terms.length > 1 && work.missing.length
    ? t("works.partial", { n: work.matched, of: data.value.terms.length, missing: work.missing.join(", ") }) : undefined;

/** Phones: the filters live in a Sheet behind one button, so the results start near the top. */
const isPhone = useMediaQuery("(max-width: 767.98px)");
const active = computed(() => ["topic", "degree", "sdg", "line", "year_from", "year_to"].filter((key) => param(key)).length);
const allTopics = ref(false);
const TOPIC_ROWS = 5;
const selects = computed(() => [
  { id: "filtro-topico", label: t("works.topicFilter"), options: topicOptions.value, key: "topic" },
  { id: "filtro-tipo", label: t("works.degreeFilter"), options: degreeOptions.value, key: "degree" },
  { id: "filtro-ods", label: t("works.sdgFilter"), options: sdgOptions.value, key: "sdg" },
  ...(lineOptions.value.length > 1 ? [{ id: "filtro-linha", label: t("works.lineFilter"), options: lineOptions.value, key: "line" }] : []),
  { id: "filtro-de", label: t("works.yearFrom"), options: yearOptions(t("works.anyYear")), key: "year_from" },
  { id: "filtro-ate", label: t("works.yearTo"), options: yearOptions(t("works.anyYear")), key: "year_to" },
].map((item) => ({
  ...item,
  value: param(item.key) || "all",
  set: (value: unknown) => update(item.key, value === "all" ? undefined : String(value)),
})));
const page = computed({ get: () => filters.value.page, set: (value: number) => update("page", value > 1 ? value : undefined) });
</script>

<template>
  <article class="flex flex-col gap-8">
    <PageHeader :title="t('pages.works')" :description="t('works.lead')" :bordered="false" />

    <SearchForm :initial="filters.q" />

    <!-- Desktop: the filters and the topics of the search in a side column (4 of 12), the results in 8 of 12, so a
         title runs about 80 characters a line; below 1280 px the same blocks stack in this order. -->
    <Grid class="items-start gap-y-8">
      <Col as="aside" :aria-label="t('works.filters')" class="col-span-4 flex flex-col gap-8 tablet:col-span-6 desktop:col-span-4">
        <Sheet v-if="isPhone">
          <SheetTrigger as-child>
            <Button variant="outline" class="self-start" :icon-leading="SlidersHorizontal">
              {{ active ? t("works.filtersActive", { n: active }) : t("works.filters") }}
            </Button>
          </SheetTrigger>
          <SheetContent side="bottom" :title="t('works.filters')" class="max-h-[85vh] overflow-y-auto">
            <SheetHeader>
              <p aria-hidden="true" class="text-heading-6 font-semibold">{{ t("works.filters") }}</p>
            </SheetHeader>
            <div class="flex flex-col gap-4">
              <template v-for="item in selects" :key="item.id">
                <Select :id="item.id" :label="item.label" :options="item.options" :model-value="item.value" @update:model-value="item.set" />
              </template>
            </div>
            <SheetFooter>
              <SheetClose as-child>
                <Button class="w-full">{{ t("works.showResults", { n: number(data?.total ?? 0) }) }}</Button>
              </SheetClose>
            </SheetFooter>
          </SheetContent>
        </Sheet>
        <div v-else class="grid grid-cols-2 gap-4 desktop:grid-cols-1">
          <template v-for="item in selects" :key="item.id">
            <Select :id="item.id" :label="item.label" :options="item.options" :model-value="item.value" @update:model-value="item.set" />
          </template>
          <Button v-if="active" variant="link" class="col-span-2 justify-self-start px-0 desktop:col-span-1" @click="clearFilters">{{ t("works.clearFilters") }}</Button>
        </div>
        <template v-if="state === 'ready' && data">
          <section v-if="filters.q && data.topics.length" class="flex flex-col gap-3" aria-labelledby="where">
            <h2 id="where" class="text-heading-6 font-semibold">
              {{ data.terms.length > 1 ? t("works.whereWords") : t("works.whereTerm", { q: filters.q }) }}
            </h2>
            <BarList :items="(allTopics ? data.topics : data.topics.slice(0, TOPIC_ROWS)).map((item) => ({ name: item.code, value: item.works }))" :value-format="number">
              <template #name="{ item }">
                <span class="flex flex-col whitespace-normal">
                  <TopicTag :code="item.name" :label="whereOf(item.name)?.label" underline />
                  <span v-if="data.terms.length > 1" class="text-body-sm text-muted-foreground tabular-nums">{{ t("works.withAll", { n: whereOf(item.name)?.all_terms ?? 0 }, whereOf(item.name)?.all_terms ?? 0) }}</span>
                </span>
              </template>
            </BarList>
            <Button v-if="data.topics.length > TOPIC_ROWS" variant="link" class="self-start px-0" :aria-expanded="allTopics" @click="allTopics = !allTopics">
              {{ allTopics ? t("works.fewerTopics") : t("works.allTopicsShown", { n: data.topics.length }) }}
            </Button>
          </section>
        </template>
      </Col>

      <Col class="col-span-4 flex flex-col gap-8 tablet:col-span-6 desktop:col-span-8">
        <PageState :state="state" @retry="reload" />
        <template v-if="state === 'ready' && data">
          <section class="flex flex-col gap-2" aria-labelledby="results">
            <h2 v-if="data.total" id="results" class="text-heading-6 font-semibold" aria-live="polite">{{ t("works.results", { n: number(data.total) }, data.total) }}</h2>
            <h2 v-else id="results" class="sr-only" aria-live="polite">{{ t("works.results", { n: 0 }, 0) }}</h2>
            <p v-if="data.terms.length > 1 && data.total" class="text-body-sm text-muted-foreground">
              {{ t("works.allTerms", { n: number(data.all_terms), terms: data.terms.join(", ") }, data.all_terms) }}
            </p>
            <ul v-if="data.items.length">
              <WorkItem v-for="work in data.items" :key="work.id" :work="work" :note="partial(work)" show-missing-topic />
            </ul>
            <EmptyState v-else :title="t('works.emptyTitle')" :description="filters.q ? t('works.emptySearch') : t('works.emptyText')" bordered>
              <template #icon><SearchX aria-hidden="true" /></template>
              <template v-if="filters.q || active" #action>
                <Button variant="outline" @click="clear">{{ filters.q ? t("works.clearSearch") : t("works.clearFilters") }}</Button>
              </template>
            </EmptyState>
            <Pagination v-if="data.total > data.page_size" v-model="page" :total="data.total" :items-per-page="data.page_size" variant="spread" class="mt-4" />
          </section>
          <Card v-if="filters.q && program?.survey_url" class="flex flex-col items-start gap-3 p-5">
            <p class="max-w-prose text-body-md">{{ t("works.inviteSearch") }}</p>
            <InviteLink :href="program.survey_url" />
          </Card>
        </template>
      </Col>
    </Grid>
  </article>
</template>
