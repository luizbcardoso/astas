<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { api } from "@/api";
import ArticleList from "@/components/ArticleList.vue";
import InviteLink from "@/components/InviteLink.vue";
import OpenAlexPath from "@/components/OpenAlexPath.vue";
import SdgBars from "@/components/SdgBars.vue";
import PageState from "@/components/PageState.vue";
import WorkItem from "@/components/WorkItem.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { TREND_COLUMNS, useTrend, type TrendColumn } from "@/composables/useTrend";
import { useResource } from "@/composables/useResource";
import { inject } from "vue";
import { PROGRAM } from "@/program";
import { AREA_VAR } from "@/areas";
import { BarList } from "@/charts/bar-list";
import { SOFT_DARK } from "@/notice";
import { Alert } from "@/ui/alert";
import { Badge } from "@/ui/badge";
import { Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator } from "@/ui/breadcrumb";
import { Card } from "@/ui/card";
import { PageHeader } from "@/ui/page-header";
import { Pagination } from "@/ui/pagination";
import { SectionHeader } from "@/ui/section-header";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

const { t, slug, to, text, number, percent, language } = useDashboard();
const route = useRoute();
const program = inject(PROGRAM);
const code = computed(() => String(route.params.code).toUpperCase());
const page = ref(1);
watch(code, () => (page.value = 1));
const { data, state, reload } = useResource(() => [slug.value, code.value, page.value], () => api.topic(slug.value, code.value, page.value));
const label = computed(() => text(data.value?.label));
const lineAi = computed(() => data.value?.lines.lines.reduce((sum, line) => sum + line.ai, 0) ?? 0);
const facetItems = (kind: "nanosystem" | "application") =>
  (data.value?.facets[kind] ?? []).map((item) => ({ name: t(`facets.values.${item.key}`, item.value), value: item.works }));

const { share, change: trendChange, columnName } = useTrend();
const change = (key: TrendColumn) => trendChange(data.value?.trend.periods ?? [], key);
const columns = TREND_COLUMNS;
const isPhone = useMediaQuery("(max-width: 767.98px)");
</script>

<template>
  <article class="flex flex-col gap-10">
    <Breadcrumb>
      <BreadcrumbList>
        <BreadcrumbItem>
          <BreadcrumbLink as-child><RouterLink :to="to('topics')" class="inline-flex items-center">{{ t("pages.topics") }}</RouterLink></BreadcrumbLink>
        </BreadcrumbItem>
        <BreadcrumbSeparator />
        <BreadcrumbItem><BreadcrumbPage>{{ code }}</BreadcrumbPage></BreadcrumbItem>
      </BreadcrumbList>
    </Breadcrumb>

    <PageState :state="state" @retry="reload" />
    <template v-if="state === 'ready' && data">
      <PageHeader :title="label.text" :lang="label.lang" :bordered="false" class="max-w-3xl">
        <template #avatar>
          <p class="flex items-center gap-2 text-heading-4 font-semibold tabular-nums tablet:text-heading-3" :lang="language">
            <span v-if="data.area" aria-hidden="true" class="size-3 rounded-full" :style="{ backgroundColor: AREA_VAR[data.area] }" />{{ data.code }}
          </p>
        </template>
        <template #meta>
          <span :lang="language">{{ t("topics.size", data.works) }}</span>
          <span v-if="data.area" :lang="language">{{ t(`areas.${data.area}`) }}</span>
          <Badge variant="soft" intent="neutral" :lang="language">{{ t("topics.ai") }}</Badge>
        </template>
      </PageHeader>

      <section class="flex flex-col gap-3">
        <SectionHeader :title="t('topics.terms')" :description="t('topics.termsNote')" :bordered="false" />
        <ul class="flex flex-wrap gap-2" lang="en">
          <li v-for="term in data.terms" :key="term"><Badge variant="modern" intent="neutral">{{ term.replaceAll("_", " ") }}</Badge></li>
        </ul>
      </section>

      <section class="flex flex-col gap-3">
        <SectionHeader :title="t('topics.evolution')" :bordered="false" />
        <dl v-if="isPhone" class="flex flex-col gap-2">
          <div v-for="cell in data.periods" :key="cell.period" class="flex flex-wrap justify-between gap-x-4 border-b border-border py-2 text-body-sm last:border-b-0">
            <dt class="tabular-nums">{{ cell.period }}</dt>
            <dd class="tabular-nums">{{ t("topics.size", cell.works) }} · {{ percent(cell.share) }}</dd>
          </div>
        </dl>
        <div v-else class="overflow-x-auto">
          <Table class="min-w-[20rem] max-w-xl">
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{{ t("topics.period") }}</TableHead>
                <TableHead scope="col" class="text-right">{{ t("topics.worksCol") }}</TableHead>
                <TableHead scope="col" class="text-right">{{ t("topics.shareCol") }}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow v-for="cell in data.periods" :key="cell.period">
                <TableHead scope="row" class="font-normal text-foreground tabular-nums">{{ cell.period }}</TableHead>
                <TableCell class="text-right tabular-nums">{{ number(cell.works) }}</TableCell>
                <TableCell class="text-right tabular-nums">{{ percent(cell.share) }}</TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
      </section>

      <section v-if="data.facets.nanosystem.length || data.facets.application.length" class="flex flex-col gap-4">
        <SectionHeader :title="t('facets.title')" :description="t('facets.note')" :bordered="false" />
        <div class="grid grid-cols-1 gap-8 tablet:grid-cols-2">
          <div v-for="kind in (['nanosystem', 'application'] as const)" :key="kind" class="flex min-w-0 flex-col gap-3">
            <h3 class="text-body-md font-semibold">{{ t(`facets.${kind}`) }}</h3>
            <BarList :items="facetItems(kind)" :value-format="number">
              <template #name="{ item }"><span class="block whitespace-normal text-foreground">{{ item.name }}</span></template>
            </BarList>
          </div>
        </div>
      </section>

      <section v-if="data.lines.lines.length" class="flex flex-col gap-4">
        <SectionHeader :title="t('lines.title')" :description="t('lines.topicNote')" :bordered="false" />
        <BarList :items="data.lines.lines.map((line) => ({ name: text(line.label).text, value: line.works }))" :value-format="number" class="max-w-2xl">
          <template #name="{ item }"><span class="block whitespace-normal text-foreground">{{ item.name }}</span></template>
        </BarList>
        <ul v-if="lineAi || data.lines.none.works" class="flex flex-col gap-1 text-body-sm text-muted-foreground">
          <li v-if="lineAi">{{ t("lines.ai", lineAi) }}</li>
          <li v-if="data.lines.none.works">{{ t("lines.none", data.lines.none.works) }}</li>
        </ul>
      </section>

      <section class="flex flex-col gap-3">
        <SectionHeader :title="t('topics.sdgs')" :description="t('topics.sdgsNote')" :bordered="false" />
        <SdgBars v-if="data.sdgs.length" :sdgs="data.sdgs" :topic="data.code" />
        <p v-else class="text-body-sm text-muted-foreground">{{ t("topics.noSdgs") }}</p>
      </section>

      <section id="world" class="flex flex-col gap-4">
        <SectionHeader :title="t('topics.world')" :description="t('topics.worldNote')" :bordered="false" />
        <ul class="flex flex-col gap-3">
          <li v-for="item in data.openalex" :key="item.path.join()"><OpenAlexPath :path="item.path" :works="item.works" /></li>
        </ul>
        <SectionHeader as="h3" :title="t('topics.trend')" :description="t('topics.trendNote')" :bordered="false" class="mt-4" />
        <ul v-if="isPhone" class="flex flex-col gap-3">
          <li v-for="row in data.trend.periods" :key="row.period">
            <Card class="flex flex-col gap-2 p-4">
              <p class="text-body-sm font-medium tabular-nums">{{ row.period }}</p>
              <dl class="grid grid-cols-1 gap-1 text-body-sm min-[320px]:grid-cols-3">
                <div v-for="key in columns" :key="key" class="flex justify-between gap-2 min-[320px]:flex-col min-[320px]:justify-start">
                  <dt class="text-muted-foreground">{{ columnName(key) }}</dt>
                  <dd class="tabular-nums">{{ key === "program" ? percent(row.program) : share(row[key]) }}</dd>
                </div>
              </dl>
            </Card>
          </li>
          <li>
            <Card class="flex flex-col gap-2 p-4">
              <p class="text-body-sm font-medium">{{ t("topics.trendChange", { first: data.trend.periods[0]?.period, last: data.trend.periods[data.trend.periods.length - 1]?.period }) }}</p>
              <dl class="grid grid-cols-1 gap-1 text-body-sm">
                <div v-for="key in columns" :key="key" class="flex justify-between gap-2">
                  <dt class="text-muted-foreground">{{ columnName(key) }}</dt>
                  <dd class="font-medium whitespace-nowrap">{{ change(key) }}</dd>
                </div>
              </dl>
            </Card>
          </li>
        </ul>
        <div v-else class="overflow-x-auto">
          <Table class="max-w-2xl">
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{{ t("topics.period") }}</TableHead>
                <TableHead v-for="key in columns" :key="key" scope="col" class="text-right">{{ columnName(key) }}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow v-for="row in data.trend.periods" :key="row.period">
                <TableHead scope="row" class="font-normal text-foreground tabular-nums">{{ row.period }}</TableHead>
                <TableCell v-for="key in columns" :key="key" class="text-right tabular-nums">{{ key === "program" ? percent(row.program) : share(row[key]) }}</TableCell>
              </TableRow>
              <TableRow>
                <TableHead scope="row" class="font-medium">{{ t("topics.trendChange", { first: data.trend.periods[0]?.period, last: data.trend.periods[data.trend.periods.length - 1]?.period }) }}</TableHead>
                <TableCell v-for="key in columns" :key="key" class="text-right font-medium whitespace-nowrap">{{ change(key) }}</TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
        <p class="max-w-prose text-body-sm text-muted-foreground">
          {{ t("topics.footprint") }} <span lang="en">{{ data.trend.footprint.map((f) => f.name).join("; ") }}</span>.
        </p>
        <Alert variant="soft" intent="info" :class="[SOFT_DARK.info, 'max-w-prose']">
          {{ t("topics.coverage", { year: data.trend.last_year ?? "—" }) }}
          <RouterLink :to="to('method')" class="underline underline-offset-4">{{ t("sdg.how") }}</RouterLink>
        </Alert>
      </section>

      <section class="flex flex-col gap-3">
        <SectionHeader :title="t('topics.worksOf', { n: data.total })" :bordered="false" />
        <ul>
          <WorkItem v-for="work in data.items" :key="work.id" :work="work" hide-topic />
        </ul>
        <Pagination v-if="data.total > data.page_size" v-model="page" :total="data.total" :items-per-page="data.page_size" variant="spread" />
      </section>

      <section class="flex flex-col gap-2">
        <SectionHeader :title="t('topics.literature')" :description="t('topics.literatureNote')" :bordered="false" />
        <ArticleList v-if="data.literature.length" :items="data.literature" />
        <p v-else class="text-body-sm text-muted-foreground">{{ t("topics.noLiterature") }}</p>
      </section>

      <Card v-if="program?.survey_url" class="flex flex-col items-start gap-3 p-5">
        <p class="max-w-prose text-body-md">{{ t("topics.invite", { code: data.code }) }}</p>
        <InviteLink :href="program.survey_url" />
      </Card>
    </template>
  </article>
</template>
