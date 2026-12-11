<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { admin, AdminError, type CleaningStatus, type ReviewItem } from "@/admin/api";
import JobCard from "@/admin/JobCard.vue";
import { Alert } from "@/ui/alert";
import { Badge } from "@/ui/badge";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { EmptyState } from "@/ui/empty-state";
import { Input } from "@/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";
import { Tabs, TabsList, TabsTrigger } from "@/ui/tabs";

/** Rerun the cleaning (with the PDF sync) and work through the review queue. */
const { t } = useI18n();
const status = ref<CleaningStatus>();
const watching = ref<number>();
const failure = ref("");
const reviewStatus = ref("open");
const kind = ref("all");
const review = ref<{ kinds: Record<string, number>; items: ReviewItem[] }>();
const notes = ref<Record<number, string>>({});

async function load() {
  status.value = await admin.cleaning();
  watching.value = status.value.running[0]?.id ?? watching.value;
}
async function loadReview() {
  review.value = await admin.review(reviewStatus.value, kind.value === "all" ? undefined : kind.value);
}
onMounted(() => Promise.all([load(), loadReview()]));
watch([reviewStatus, kind], loadReview);
watch(reviewStatus, () => (kind.value = "all"));

async function start(jobKind: string) {
  failure.value = "";
  try {
    watching.value = (await admin.startJob(jobKind)).id;
  } catch (error) {
    failure.value = t(`admin.errors.${error instanceof AdminError ? error.code : "error"}`, t("admin.errors.error"));
  }
}

async function decide(item: ReviewItem, decision: string) {
  await admin.decide(item.id, decision, notes.value[item.id] ?? "");
  await Promise.all([loadReview(), load()]);
}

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
  <header class="flex flex-col gap-2">
    <h1 tabindex="-1" class="text-heading-3 font-semibold">{{ t("admin.nav.cleaning") }}</h1>
    <p class="max-w-prose text-body-md text-muted-foreground">{{ t("admin.cleaning.lead") }}</p>
  </header>

  <div class="flex flex-wrap gap-3">
    <Button @click="start('clean')">{{ t("admin.cleaning.rerun") }}</Button>
  </div>
  <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>
  <JobCard v-if="watching" :job-id="watching" @finished="() => { load(); loadReview(); }" />

  <Card v-if="status?.last_clean" class="flex flex-col gap-4 p-5">
    <h2 class="text-body-md font-semibold">{{ t("admin.cleaning.last") }} <span class="font-normal text-muted-foreground">· {{ new Date(status.last_clean.finished_at ?? "").toLocaleString() }}</span></h2>
    <dl class="grid grid-cols-2 gap-3 tablet:grid-cols-4">
      <div v-for="key in (['records', 'people', 'duplicate_pairs', 'unique'] as const)" :key="key" class="flex flex-col">
        <dt class="text-body-sm text-muted-foreground">{{ t(`admin.cleaning.${key}`) }}</dt>
        <dd class="text-heading-5 font-semibold tabular-nums">{{ status.summary[key] ?? "—" }}</dd>
      </div>
    </dl>
    <div class="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead scope="col">{{ t("admin.harvest.collection") }}</TableHead>
            <TableHead scope="col" class="text-right">{{ t("admin.cleaning.harvested") }}</TableHead>
            <TableHead scope="col" class="text-right">{{ t("admin.cleaning.pairs") }}</TableHead>
            <TableHead scope="col" class="text-right">{{ t("admin.cleaning.unique") }}</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow v-for="(row, collection) in status.summary.by_collection" :key="collection">
            <TableHead scope="row" class="font-normal tabular-nums">{{ collection }}</TableHead>
            <TableCell class="text-right tabular-nums">{{ row.harvested }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ row.pairs }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ row.unique }}</TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>
    <p v-if="status.summary.files" class="text-body-sm tabular-nums">{{ t("admin.cleaning.files", { files: status.summary.files.files, onDisk: (status.summary.files.downloaded ?? 0) + (status.summary.files.kept ?? 0) + (status.summary.files.replaced ?? 0), embargoed: status.summary.files.embargoed ?? 0 }) }}</p>
  </Card>

  <section class="flex flex-col gap-4" aria-labelledby="revisao">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <h2 id="revisao" class="text-heading-5 font-semibold">{{ t("admin.review.title") }}</h2>
      <Tabs v-model="reviewStatus">
        <TabsList variant="fill" :aria-label="t('admin.review.status')">
          <TabsTrigger v-for="s in ['open', 'resolved', 'dismissed']" :key="s" :value="s" variant="fill">{{ t(`admin.review.statuses.${s}`) }}</TabsTrigger>
        </TabsList>
      </Tabs>
    </div>
    <div v-if="review" class="flex flex-wrap gap-2" role="group" :aria-label="t('admin.review.kinds')">
      <Button :variant="kind === 'all' ? 'primary' : 'outline'" size="sm" :aria-pressed="kind === 'all'" @click="kind = 'all'">{{ t("admin.review.all") }}</Button>
      <Button
        v-for="(count, name) in review.kinds" :key="name" :variant="kind === name ? 'primary' : 'outline'" size="sm"
        :aria-pressed="kind === name" @click="kind = String(name)"
      >
        {{ t(`admin.review.kind.${name}`) }} ({{ count }})
      </Button>
    </div>
    <EmptyState v-if="review && !review.items.length" :title="t('admin.review.empty')" bordered />
    <ul v-else-if="review" class="flex flex-col gap-3">
      <li v-for="item in review.items" :key="item.id">
        <Card class="flex flex-col gap-3 p-4">
          <div class="flex flex-wrap items-center gap-2">
            <Badge variant="soft" intent="neutral" size="sm">{{ t(`admin.review.kind.${item.kind}`) }}</Badge>
            <span v-if="item.handle" class="text-body-sm tabular-nums text-muted-foreground">{{ item.handle }}</span>
          </div>
          <p v-if="item.title" class="text-body-sm font-medium" lang="pt-BR">{{ item.title }}</p>
          <p class="text-body-sm">{{ describe(item) }}</p>
          <p v-if="item.resolution?.note" class="text-body-sm text-muted-foreground">{{ t("admin.review.note") }}: {{ item.resolution.note }}</p>
          <div v-if="item.status === 'open'" class="flex flex-col gap-2 tablet:flex-row tablet:items-end">
            <Input :id="`nota-${item.id}`" v-model="notes[item.id]" class="flex-1" :label="t('admin.review.note')" />
            <Button variant="outline" @click="decide(item, 'resolved')">{{ t("admin.review.resolve") }}</Button>
            <Button variant="ghost" @click="decide(item, 'dismissed')">{{ t("admin.review.dismiss") }}</Button>
          </div>
          <Button v-else variant="ghost" size="sm" class="self-start" @click="decide(item, 'open')">{{ t("admin.review.reopen") }}</Button>
        </Card>
      </li>
    </ul>
  </section>
</template>
