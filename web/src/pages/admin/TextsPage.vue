<script setup lang="ts">
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { admin } from "@/admin/api";
import FactList from "@/admin/FactList.vue";
import StageSteps from "@/admin/StageSteps.vue";
import { useStage } from "@/admin/useStage";
import { Badge } from "@/ui/badge";
import { EmptyState } from "@/ui/empty-state";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

const { t, n } = useI18n();
const { status, watching, failure, load, start } = useStage(admin.texts);

const KINDS = ["resumo", "abstract", "introduction", "conclusion"] as const;
const STATES = ["found", "omitted", "out_of_range", "missing"] as const;
const ISSUE_INTENT: Record<string, "warning" | "danger" | "neutral"> = { text_partial_only: "warning", text_none: "danger" };
const steps = computed(() => (["extract", "tokens", "embed"] as const).map((key) => ({
  key, action: t(`admin.texts.${key}`), text: t(`admin.texts.steps.${key}`), last: status.value?.[`last_${key}`], start: () => start(key),
})));
const listed = (scope: string, counts: Record<string, number> = {}) => Object.entries(counts).map(([key, count]) => ({ label: t(`admin.texts.${scope}.${key}`), value: n(count) }));
const versions = computed(() => [{ label: t("admin.texts.works"), value: n(status.value?.works ?? 0) }, ...listed("status", status.value?.text_status)]);
const context = computed(() => status.value?.last_tokens?.result?.context as { median: number; p95: number; max: number } | undefined);
const fit = computed(() => status.value?.last_tokens?.result?.fit as { budget: number; over_budget: string[]; over_window: string[] } | undefined);
const sizes = computed(() => (["median", "p95", "max"] as const).map((key) => ({ label: t(`admin.texts.${key}`), value: n(Math.round(context.value?.[key] ?? 0)) })));
const prepared = computed(() => [
  ...listed("source", status.value?.abstract_en),
  { label: t("admin.texts.embedded.abstract"), value: n(status.value?.embeddings.abstract ?? 0) },
  { label: t("admin.texts.embedded.profile"), value: n(status.value?.embeddings.profile ?? 0) },
]);
</script>

<template>
  <article class="flex flex-col gap-12">
    <PageHeader :title="t('admin.nav.texts')" :description="t('admin.texts.lead')" :bordered="false" />
    <StageSteps :steps="steps" :watching="watching" :failure="failure" @finished="load" />

    <template v-if="status">
      <section class="flex flex-col gap-5">
        <SectionHeader :title="t('admin.texts.attention')" :description="status.attention.length ? t('admin.texts.attentionNote') : undefined" :bordered="false" />
        <EmptyState v-if="!status.attention.length" :title="t('admin.texts.none')" bordered />
        <ul v-else class="border-t border-border">
          <li v-for="work in status.attention" :key="work.handle" class="flex flex-col gap-1.5 border-b border-border py-4 last:border-b-0">
            <h3 class="text-body-md font-semibold text-pretty" lang="pt-BR">{{ work.title }}</h3>
            <p class="flex flex-wrap items-center gap-2">
              <Badge v-for="issue in work.issues" :key="issue" variant="soft" :intent="ISSUE_INTENT[issue] ?? 'neutral'">{{ t(`admin.texts.issue.${issue}`) }}</Badge>
            </p>
            <p class="flex flex-wrap gap-x-4 gap-y-1 text-body-sm text-muted-foreground tabular-nums">
              <span>{{ work.handle }}</span><span v-if="work.file" class="break-all">{{ work.file }}</span>
              <span v-for="(section, kind) in work.sections" :key="kind">{{ t("admin.texts.where", { section: t(`admin.texts.kind.${kind}`), first: section.pages[0], last: section.pages[1], chars: n(section.chars) }) }}</span>
            </p>
          </li>
        </ul>
      </section>

      <section class="flex flex-col gap-6">
        <SectionHeader :title="t('admin.texts.sections')" :description="t('admin.texts.sectionsNote')" :bordered="false" />
        <FactList :facts="versions" />
        <div class="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{{ t("admin.texts.section") }}</TableHead>
                <TableHead v-for="state in STATES" :key="state" scope="col" class="text-right">{{ t(`admin.texts.state.${state}`) }}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow v-for="kind in KINDS" :key="kind">
                <TableHead scope="row" class="font-normal">{{ t(`admin.texts.kind.${kind}`) }}</TableHead>
                <TableCell v-for="state in STATES" :key="state" class="text-right tabular-nums">{{ n(status.sections[kind]?.[state] ?? 0) }}</TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
      </section>

      <div class="grid grid-cols-1 gap-x-16 gap-y-12 desktop:grid-cols-2">
        <section class="flex flex-col gap-6">
          <SectionHeader :title="t('admin.texts.context')" :description="context ? t('admin.texts.contextNote') : t('admin.texts.noTokens')" :bordered="false" />
          <FactList v-if="context" :facts="sizes" />
          <p v-if="fit" class="text-body-sm text-pretty text-muted-foreground tabular-nums">{{ t("admin.texts.fit", { budget: n(fit.budget), over: n(fit.over_budget.length), overWindow: n(fit.over_window.length) }) }}</p>
        </section>
        <section class="flex flex-col gap-6">
          <SectionHeader :title="t('admin.texts.prepared')" :description="t('admin.texts.preparedNote')" :bordered="false" />
          <FactList :facts="prepared" />
        </section>
      </div>
    </template>
  </article>
</template>
