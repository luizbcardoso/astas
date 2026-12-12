<script setup lang="ts">
import { SearchX, SlidersHorizontal, X } from "@lucide/vue";
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "@/api";
import FacetGroup from "@/components/FacetGroup.vue";
import PageCrumbs from "@/components/PageCrumbs.vue";
import PageState from "@/components/PageState.vue";
import SearchForm from "@/components/SearchForm.vue";
import WorkItem from "@/components/WorkItem.vue";
import YearFilter from "@/components/YearFilter.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { useResource } from "@/composables/useResource";
import { Button } from "@/ui/button";
import { EmptyState } from "@/ui/empty-state";
import { Col, Grid } from "@/ui/grid";
import { PageHeader } from "@/ui/page-header";
import { Pagination } from "@/ui/pagination";
import { Sheet, SheetClose, SheetContent, SheetFooter, SheetHeader, SheetTrigger } from "@/ui/sheet";

const FACETS = ["topic", "degree", "line", "sdg"] as const;
type FacetKey = (typeof FACETS)[number];
const { t, slug, text, number, degree } = useDashboard();
const route = useRoute();
const router = useRouter();
const params = (key: string) => [route.query[key]].flat().filter((value): value is string => Boolean(value));
const param = (key: string) => params(key)[0] ?? "";
const chosen = computed(() => Object.fromEntries(FACETS.map((key) => [key, params(key)])) as Record<FacetKey, string[]>);
const filters = computed(() => ({ q: param("q"), ...chosen.value, year_from: param("year_from"), year_to: param("year_to"), page: Number(param("page")) || 1 }));
const { data: overview } = useResource(slug, () => api.overview(slug.value));
const { data, state, reload } = useResource(() => JSON.stringify(filters.value), () => api.works(slug.value, filters.value));

const set = (query: Record<string, string | number | string[] | undefined>) => router.replace({ query: { ...route.query, page: undefined, ...query } });
const toggle = (key: FacetKey, value: string) =>
  set({ [key]: chosen.value[key].includes(value) ? chosen.value[key].filter((item) => item !== value) : [...chosen.value[key], value] });
const setYears = (from?: number, to?: number) => set({ year_from: from, year_to: to });
const clearFilters = () => set({ topic: undefined, degree: undefined, line: undefined, sdg: undefined, year_from: undefined, year_to: undefined });
const clear = () => (filters.value.q ? set({ q: undefined }) : clearFilters());
const page = computed({ get: () => filters.value.page, set: (value: number) => set({ page: value > 1 ? value : undefined }) });

const years = computed(() => (overview.value?.per_year ?? []).map((item) => ({ year: item.year, works: item.master + item.doctorate })));
const groups = computed(() => {
  const all = overview.value;
  const named: Record<FacetKey, { value: string; label: string; lang?: string; code?: string }[]> = {
    topic: (all?.topics ?? []).map((topic) => ({ value: topic.code, code: topic.code, label: text(topic.label).text, lang: text(topic.label).lang })),
    degree: (["master", "doctorate"] as const).map((value) => ({ value, label: degree(value) })),
    line: (all?.lines.lines ?? []).map((line) => ({ value: String(line.id), label: text(line.label).text, lang: text(line.label).lang })),
    sdg: (all?.sdgs ?? []).map((sdg) => ({ value: String(sdg.id), code: t("sdg.code", { id: sdg.id }), label: text(sdg.short).text, lang: text(sdg.short).lang })),
  };
  return FACETS.map((key) => ({
    key, title: t(`works.${key}Filter`),
    options: named[key].map((option) => ({ ...option, works: data.value?.facets[key][option.value] ?? 0 })).sort((a, b) => b.works - a.works),
  }));
});
const applied = computed(() => [
  ...(param("year_from") || param("year_to") ? [{ id: "years", label: yearsName(param("year_from"), param("year_to")), remove: () => setYears() }] : []),
  ...groups.value.flatMap(({ key, options }) => chosen.value[key].map((value) => {
    const option = options.find((item) => item.value === value);
    return { id: key + value, label: [option?.code, option?.label ?? value].filter(Boolean).join(" "), remove: () => toggle(key, value) };
  })),
]);
function yearsName(from: string, to: string) {
  if (from === to) return from;
  return t("works.yearSpan", { from: from || (years.value[0]?.year ?? ""), to: to || (years.value[years.value.length - 1]?.year ?? "") });
}
const partial = (work: { matched: number; missing: string[] }) =>
  data.value && data.value.terms.length > 1 && work.missing.length
    ? t("works.partial", { n: work.matched, of: data.value.terms.length, missing: work.missing.join(", ") }) : undefined;

const isWide = useMediaQuery("(min-width: 1280px)");
</script>

<template>
  <article class="flex flex-col gap-8">
    <PageHeader :title="t('pages.works')" :description="t('works.lead')">
      <template #breadcrumb><PageCrumbs :current="t('nav.works')" /></template>
    </PageHeader>

    <SearchForm :initial="filters.q" class="max-w-none!" />
    <YearFilter
      v-if="years.length > 1 && data" :totals="years" :found="data.facets.year"
      :from="Number(param('year_from')) || undefined" :to="Number(param('year_to')) || undefined" @change="setYears"
    />

    <PageState v-if="!data || state === 'error' || state === 'missing'" :state="state" @retry="reload" />
    <Grid v-else class="items-start gap-y-8" :aria-busy="state === 'loading'">
      <Col v-if="isWide" as="aside" :aria-label="t('works.filters')" class="col-span-3 flex flex-col gap-7">
        <FacetGroup v-for="group in groups" :key="group.key" :title="group.title" :options="group.options" :chosen="chosen[group.key]" @toggle="toggle(group.key, $event)" />
      </Col>

      <Col as="section" class="col-span-4 flex flex-col gap-3 tablet:col-span-6 desktop:col-span-9" aria-labelledby="results">
        <div class="flex min-h-9 flex-wrap items-center justify-between gap-x-6 gap-y-2">
          <h2 id="results" class="text-heading-6 font-semibold" aria-live="polite">{{ t("works.results", { n: number(data.total) }, data.total) }}</h2>
          <Sheet v-if="!isWide">
            <SheetTrigger as-child>
              <Button variant="outline" :icon-leading="SlidersHorizontal">{{ applied.length ? t("works.filtersActive", { n: applied.length }) : t("works.filters") }}</Button>
            </SheetTrigger>
            <SheetContent side="bottom" :title="t('works.filters')" class="max-h-[85vh] overflow-y-auto">
              <SheetHeader>
                <p aria-hidden="true" class="text-heading-6 font-semibold">{{ t("works.filters") }}</p>
              </SheetHeader>
              <div class="grid gap-x-10 gap-y-7 tablet:grid-cols-2">
                <FacetGroup v-for="group in groups" :key="group.key" :title="group.title" :options="group.options" :chosen="chosen[group.key]" @toggle="toggle(group.key, $event)" />
              </div>
              <SheetFooter class="sticky -bottom-5 -mx-5 -mb-5 border-t border-border bg-popover p-5">
                <SheetClose as-child>
                  <Button class="w-full">{{ t("works.showResults", { n: number(data.total) }) }}</Button>
                </SheetClose>
              </SheetFooter>
            </SheetContent>
          </Sheet>
        </div>
        <ul v-if="applied.length" :aria-label="t('works.applied')" class="flex flex-wrap items-center gap-2">
          <li v-for="item in applied" :key="item.id" class="max-w-full">
            <Button variant="outline" size="sm" class="max-w-full" :aria-label="t('works.removeFilter', { name: item.label })" @click="item.remove">
              <span class="max-w-[26ch] truncate">{{ item.label }}</span><X aria-hidden="true" />
            </Button>
          </li>
          <li><Button variant="link" size="sm" @click="clearFilters">{{ t("works.clearFilters") }}</Button></li>
        </ul>
        <p v-if="data.terms.length > 1 && data.total" class="text-body-sm text-muted-foreground">
          {{ t("works.allTerms", { n: number(data.all_terms), terms: data.terms.join(", ") }, data.all_terms) }}
        </p>
        <ul v-if="data.items.length" class="border-t border-border transition-opacity" :class="state === 'loading' && 'opacity-60'">
          <WorkItem
            v-for="(work, index) in data.items" :key="work.id" :work="work" :note="partial(work)" :same-year="index > 0 && data.items[index - 1].year === work.year"
            :hide-topic="chosen.topic.length === 1" show-missing-topic
          />
        </ul>
        <EmptyState v-else :title="t('works.emptyTitle')" :description="filters.q ? t('works.emptySearch') : t('works.emptyText')" bordered>
          <template #icon><SearchX aria-hidden="true" /></template>
          <template v-if="filters.q || applied.length" #action>
            <Button variant="outline" @click="clear">{{ filters.q ? t("works.clearSearch") : t("works.clearFilters") }}</Button>
          </template>
        </EmptyState>
        <Pagination v-if="data.total > data.page_size" v-model="page" :total="data.total" :items-per-page="data.page_size" variant="spread" class="mt-4" />
      </Col>
    </Grid>
  </article>
</template>
