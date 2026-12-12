<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { admin, type ReportRun, type RunReport } from "@/admin/api";
import FactList from "@/admin/FactList.vue";
import { modelParts } from "@/admin/modelName";
import { download, type Cell } from "@/admin/csv";
import { fieldKey } from "@/openalex";
import { Alert } from "@/ui/alert";
import { Badge } from "@/ui/badge";
import { Button } from "@/ui/button";
import { EmptyState } from "@/ui/empty-state";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { Select } from "@/ui/select";
import { Skeleton } from "@/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

const { t, te, n, d } = useI18n();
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

const runOptions = computed(() => runs.value.map((run) => ({ value: String(run.id), label: t(run.live ? "admin.modelLive" : "admin.model", modelParts(run)) })));
const languageOptions = computed(() => [{ value: "pt", label: t("settings.pt") }, { value: "en", label: t("settings.en") }]);
const PERIODS = ["2008-2014", "2015-2020", "2021-2026"];
const METRICS = ["n_topics", "effective_topics", "coverage", "npmi", "c_v", "npmi_reference", "diversity", "silhouette_all", "supervisor_ami_all"];
const label = (topic: RunReport["run"]["topics"][number]) => topic.label[language.value] ?? topic.label.pt ?? topic.code;
const today = computed(() => d(new Date(), { dateStyle: "long" }, language.value === "pt" ? "pt-BR" : "en"));

const methodKey = computed(() => {
  const { method, clustering } = report.value?.run.params ?? {};
  return method === "bertopic" ? `bertopic_${clustering}` : method;
});
const modelLine = computed(() => r("admin.reports.modelLine", {
  method: te(`method.methodNames.${methodKey.value}`) ? r(`method.methodNames.${methodKey.value}`) : methodKey.value,
  text: te(`method.texts.${report.value?.run.params.text}`) ? r(`method.texts.${report.value?.run.params.text}`) : report.value?.run.params.text,
  k: report.value?.run.params.setting ?? report.value?.run.topics.length, seed: report.value?.run.params.seed ?? 0,
}));
const facts = computed(() => {
  const program = report.value!.program;
  return [
    { key: "works", value: num(program.works) }, { key: "masters", value: num(program.degree.master ?? 0) }, { key: "doctorates", value: num(program.degree.doctorate ?? 0) },
    { key: "years", value: `${program.first_year}–${program.last_year}` }, { key: "abstractEn", value: num(program.with_abstract_en) },
    { key: "fullText", value: num(program.text_status.full ?? 0) }, { key: "supervisors", value: num(program.supervisors) },
  ].map(({ key, value }) => ({ label: r(`admin.reports.${key}`), value }));
});
const metrics = computed(() => Object.entries(report.value!.run.metrics).filter(([name]) => METRICS.includes(name))
  .sort(([a], [b]) => METRICS.indexOf(a) - METRICS.indexOf(b))
  .map(([name, value]) => ({ label: r(`admin.reports.metric.${name}`), value: num(value, Number.isInteger(value) ? 0 : 3) })));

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
  <PageHeader :title="t('admin.nav.reports')" :description="t('admin.reports.lead')" :bordered="false" class="print:hidden" />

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

  <article v-if="report" :lang="language === 'pt' ? 'pt-BR' : 'en'" class="report flex flex-col gap-12 border-t border-border pt-10 print:border-0 print:pt-0">
    <header class="flex flex-col gap-1">
      <h2 class="text-heading-4 font-semibold text-balance">{{ r("admin.reports.title", { program: report.program.name[language] ?? report.program.name.pt, acronym: report.program.acronym }) }}</h2>
      <p class="flex flex-wrap gap-x-4 text-body-sm text-muted-foreground">
        <span>{{ r("admin.reports.kicker") }}</span><span>{{ r("admin.reports.made", { date: today }) }}</span><span>{{ r("admin.reports.run", { id: report.run.id }) }}</span>
        <span>{{ report.snapshot ? r("admin.reports.snapshot", { version: report.snapshot.version, run: report.snapshot.run_id }) : r("admin.reports.notPublished") }}</span>
      </p>
    </header>

    <section class="flex flex-col gap-5">
      <SectionHeader as="h3" :title="r('admin.reports.program')" :bordered="false" />
      <FactList :facts="facts" />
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

    <section class="flex flex-col gap-5">
      <SectionHeader as="h3" :title="r('admin.reports.model')" :description="modelLine" :bordered="false" />
      <FactList :facts="metrics" />
    </section>

    <section class="flex flex-col gap-5">
      <SectionHeader as="h3" :title="r('admin.reports.topics')" :bordered="false">
        <template #actions><Button variant="outline" size="sm" class="print:hidden" @click="topicsCsv">{{ t("admin.reports.csv") }}</Button></template>
      </SectionHeader>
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
              <TableCell>{{ topic.openalex_field ? r(fieldKey(topic.openalex_field)) : "—" }}</TableCell>
              <TableCell v-for="period in PERIODS" :key="period" class="text-right tabular-nums">{{ num(topic.periods[period] ?? 0) }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <p v-if="report.run.unassigned" class="text-caption text-muted-foreground">{{ r("admin.reports.unassigned", { n: report.run.unassigned }) }}</p>
    </section>

    <section class="flex flex-col gap-4">
      <SectionHeader as="h3" :title="r('admin.reports.details')" :bordered="false" />
      <div v-for="topic in report.run.topics" :key="topic.code" class="flex flex-col gap-2 border-t border-border pt-5">
        <h4 class="text-body-md font-semibold">{{ topic.code }} {{ label(topic) }}</h4>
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
      </div>
    </section>

    <section class="flex flex-col gap-5">
      <SectionHeader as="h3" :title="r('admin.reports.sdgTitle')" :bordered="false">
        <template #actions><Button variant="outline" size="sm" class="print:hidden" @click="sdgsCsv">{{ t("admin.reports.csv") }}</Button></template>
      </SectionHeader>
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
              <TableHead scope="row" class="font-normal"><span class="font-semibold">{{ r("admin.reports.sdg", { id: goal.id }) }}</span> {{ goal.name[language] }}</TableHead>
              <TableCell class="text-right tabular-nums">{{ num(goal.works) }} ({{ percent(goal.share) }})</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <p class="max-w-prose text-body-sm text-muted-foreground">{{ r("admin.reports.notes", { cut: num(report.sdg_cut, 1) }) }}</p>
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
