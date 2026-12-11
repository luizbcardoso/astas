<script setup lang="ts">
import { TrendingDown, TrendingUp } from "@lucide/vue";
import { computed, inject, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { api } from "@/api";
import AreaLegend from "@/components/AreaLegend.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import LinesCard from "@/components/LinesCard.vue";
import PageState from "@/components/PageState.vue";
import SdgBars from "@/components/SdgBars.vue";
import SearchForm from "@/components/SearchForm.vue";
import TopicCard from "@/components/TopicCard.vue";
import TopicTag from "@/components/TopicTag.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { useResource } from "@/composables/useResource";
import { BarChart } from "@/charts/bar-chart";
import { DonutChart } from "@/charts/donut-chart";
import { PROGRAM, programArea } from "@/program";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { ChartCard } from "@/ui/chart-card";
import { SectionHeader } from "@/ui/section-header";
import { Separator } from "@/ui/separator";
import { Col, Grid } from "@/ui/grid";
import { Select } from "@/ui/select";
import { Tabs, TabsList, TabsTrigger } from "@/ui/tabs";

const { t, slug, to, text, number, percent } = useDashboard();
const { d } = useI18n();
const program = inject(PROGRAM);
const logo = computed(() => program?.value?.logo);
const { data, state, reload } = useResource(slug, () => api.overview(slug.value));
const isPhone = useMediaQuery("(max-width: 767.98px)");

/** The program's area as the title ("Nanociências"); the lead names the program in full, with its acronym and year. */
const title = computed(() => {
  const name = text(program?.value?.name);
  return { ...name, text: programArea(name.text) };
});
const updated = computed(() => program?.value?.published_at
  ? d(new Date(program.value.published_at), { day: "2-digit", month: "short", year: "numeric" })
  : undefined);
const lead = computed(() => data.value && program?.value
  ? t("home.lead", {
    name: text(program.value.name).text, acronym: program.value.acronym, year: program.value.founded_on?.slice(0, 4) ?? "—",
    works: number(data.value.stats.works), topics: data.value.topics.length, first: data.value.stats.first_year, last: data.value.stats.last_year,
  })
  : undefined);

const degree = ref<"all" | "master" | "doctorate">("all");
const series = computed(() => {
  const all = [
    { key: "master", name: t("works.degree.master") },
    { key: "doctorate", name: t("works.degree.doctorate") },
  ];
  return degree.value === "all" ? all : all.filter((item) => item.key === degree.value);
});

/** On phones the chart opens on the latest period, so the bars stay wide enough to read. */
const period = ref("all");
watch([() => data.value, isPhone], () => {
  if (data.value && isPhone.value && period.value === "all") period.value = data.value.periods[data.value.periods.length - 1];
}, { immediate: true });
const periodOptions = computed(() => [
  { value: "all", label: t("home.allYears") },
  ...(data.value?.periods ?? []).map((name) => ({ value: name, label: name })),
]);
const perYear = computed(() => {
  const rows = data.value?.per_year ?? [];
  if (period.value === "all") return rows;
  const [first, last] = period.value.split("–").map(Number);
  return rows.filter((row) => row.year >= first && row.year <= last);
});

const degrees = computed(() => [
  { name: t("works.degree.master"), works: data.value?.stats.master ?? 0 },
  { name: t("works.degree.doctorate"), works: data.value?.stats.doctorate ?? 0 },
]);
/** One value written under the chart: the busiest year of the shown period; the totals are in the card beside it. */
const yearSummary = computed(() => {
  const rows = perYear.value;
  if (!rows.length) return "";
  const keys = series.value.map((item) => item.key as "master" | "doctorate");
  const total = (row: (typeof rows)[number]) => keys.reduce((sum, key) => sum + row[key], 0);
  const peak = rows.reduce((best, row) => (total(row) > total(best) ? row : best), rows[0]);
  return t("home.yearSummary", { year: peak.year, n: number(total(peak)) });
});
const facts = computed(() => {
  const stats = data.value?.stats;
  if (!stats) return [];
  const share = (n: number) => `${number(n)} (${Math.round((100 * n) / Math.max(stats.works, 1))}%)`;
  return [
    { label: t("home.years"), value: `${stats.first_year}–${stats.last_year}` },
    { label: t("home.advisors"), value: number(stats.advisors) },
    { label: t("home.coSupervised"), value: share(stats.co_supervised) },
    { label: t("home.openAccess"), value: share(stats.open_access) },
  ];
});
const featured = computed(() => data.value?.topics.slice(0, 4) ?? []);
</script>

<template>
  <article class="flex flex-col gap-8">
    <Grid as="header">
      <Col class="col-span-4 flex flex-col tablet:col-span-4 desktop:col-span-9">
        <p v-if="updated" class="mb-2 text-body-sm font-medium text-primary-text">{{ t("home.updated", { date: updated }) }}</p>
        <h1 class="text-heading-1 font-bold tracking-tight text-foreground min-[360px]:text-display-sm" :lang="title.lang">{{ title.text }}</h1>
        <p v-if="lead" class="mt-3 text-body-lg text-muted-foreground">{{ lead }}</p>
        <SearchForm :label="t('search.explore')" class="mt-8" />
      </Col>
      <Col
        v-if="logo?.vertical_on_light && logo.vertical_on_dark"
        class="hidden tablet:col-span-2 tablet:flex tablet:items-start tablet:justify-end desktop:col-span-3"
      >
        <BrandLogo :light="`/${logo.vertical_on_light}`" :dark="`/${logo.vertical_on_dark}`" alt="" :height="160" :width="129" />
      </Col>
    </Grid>
    <Separator />

    <PageState :state="state" @retry="reload" />
    <template v-if="state === 'ready' && data">
      <section :aria-label="t('home.numbers')" class="grid grid-cols-1 items-stretch gap-6 desktop:grid-cols-2">
        <ChartCard :title="t('home.works')" :value="number(data.stats.works)" :heading-level="2">
          <div class="flex flex-wrap items-center gap-x-5 gap-y-4">
            <DonutChart :data="degrees" category="name" value="works" :height="96" :arc-width="11" :legend="false" :value-format="number" class="w-24 shrink-0" />
            <dl class="grid min-w-36 flex-1 grid-cols-[1fr_auto] gap-x-4 gap-y-2 text-body-sm">
              <template v-for="item in degrees" :key="item.name">
                <dt class="text-muted-foreground">{{ item.name }}</dt>
                <dd class="text-right font-medium tabular-nums">{{ number(item.works) }}</dd>
              </template>
            </dl>
          </div>
          <dl class="mt-5 grid grid-cols-1 gap-4 min-[300px]:grid-cols-2 border-t border-border pt-4 text-body-sm">
            <div v-for="item in facts" :key="item.label" class="flex flex-col gap-0.5">
              <dt class="text-muted-foreground">{{ item.label }}</dt>
              <dd class="text-body-lg font-semibold tabular-nums">{{ item.value }}</dd>
            </div>
          </dl>
        </ChartCard>

        <LinesCard v-if="data.lines.lines.length" :lines="data.lines" :periods="data.periods" />

        <ChartCard :title="t('home.perYear')" :heading-level="2" class="desktop:col-span-2">
          <template #actions>
            <Tabs v-model="degree" class="max-w-full">
              <TabsList variant="fill" :aria-label="t('home.degreeFilter')" class="h-auto max-w-full flex-wrap">
                <TabsTrigger value="all" variant="fill">{{ t("works.degree.all") }}</TabsTrigger>
                <TabsTrigger value="master" variant="fill">{{ t("works.degree.master") }}</TabsTrigger>
                <TabsTrigger value="doctorate" variant="fill">{{ t("works.degree.doctorate") }}</TabsTrigger>
              </TabsList>
            </Tabs>
            <Select id="periodo" v-model="period" :options="periodOptions" :aria-label="t('home.periodFilter')" class="w-40" />
          </template>
          <BarChart :data="perYear" x="year" :series="series" :height="240" :value-format="number" />
          <p class="mt-3 text-body-sm text-muted-foreground">{{ yearSummary }}</p>
        </ChartCard>
      </section>

      <section class="flex flex-col gap-4">
        <SectionHeader :title="t('home.featured')" :description="t('home.featuredNote', { first: data.periods[0], last: data.periods[data.periods.length - 1] })" :bordered="false">
          <template #actions>
            <Button as-child variant="link" class="px-0">
              <RouterLink :to="to('topics')">{{ t("home.allTopics", { n: data.topics.length }) }}</RouterLink>
            </Button>
          </template>
          <AreaLegend :areas="featured.map((topic) => topic.area)" />
        </SectionHeader>
        <ul class="grid grid-cols-1 gap-4 tablet:grid-cols-2">
          <li v-for="topic in featured" :key="topic.code">
            <TopicCard :topic="topic" />
          </li>
        </ul>
      </section>

      <section class="flex flex-col gap-4">
        <SectionHeader :title="t('home.changed')" :description="t('home.changedNote', { first: data.periods[0], last: data.periods[data.periods.length - 1] })" :bordered="false" />
        <div class="grid grid-cols-1 gap-4 tablet:grid-cols-2">
          <Card v-for="group in (['grew', 'shrank'] as const)" :key="group" class="flex flex-col p-5">
            <h3 class="flex items-center gap-2 text-body-md font-semibold">
              <component :is="group === 'grew' ? TrendingUp : TrendingDown" aria-hidden="true" class="size-4 text-muted-foreground" />
              {{ t(`home.${group}`) }}
            </h3>
            <ul class="mt-2 flex flex-col">
              <li v-for="topic in data[group]" :key="topic.code" class="grid grid-cols-1 gap-1 border-b border-border py-2 last:border-b-0 tablet:grid-cols-[1fr_auto] tablet:items-center tablet:gap-4">
                <TopicTag :code="topic.code" :label="topic.label" :area="topic.area" underline />
                <p class="pl-[1.125rem] text-body-sm whitespace-nowrap tabular-nums tablet:pl-0 tablet:text-right">
                  <span class="text-muted-foreground">{{ percent(topic.first) }} →</span> <span class="font-semibold">{{ percent(topic.last) }}</span>
                </p>
              </li>
            </ul>
          </Card>
        </div>
      </section>

      <section class="flex flex-col gap-4">
        <SectionHeader :title="t('home.sdgs')" :description="t('home.sdgsNote', { n: number(data.stats.with_sdg), total: number(data.stats.works) })" :bordered="false">
          <template #actions>
            <Button as-child variant="link" class="px-0">
              <RouterLink :to="to('method')">{{ t("sdg.how") }}</RouterLink>
            </Button>
          </template>
        </SectionHeader>
        <SdgBars v-if="data.sdgs.length" :sdgs="data.sdgs" />
        <p v-else class="text-body-sm text-muted-foreground">{{ t("home.noSdgs") }}</p>
      </section>
    </template>
  </article>
</template>
