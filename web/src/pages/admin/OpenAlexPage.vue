<script setup lang="ts">
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { admin } from "@/admin/api";
import FactList from "@/admin/FactList.vue";
import StageSteps from "@/admin/StageSteps.vue";
import { useStage } from "@/admin/useStage";
import { BarList } from "@/charts/bar-list";
import { EmptyState } from "@/ui/empty-state";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";
import { fieldKey } from "@/openalex";

const { t, n, locale } = useI18n();
const { status, watching, failure, load, start } = useStage(admin.openalex);

const JOBS = ["openalex_taxonomy", "openalex_classify", "openalex_trends", "sdg", "literature"] as const;
const LEVELS = ["domain", "field", "subfield", "topic"] as const;
const language = computed(() => (locale.value.startsWith("pt") ? "pt" : "en"));
const steps = computed(() => JOBS.map((key) => ({
  key, action: t(`admin.openalex.start.${key}`), text: t(`admin.openalex.steps.${key}`), last: status.value?.[`last_${key}`], start: () => start(key),
})));
const facts = computed(() => (status.value ? [
  { label: t("admin.openalex.classified", { total: n(status.value.works) }), value: n(Object.values(status.value.classified).reduce((sum, count) => sum + count, 0)) },
  { label: t("admin.openalex.withSdg"), value: n(status.value.with_sdg) },
  { label: t("admin.openalex.series"), value: n(status.value.series) },
  { label: t("admin.openalex.literature"), value: n(status.value.literature) },
] : []));
const fields = computed(() => (status.value?.fields ?? []).map((field) => ({ name: t(fieldKey(field.name), field.name), value: field.works })));
const sdgs = computed(() => (status.value?.sdgs ?? []).filter((goal) => goal.works["0.4"] > 0));
const consistency = computed(() => status.value?.last_sdg?.result?.consistency as { same_set: number; max_score_difference: number } | undefined);
const levels = computed(() => new Intl.ListFormat(locale.value).format(LEVELS.map((level) => t(`admin.openalex.level.${level}`, { n: n(status.value?.taxonomy[level] ?? 0) }))));
</script>

<template>
  <article class="flex flex-col gap-12">
    <PageHeader :title="t('admin.nav.openalex')" :description="t('admin.openalex.lead')" :bordered="false" />
    <StageSteps :steps="steps" :watching="watching" :failure="failure" @finished="load" />

    <template v-if="status">
      <section class="flex flex-col gap-6">
        <SectionHeader :title="t('admin.openalex.now')" :description="t('admin.openalex.taxonomy', { levels, route: t(`admin.openalex.routes.${status.route}`) })" :bordered="false" />
        <FactList :facts="facts" />
      </section>

      <div class="grid grid-cols-1 gap-x-16 gap-y-12 desktop:grid-cols-2">
        <section class="flex flex-col gap-5">
          <SectionHeader :title="t('admin.openalex.fields')" :description="t('admin.openalex.fieldsNote')" :bordered="false" />
          <EmptyState v-if="!fields.length" :title="t('admin.openalex.noClassification')" bordered />
          <BarList v-else :items="fields" :limit="8" />
        </section>

        <section class="flex flex-col gap-5">
          <SectionHeader :title="t('admin.openalex.sdgs')" :description="t('admin.openalex.cuts')" :bordered="false" />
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
                  <TableHead scope="row" class="font-normal"><span class="font-semibold">{{ t("sdg.code", { id: goal.id }) }}</span> {{ goal.short[language] }} <span class="sr-only">({{ goal.name[language] }})</span></TableHead>
                  <TableCell class="text-right tabular-nums">{{ n(goal.works["0.4"]) }}</TableCell>
                  <TableCell class="text-right tabular-nums">{{ n(goal.works["0.5"]) }}</TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </div>
          <p v-if="consistency" class="text-body-sm text-pretty text-muted-foreground tabular-nums">
            {{ t("admin.openalex.consistency", { same: n(consistency.same_set, { style: "percent", maximumFractionDigits: 0 }), gap: n(consistency.max_score_difference, { maximumFractionDigits: 4 }) }) }}
          </p>
        </section>
      </div>
    </template>
  </article>
</template>
