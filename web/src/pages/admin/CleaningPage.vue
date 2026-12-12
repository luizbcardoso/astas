<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { admin, type ReviewItem } from "@/admin/api";
import FactList from "@/admin/FactList.vue";
import StageSteps from "@/admin/StageSteps.vue";
import { useFailure } from "@/admin/useFailure";
import { useStage } from "@/admin/useStage";
import { useTime } from "@/admin/useTime";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { EmptyState } from "@/ui/empty-state";
import { Input } from "@/ui/input";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { Select } from "@/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";
import { Tabs, TabsList, TabsTrigger } from "@/ui/tabs";

const { t, n } = useI18n();
const { when } = useTime();
const { status, watching, failure, load, start } = useStage(admin.cleaning);
const { failure: reviewFailure, attempt } = useFailure();
const reviewStatus = ref("open");
const kind = ref("all");
const review = ref<{ kinds: Record<string, number>; items: ReviewItem[] }>();
const notes = ref<Record<number, string>>({});

const loadReview = () => attempt(async () => {
  review.value = await admin.review(reviewStatus.value, kind.value === "all" ? undefined : kind.value);
});
onMounted(loadReview);
watch([reviewStatus, kind], loadReview);
watch(reviewStatus, () => (kind.value = "all"));

const decide = (item: ReviewItem, decision: string) => attempt(async () => {
  await admin.decide(item.id, decision, notes.value[item.id] ?? "");
  await Promise.all([loadReview(), load()]);
});

const steps = computed(() => [{ key: "clean", action: t("admin.cleaning.rerun"), text: t("admin.cleaning.step"), last: status.value?.last_clean, start: () => start("clean") }]);
const summary = computed(() => status.value?.summary);
const facts = computed(() => (["records", "people", "duplicate_pairs", "unique"] as const).map((key) => {
  const value = summary.value?.[key];
  return { label: t(`admin.cleaning.${key}`), value: value === undefined ? "—" : n(value) };
}));
const onDisk = computed(() => ["downloaded", "kept", "replaced"].reduce((sum, key) => sum + (summary.value?.files?.[key] ?? 0), 0));
const kinds = computed(() => [{ value: "all", label: t("admin.review.all") },
  ...Object.entries(review.value?.kinds ?? {}).map(([value, count]) => ({ value, label: `${t(`admin.review.kind.${value}`)} (${n(count)})` }))]);

function describe(item: ReviewItem): string {
  const d = item.detail;
  switch (item.kind) {
    case "name_ambiguous": return t("admin.review.describe.name_ambiguous", { short: d.short?.join(", "), fits: d.fits?.map((f: string[]) => f.join(" / ")).join("; ") });
    case "name_near_miss": return t("admin.review.describe.name_near_miss", { given: d.given, other: d.other, typo: d.pdf_typo, asGiven: d.pdf_as_given, both: d.pdf_both });
    case "duplicate_same_pdf_unrelated_titles":
    case "duplicate_date_conflict": return t(`admin.review.describe.${item.kind}`, { a: d.a, b: d.b, sim: d.title_sim, dateA: d.date_a, dateB: d.date_b });
    case "merge_conflict": return t("admin.review.describe.merge_conflict", { field: d.field, kept: d.kept, discarded: d.discarded, donor: d.donor });
    case "program_mismatch": return t("admin.review.describe.program_mismatch", { program: d.program_name, collection: d.collection });
    case "no_year": return t("admin.review.describe.no_year", { status: d.status });
    case "version_review": return t("admin.review.describe.version_review", { reason: d.reason });
    case "section_missing": return t("admin.review.describe.section_missing", { section: t(`admin.texts.kind.${d.section}`) });
    case "section_out_of_range": return t("admin.review.describe.section_out_of_range", { section: t(`admin.texts.kind.${d.section}`), chars: d.chars, first: d.pages?.[0], last: d.pages?.[1] });
    default: return JSON.stringify(d);
  }
}
</script>

<template>
  <article class="flex flex-col gap-12">
    <PageHeader :title="t('admin.nav.cleaning')" :description="t('admin.cleaning.lead')" :bordered="false" />
    <StageSteps :steps="steps" :watching="watching" :failure="failure" @finished="load(), loadReview()" />

    <section class="flex flex-col gap-5">
      <SectionHeader :title="t('admin.review.title')" :description="status ? t('admin.review.open', { n: n(status.review_open) }, status.review_open) : undefined" :bordered="false" />
      <div class="flex flex-wrap items-end justify-between gap-3">
        <Tabs v-model="reviewStatus">
          <TabsList variant="fill" :aria-label="t('admin.review.status')">
            <TabsTrigger v-for="name in ['open', 'resolved', 'dismissed']" :key="name" :value="name" variant="fill">{{ t(`admin.review.statuses.${name}`) }}</TabsTrigger>
          </TabsList>
        </Tabs>
        <Select v-if="kinds.length > 2 || kind !== 'all'" id="revisao-tipo" v-model="kind" :options="kinds" :label="t('admin.review.kinds')" class="w-full tablet:w-72" />
      </div>
      <Alert v-if="reviewFailure" variant="soft" intent="danger" role="alert">{{ reviewFailure }}</Alert>
      <EmptyState v-if="review && !review.items.length" :title="t('admin.review.empty')" bordered />
      <ul v-else-if="review" class="border-t border-border">
        <li v-for="item in review.items" :key="item.id" class="grid grid-cols-1 gap-x-12 gap-y-4 border-b border-border py-5 last:border-b-0 desktop:grid-cols-[minmax(0,1fr)_22rem]">
          <div class="flex min-w-0 flex-col gap-1">
            <p class="flex flex-wrap gap-x-4 text-body-sm text-muted-foreground"><span>{{ t(`admin.review.kind.${item.kind}`) }}</span><span v-if="item.handle" class="tabular-nums">{{ item.handle }}</span></p>
            <h3 v-if="item.title" class="text-body-md font-semibold text-pretty" lang="pt-BR">{{ item.title }}</h3>
            <p class="max-w-prose text-body-md text-pretty">{{ describe(item) }}</p>
            <p v-if="item.resolution?.note" class="text-body-sm text-muted-foreground">{{ t("admin.review.noted", { note: item.resolution.note }) }}</p>
          </div>
          <div v-if="item.status === 'open'" class="flex flex-col gap-3">
            <Input :id="`nota-${item.id}`" v-model="notes[item.id]" :label="t('admin.review.note')" />
            <div class="flex gap-2">
              <Button variant="outline" @click="decide(item, 'resolved')">{{ t("admin.review.resolve") }}</Button>
              <Button variant="ghost" @click="decide(item, 'dismissed')">{{ t("admin.review.dismiss") }}</Button>
            </div>
          </div>
          <Button v-else variant="outline" size="sm" class="self-start justify-self-start desktop:justify-self-end" @click="decide(item, 'open')">{{ t("admin.review.reopen") }}</Button>
        </li>
      </ul>
    </section>

    <section v-if="status?.last_clean" class="flex flex-col gap-6">
      <SectionHeader :title="t('admin.cleaning.last')" :description="when(status.last_clean.finished_at)" :bordered="false" />
      <FactList :facts="facts" />
      <div class="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead scope="col">{{ t("admin.harvest.collection") }}</TableHead>
              <TableHead v-for="key in (['harvested', 'pairs', 'unique'] as const)" :key="key" scope="col" class="text-right">{{ t(`admin.cleaning.${key}`) }}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="(row, collection) in status.summary.by_collection" :key="collection">
              <TableHead scope="row" class="font-normal tabular-nums">{{ collection }}</TableHead>
              <TableCell v-for="key in (['harvested', 'pairs', 'unique'] as const)" :key="key" class="text-right tabular-nums">{{ n(row[key]) }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <p v-if="status.summary.files" class="text-body-sm text-muted-foreground tabular-nums">{{ t("admin.cleaning.files", { files: n(status.summary.files.files), onDisk: n(onDisk), embargoed: n(status.summary.files.embargoed ?? 0) }) }}</p>
    </section>
  </article>
</template>
