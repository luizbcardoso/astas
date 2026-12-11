<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { admin, type ReportRun, type RunReport } from "@/admin/api";
import { download, type Cell } from "@/admin/csv";
import { Alert } from "@/ui/alert";
import { Badge } from "@/ui/badge";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { EmptyState } from "@/ui/empty-state";
import { Select } from "@/ui/select";
import { Skeleton } from "@/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

/** The report of the program and one run, in Portuguese by default or English; tables export as CSV
 * and the page prints to PDF from the browser. Only stored results are shown. */
const { t, n, d } = useI18n();
const runs = ref<ReportRun[]>([]);
const acronym = ref("");
const chosen = ref("");
const language = ref<"pt" | "en">("pt");
const report = ref<RunReport>();
const failed = ref(false);

const r = (key: string, named: Record<string, unknown> = {}) =>
  t(key, named, { locale: language.value === "pt" ? "pt-BR" : "en" });
const num = (value: number, digits = 0) =>
  n(value, { maximumFractionDigits: digits, minimumFractionDigits: digits }, language.value === "pt" ? "pt-BR" : "en");
const percent = (value: number) => n(value, { style: "percent", maximumFractionDigits: value < 0.1 ? 1 : 0 }, language.value === "pt" ? "pt-BR" : "en");

async function load() {
  failed.value = false;
  try {
    const answer = await admin.reports();
    runs.value = answer.runs;
    acronym.value = answer.acronym;
    const kept = answer.runs.some((run) => String(run.id) === chosen.value);
    if (kept) await loadReport(chosen.value);
    else chosen.value = String(answer.runs[0]?.id ?? "");
  } catch {
    failed.value = true;
  }
}
async function loadReport(id: string) {
  report.value = undefined;
  if (!id) return;
  try {
    const found = await admin.report(Number(id));
    if (chosen.value === id) report.value = found;
  } catch {
    if (chosen.value === id) failed.value = true;
  }
}
onMounted(load);
watch(chosen, loadReport);

const describe = (run: ReportRun) =>
  `${t("admin.reports.run", { id: run.id })} · ${run.params.method ?? ""} · ${run.params.text ?? ""} · K=${run.params.setting ?? run.topics}${run.live ? ` · ${t("admin.reports.live")}` : ""}`;
const runOptions = computed(() => runs.value.map((run) => ({ value: String(run.id), label: describe(run) })));
const languageOptions = computed(() => [{ value: "pt", label: t("settings.pt") }, { value: "en", label: t("settings.en") }]);
const PERIODS = ["2008-2014", "2015-2020", "2021-2026"];
const METRICS = ["n_topics", "effective_topics", "coverage", "npmi", "c_v", "npmi_reference", "diversity", "silhouette_all", "supervisor_ami_all"];
const label = (topic: RunReport["run"]["topics"][number]) => topic.label[language.value] ?? topic.label.pt ?? topic.code;
const today = computed(() => d(new Date(), { dateStyle: "long" }, language.value === "pt" ? "pt-BR" : "en"));

function printReport() {
  window.print();
}

function topicsCsv() {
  const rows: Cell[][] = [[r("admin.reports.code"), r("admin.reports.label"), r("admin.reports.works"), r("admin.reports.share"),
    r("admin.reports.terms"), r("admin.reports.openalexTopic"), r("admin.reports.openalexField"), r("admin.reports.sdgs"), ...PERIODS]];
  for (const topic of report.value?.run.topics ?? []) {
    rows.push([topic.code, label(topic), topic.works, topic.share.toFixed(3), topic.terms.join("; "), topic.openalex_topic,
      topic.openalex_field, topic.sdgs.join("; "), ...PERIODS.map((p) => topic.periods[p] ?? 0)]);
  }
  download(`relatorio-${acronym.value}-run-${chosen.value}-topicos-${language.value}.csv`, rows);
}
function sdgsCsv() {
  download(`relatorio-${acronym.value}-ods-${language.value}.csv`, [[r("admin.reports.goal"), r("admin.reports.works"), r("admin.reports.share")],
    ...(report.value?.sdgs ?? []).map((g): Cell[] => [`${g.id} ${g.name[language.value]}`, g.works, g.share.toFixed(3)])]);
}
</script>

<template>
  <header class="flex flex-col gap-2 print:hidden">
    <h1 tabindex="-1" class="text-heading-3 font-semibold">{{ t("admin.nav.reports") }}</h1>
    <p class="max-w-prose text-body-md text-muted-foreground">{{ t("admin.reports.lead") }}</p>
  </header>

  <Alert v-if="failed" variant="soft" intent="danger" role="alert" class="print:hidden">
    {{ t("errors.load") }} <Button variant="link" size="sm" @click="load">{{ t("errors.retry") }}</Button>
  </Alert>
  <EmptyState v-else-if="!runs.length && acronym" :title="t('admin.reports.empty')" bordered />

  <div v-if="runs.length" class="flex flex-wrap items-end gap-3 print:hidden">
    <Select id="relatorio-run" v-model="chosen" :options="runOptions" :label="t('admin.reports.chooseRun')" class="w-full max-w-md" />
    <Select id="relatorio-idioma" v-model="language" :options="languageOptions" :label="t('admin.reports.language')" class="w-40" />
    <Button variant="primary" @click="printReport">{{ t("admin.reports.print") }}</Button>
  </div>

  <div v-if="chosen && !report && !failed" class="flex flex-col gap-4" aria-busy="true"><Skeleton class="h-9 w-1/2" /><Skeleton class="h-64 w-full" /></div>

  <article v-if="report" :lang="language === 'pt' ? 'pt-BR' : 'en'" class="report flex flex-col gap-8">
    <header class="flex flex-col gap-1">
      <p class="text-caption uppercase tracking-wide text-muted-foreground">{{ r("admin.reports.kicker") }}</p>
      <h2 class="text-heading-4 font-semibold text-balance">
        {{ r("admin.reports.title", { program: report.program.name[language] ?? report.program.name.pt, acronym: report.program.acronym }) }}
      </h2>
      <p class="text-body-sm text-muted-foreground">
        {{ r("admin.reports.subtitle", { run: report.run.id, date: today }) }}
        <template v-if="report.snapshot"> · {{ r("admin.reports.snapshot", { version: report.snapshot.version, run: report.snapshot.run_id }) }}</template>
        <template v-else> · {{ r("admin.reports.notPublished") }}</template>
      </p>
    </header>

    <section class="flex flex-col gap-3">
      <h3 class="text-body-lg font-semibold">{{ r("admin.reports.program") }}</h3>
      <dl class="grid grid-cols-2 gap-x-6 gap-y-2 text-body-sm tablet:grid-cols-4">
        <div><dt class="text-muted-foreground">{{ r("admin.reports.works") }}</dt><dd class="tabular-nums font-semibold">{{ num(report.program.works) }}</dd></div>
        <div><dt class="text-muted-foreground">{{ r("admin.reports.masters") }}</dt><dd class="tabular-nums font-semibold">{{ num(report.program.degree.master ?? 0) }}</dd></div>
        <div><dt class="text-muted-foreground">{{ r("admin.reports.doctorates") }}</dt><dd class="tabular-nums font-semibold">{{ num(report.program.degree.doctorate ?? 0) }}</dd></div>
        <div><dt class="text-muted-foreground">{{ r("admin.reports.years") }}</dt><dd class="tabular-nums font-semibold">{{ report.program.first_year }}–{{ report.program.last_year }}</dd></div>
        <div><dt class="text-muted-foreground">{{ r("admin.reports.abstractEn") }}</dt><dd class="tabular-nums font-semibold">{{ num(report.program.with_abstract_en) }}</dd></div>
        <div><dt class="text-muted-foreground">{{ r("admin.reports.fullText") }}</dt><dd class="tabular-nums font-semibold">{{ num(report.program.text_status.full ?? 0) }}</dd></div>
        <div><dt class="text-muted-foreground">{{ r("admin.reports.supervisors") }}</dt><dd class="tabular-nums font-semibold">{{ num(report.program.supervisors) }}</dd></div>
      </dl>
      <div class="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead scope="col">{{ r("admin.reports.period") }}</TableHead>
              <TableHead scope="col" class="text-right">{{ r("admin.reports.masters") }}</TableHead>
              <TableHead scope="col" class="text-right">{{ r("admin.reports.doctorates") }}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="row in report.program.periods" :key="row.period">
              <TableHead scope="row" class="font-normal">{{ row.period === "unknown" ? r("admin.reports.noYear") : row.period }}</TableHead>
              <TableCell class="text-right tabular-nums">{{ num(Number(row.master ?? 0)) }}</TableCell>
              <TableCell class="text-right tabular-nums">{{ num(Number(row.doctorate ?? 0)) }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
    </section>

    <section class="flex flex-col gap-3">
      <h3 class="text-body-lg font-semibold">{{ r("admin.reports.model") }}</h3>
      <p class="text-body-sm">
        {{ r("admin.reports.modelLine", { method: report.run.params.method ?? "", text: report.run.params.text ?? "", k: report.run.params.setting ?? report.run.topics.length, seed: report.run.params.seed ?? 0 }) }}
      </p>
      <dl class="grid grid-cols-2 gap-x-6 gap-y-2 text-body-sm tablet:grid-cols-3">
        <div v-for="metric in METRICS.filter((m) => m in report!.run.metrics)" :key="metric">
          <dt class="text-muted-foreground">{{ r(`admin.reports.metric.${metric}`) }}</dt>
          <dd class="tabular-nums font-semibold">{{ num(report.run.metrics[metric], Number.isInteger(report.run.metrics[metric]) ? 0 : 3) }}</dd>
        </div>
      </dl>
    </section>

    <section class="flex flex-col gap-3">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h3 class="text-body-lg font-semibold">{{ r("admin.reports.topics") }}</h3>
        <Button variant="outline" size="sm" class="print:hidden" @click="topicsCsv">{{ t("admin.reports.csv") }}</Button>
      </div>
      <div class="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead scope="col">{{ r("admin.reports.topic") }}</TableHead>
              <TableHead scope="col" class="text-right">{{ r("admin.reports.works") }}</TableHead>
              <TableHead scope="col">{{ r("admin.reports.openalexField") }}</TableHead>
              <TableHead v-for="period in PERIODS" :key="period" scope="col" class="text-right">{{ period }}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="topic in report.run.topics" :key="topic.code">
              <TableHead scope="row" class="font-normal">
                <span class="font-semibold">{{ topic.code }}</span> {{ label(topic) }}
                <Badge v-if="topic.label_source === 'edited'" variant="soft" size="sm" class="ml-1">{{ r("admin.reports.edited") }}</Badge>
              </TableHead>
              <TableCell class="text-right tabular-nums">{{ num(topic.works) }} ({{ percent(topic.share) }})</TableCell>
              <TableCell>{{ topic.openalex_field ?? "—" }}</TableCell>
              <TableCell v-for="period in PERIODS" :key="period" class="text-right tabular-nums">{{ num(topic.periods[period] ?? 0) }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <p v-if="report.run.unassigned" class="text-caption text-muted-foreground">{{ r("admin.reports.unassigned", { n: report.run.unassigned }) }}</p>
    </section>

    <section class="flex flex-col gap-4">
      <h3 class="text-body-lg font-semibold">{{ r("admin.reports.details") }}</h3>
      <Card v-for="topic in report.run.topics" :key="topic.code" class="report-topic flex flex-col gap-2 p-5">
        <h4 class="text-body-md font-semibold">{{ topic.code }} · {{ label(topic) }}</h4>
        <p class="text-body-sm"><span class="text-muted-foreground">{{ r("admin.reports.terms") }}:</span> {{ topic.terms.join(", ") }}</p>
        <p v-if="topic.openalex_topic" class="text-body-sm">
          <span class="text-muted-foreground">{{ r("admin.reports.openalexTopic") }}:</span>
          {{ r("admin.reports.openalexLine", { topic: topic.openalex_topic, share: percent(topic.openalex_share) }) }}
        </p>
        <p v-if="topic.sdgs.length" class="text-body-sm"><span class="text-muted-foreground">{{ r("admin.reports.sdgs") }}:</span> {{ topic.sdgs.map((g) => r("admin.reports.sdg", { id: g })).join(", ") }}</p>
        <div class="grid grid-cols-1 gap-4 laptop:grid-cols-2">
          <div>
            <p class="text-body-sm text-muted-foreground">{{ r("admin.reports.examples") }}</p>
            <ul class="list-disc pl-5 text-body-sm">
              <li v-for="work in topic.examples" :key="work.handle">{{ work.title }} ({{ work.year ?? "—" }})</li>
            </ul>
          </div>
          <div>
            <p class="text-body-sm text-muted-foreground">{{ r("admin.reports.literature") }}</p>
            <ul v-if="topic.literature.length" class="list-disc pl-5 text-body-sm">
              <li v-for="item in topic.literature" :key="item.title">{{ item.title }} ({{ item.year ?? "—" }}<template v-if="item.venue">, {{ item.venue }}</template>)</li>
            </ul>
            <p v-else class="text-body-sm">{{ r("admin.reports.noLiterature") }}</p>
          </div>
        </div>
      </Card>
    </section>

    <section class="flex flex-col gap-3">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h3 class="text-body-lg font-semibold">{{ r("admin.reports.sdgTitle") }}</h3>
        <Button variant="outline" size="sm" class="print:hidden" @click="sdgsCsv">{{ t("admin.reports.csv") }}</Button>
      </div>
      <EmptyState v-if="!report.sdgs.length" :title="r('admin.reports.noSdgs')" bordered />
      <div v-else class="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead scope="col">{{ r("admin.reports.goal") }}</TableHead>
              <TableHead scope="col" class="text-right">{{ r("admin.reports.works") }}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="goal in report.sdgs" :key="goal.id">
              <TableHead scope="row" class="font-normal">{{ r("admin.reports.sdg", { id: goal.id }) }} · {{ goal.name[language] }}</TableHead>
              <TableCell class="text-right tabular-nums">{{ num(goal.works) }} ({{ percent(goal.share) }})</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <p class="text-caption text-muted-foreground">{{ r("admin.reports.notes", { cut: num(report.sdg_cut, 1) }) }}</p>
    </section>
  </article>
</template>

<style scoped>
@media print {
  .report,
  .report section {
    display: block;
  }
  .report > * + *,
  .report section > * + * {
    margin-top: 1rem;
  }
  .report h3,
  .report h4,
  .report section > div:first-child {
    break-after: avoid;
  }
  .report li,
  .report tr,
  .report section > div:first-child {
    break-inside: avoid;
  }
  .report :deep(.overflow-x-auto),
  .report :deep(.overflow-hidden:has(> [data-reka-scroll-area-viewport])),
  .report :deep([data-reka-scroll-area-viewport]) {
    overflow: visible !important;
  }
  .report :deep([data-reka-scroll-area-viewport] > div) {
    display: block !important;
    min-width: 0 !important;
  }
  .report :deep(th),
  .report :deep(td) {
    white-space: normal;
    padding-inline: 0.375rem;
  }
}
</style>
