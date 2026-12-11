<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { admin, type Job } from "@/admin/api";
import JobCard from "@/admin/JobCard.vue";
import { Alert } from "@/ui/alert";
import { Badge } from "@/ui/badge";
import { Button } from "@/ui/button";
import { EmptyState } from "@/ui/empty-state";
import { Select } from "@/ui/select";
import { Skeleton } from "@/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

/** The queue and its history, filtered by kind and status; a job opens with its progress and log. */
const { t, te, n, d } = useI18n();
const jobs = ref<Job[]>();
const kind = ref("all");
const status = ref("all");
const opened = ref<number>();
const failed = ref(false);
let timer: number | undefined;

async function load() {
  window.clearTimeout(timer);
  try {
    jobs.value = await admin.jobs(kind.value === "all" ? "" : kind.value, status.value === "all" ? "" : status.value, 100);
    failed.value = false;
    if (jobs.value.some((job) => ["queued", "running"].includes(job.status))) timer = window.setTimeout(load, 5000);
  } catch {
    failed.value = true;
  }
}
onMounted(load);
onBeforeUnmount(() => window.clearTimeout(timer));
watch([kind, status], load);

const KINDS = ["harvest", "web_check", "clean", "extract", "tokens", "embed", "profiles", "topics", "labels",
  "reassign", "facets", "capes_lines", "lines", "openalex_taxonomy", "openalex_classify", "openalex_trends", "sdg",
  "literature", "similar", "publish"];
const STATUSES = ["queued", "running", "done", "failed", "cancelled"] as const;
const name = (value: string) => (te(`admin.jobs.kind.${value}`) ? t(`admin.jobs.kind.${value}`) : value);
const kindOptions = computed(() => [{ value: "all", label: t("admin.jobsPage.allKinds") },
  ...KINDS.map((value) => ({ value, label: name(value) }))]);
const statusOptions = computed(() => [{ value: "all", label: t("admin.jobsPage.allStatuses") },
  ...STATUSES.map((value) => ({ value, label: t(`admin.jobs.status.${value}`) }))]);
const INTENT = { queued: "neutral", running: "blue", done: "success", failed: "danger", cancelled: "warning" } as const;
const seconds = (job: Job) =>
  job.started_at && job.finished_at ? Math.round((Date.parse(job.finished_at) - Date.parse(job.started_at)) / 1000) : null;
const when = (value: string) => d(new Date(value), { dateStyle: "short", timeStyle: "short" });
</script>

<template>
  <header class="flex flex-col gap-2">
    <h1 tabindex="-1" class="text-heading-3 font-semibold">{{ t("admin.nav.jobs") }}</h1>
    <p class="max-w-prose text-body-md text-muted-foreground">{{ t("admin.jobsPage.lead") }}</p>
  </header>

  <div class="flex flex-wrap items-end gap-3">
    <Select id="jobs-tipo" v-model="kind" :options="kindOptions" :label="t('admin.jobsPage.kind')" class="w-full max-w-xs" />
    <Select id="jobs-estado" v-model="status" :options="statusOptions" :label="t('admin.jobsPage.status')" class="w-full max-w-xs" />
  </div>

  <JobCard v-if="opened" :job-id="opened" @finished="load" />
  <Alert v-if="failed" variant="soft" intent="danger" role="alert">
    {{ t("errors.load") }} <Button variant="link" size="sm" @click="load">{{ t("errors.retry") }}</Button>
  </Alert>
  <div v-else-if="!jobs" class="flex flex-col gap-4" aria-busy="true"><Skeleton class="h-64 w-full" /></div>
  <EmptyState v-else-if="!jobs.length" :title="t('admin.jobsPage.empty')" bordered />
  <div v-else class="overflow-x-auto">
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead scope="col">#</TableHead>
          <TableHead scope="col">{{ t("admin.jobsPage.kind") }}</TableHead>
          <TableHead scope="col">{{ t("admin.jobsPage.status") }}</TableHead>
          <TableHead scope="col">{{ t("admin.jobsPage.created") }}</TableHead>
          <TableHead scope="col" class="text-right">{{ t("admin.jobsPage.duration") }}</TableHead>
          <TableHead scope="col"><span class="sr-only">{{ t("admin.jobsPage.open") }}</span></TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        <TableRow v-for="job in jobs" :key="job.id">
          <TableHead scope="row" class="font-normal tabular-nums">{{ job.id }}</TableHead>
          <TableCell>{{ name(job.kind) }}</TableCell>
          <TableCell>
            <Badge variant="soft" :intent="INTENT[job.status]" size="sm">{{ t(`admin.jobs.status.${job.status}`) }}</Badge>
            <span v-if="job.status === 'running'" class="ml-2 text-body-sm tabular-nums text-muted-foreground">{{ n(job.progress, { style: "percent" }) }}</span>
          </TableCell>
          <TableCell class="tabular-nums">{{ when(job.created_at) }}</TableCell>
          <TableCell class="text-right tabular-nums">{{ seconds(job) === null ? "—" : t("admin.jobs.seconds", { n: seconds(job) }) }}</TableCell>
          <TableCell class="text-right">
            <Button variant="ghost" size="sm" :aria-label="t('admin.jobsPage.openJob', { id: job.id })" @click="opened = job.id">{{ t("admin.jobsPage.open") }}</Button>
          </TableCell>
        </TableRow>
      </TableBody>
    </Table>
  </div>
</template>
