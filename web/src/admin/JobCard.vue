<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { admin, type Job } from "@/admin/api";
import { Badge } from "@/ui/badge";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { Progress } from "@/ui/progress";

/** A job's progress, time and log, refreshed every 2 s while it runs; it can be cancelled. */
const props = defineProps<{ jobId: number }>();
const emit = defineEmits<{ finished: [job: Job] }>();
const { t } = useI18n();
const job = ref<Job>();
let timer: number | undefined;
let loop = 0;

async function refresh(current: number) {
  const answer = await admin.job(props.jobId);
  if (current !== loop) return;
  job.value = answer;
  if (["queued", "running"].includes(answer.status)) timer = window.setTimeout(() => refresh(current), 2000);
  else emit("finished", answer);
}
function restart() {
  window.clearTimeout(timer);
  return refresh(++loop);
}
watch(() => props.jobId, restart, { immediate: true });
onBeforeUnmount(() => {
  loop++;
  window.clearTimeout(timer);
});

const INTENT = { queued: "neutral", running: "blue", done: "success", failed: "danger", cancelled: "warning" } as const;
const seconds = (job: Job) =>
  job.started_at ? Math.round(((job.finished_at ? Date.parse(job.finished_at) : Date.now()) - Date.parse(job.started_at)) / 1000) : 0;
</script>

<template>
  <Card v-if="job" class="flex flex-col gap-3 p-5" :aria-busy="job.status === 'running'">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <p class="flex items-center gap-2 text-body-md font-semibold">
        {{ t(`admin.jobs.kind.${job.kind}`) }} <span class="text-muted-foreground">#{{ job.id }}</span>
        <Badge variant="soft" :intent="INTENT[job.status]" size="sm">{{ t(`admin.jobs.status.${job.status}`) }}</Badge>
      </p>
      <Button v-if="['queued', 'running'].includes(job.status)" variant="outline" size="sm" @click="admin.cancelJob(job.id).then(restart)">
        {{ t("admin.jobs.cancel") }}
      </Button>
    </div>
    <Progress :model-value="Math.round(job.progress * 100)" :aria-label="t('admin.jobs.progress')" />
    <p class="text-body-sm tabular-nums text-muted-foreground">{{ Math.round(job.progress * 100) }}% · {{ t("admin.jobs.seconds", { n: seconds(job) }) }}</p>
    <p v-if="job.error" class="text-body-sm text-danger" role="alert">{{ job.error }}</p>
    <details v-if="job.log">
      <summary class="cursor-pointer text-body-sm">{{ t("admin.jobs.log") }}</summary>
      <pre class="mt-2 max-h-64 overflow-auto rounded-md bg-muted p-3 text-caption whitespace-pre-wrap">{{ job.log }}</pre>
    </details>
  </Card>
</template>
