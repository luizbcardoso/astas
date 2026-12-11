<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { admin, AdminError, type OpenAlexStatus } from "@/admin/api";
import JobCard from "@/admin/JobCard.vue";
import { BarList } from "@/charts/bar-list";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { EmptyState } from "@/ui/empty-state";
import { StatCard, StatGroup } from "@/ui/stat-card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

/** OpenAlex taxonomy, classification, series and SDGs, each started as a job. */
const { t, n, locale } = useI18n();
const status = ref<OpenAlexStatus>();
const watching = ref<number>();
const failure = ref("");

async function load() {
  status.value = await admin.openalex();
  watching.value = status.value.running[0]?.id ?? watching.value;
}
onMounted(load);

async function start(kind: string) {
  failure.value = "";
  try {
    watching.value = (await admin.startJob(kind)).id;
  } catch (error) {
    failure.value = t(`admin.errors.${error instanceof AdminError ? error.code : "error"}`, t("admin.errors.error"));
  }
}

const JOBS = ["openalex_taxonomy", "openalex_classify", "openalex_trends", "sdg", "literature"] as const;
const LEVELS = ["domain", "field", "subfield", "topic"] as const;
const language = computed(() => (locale.value.startsWith("pt") ? "pt" : "en"));
const classified = computed(() => Object.values(status.value?.classified ?? {}).reduce((a, b) => a + b, 0));
const sdgs = computed(() => (status.value?.sdgs ?? []).filter((goal) => goal.works["0.4"] > 0));
const consistency = computed(() => status.value?.last_sdg?.result?.consistency as
  { same_set: number; mean_jaccard: number; max_score_difference: number } | undefined);
const percent = (value: number) => n(value, { style: "percent", maximumFractionDigits: 0 });
</script>

<template>
  <header class="flex flex-col gap-2">
    <h1 tabindex="-1" class="text-heading-3 font-semibold">{{ t("admin.nav.openalex") }}</h1>
    <p class="max-w-prose text-body-md text-muted-foreground">{{ t("admin.openalex.lead") }}</p>
  </header>

  <div class="flex flex-wrap gap-3">
    <Button v-for="(kind, index) in JOBS" :key="kind" :variant="index ? 'outline' : 'primary'" @click="start(kind)">
      {{ t(`admin.openalex.start.${kind}`) }}
    </Button>
  </div>
  <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>
  <JobCard v-if="watching" :job-id="watching" @finished="load" />

  <template v-if="status">
    <StatGroup>
      <StatCard :label="t('admin.openalex.works')" :value="n(status.works)" :heading-level="2" />
      <StatCard :label="t('admin.openalex.classified')" :value="n(classified)" :heading-level="2" />
      <StatCard :label="t('admin.openalex.series')" :value="n(status.series)" :heading-level="2" />
      <StatCard :label="t('admin.openalex.withSdg')" :value="n(status.with_sdg)" :heading-level="2" />
      <StatCard :label="t('admin.openalex.literature')" :value="n(status.literature)" :heading-level="2" />
    </StatGroup>

    <section class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <Card class="flex flex-col gap-3 p-5">
        <h2 class="text-body-md font-semibold">{{ t("admin.openalex.taxonomy") }}</h2>
        <p class="text-body-sm tabular-nums">
          <template v-for="(level, index) in LEVELS" :key="level">{{ index ? " · " : "" }}{{ t(`admin.openalex.level.${level}`) }} {{ n(status.taxonomy[level] ?? 0) }}</template>
        </p>
        <p class="text-body-sm text-muted-foreground">
          {{ t("admin.openalex.route", { route: t(`admin.openalex.routes.${status.route}`) }) }}
          <template v-for="(count, source) in status.classified" :key="source"> · {{ t(`admin.openalex.source.${source}`) }} {{ n(count) }}</template>
        </p>
        <h3 class="text-body-sm font-semibold">{{ t("admin.openalex.fields") }}</h3>
        <EmptyState v-if="!status.fields.length" :title="t('admin.openalex.noClassification')" bordered />
        <BarList v-else :items="status.fields.map((f) => ({ name: f.name, value: f.works }))" :limit="8" lang="en" />
      </Card>

      <Card class="flex flex-col gap-3 p-5">
        <h2 class="text-body-md font-semibold">{{ t("admin.openalex.sdgs") }}</h2>
        <p v-if="consistency" class="text-body-sm tabular-nums text-muted-foreground">
          {{ t("admin.openalex.consistency", { same: percent(consistency.same_set), gap: n(consistency.max_score_difference, { maximumFractionDigits: 4 }) }) }}
        </p>
        <EmptyState v-if="!sdgs.length" :title="t('admin.openalex.noSdgs')" bordered />
        <div v-else class="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{{ t("admin.openalex.goal") }}</TableHead>
                <TableHead scope="col" class="text-right">{{ t("admin.openalex.atAnalysis") }}</TableHead>
                <TableHead scope="col" class="text-right">{{ t("admin.openalex.atDashboard") }}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow v-for="goal in sdgs" :key="goal.id">
                <TableHead scope="row" class="font-normal">
                  <span class="inline-flex items-center gap-2">
                    <span class="size-2.5 shrink-0 rounded-full" :style="{ backgroundColor: goal.color }" aria-hidden="true" />
                    {{ t("admin.openalex.tag", { id: goal.id, name: goal.short[language] }) }}
                    <span class="sr-only">({{ goal.name[language] }})</span>
                  </span>
                </TableHead>
                <TableCell class="text-right tabular-nums">{{ n(goal.works["0.4"]) }}</TableCell>
                <TableCell class="text-right tabular-nums">{{ n(goal.works["0.5"]) }}</TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
        <p class="text-caption text-muted-foreground">{{ t("admin.openalex.cuts") }}</p>
      </Card>
    </section>
  </template>
</template>
