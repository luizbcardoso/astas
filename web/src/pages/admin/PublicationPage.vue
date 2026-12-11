<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { admin, AdminError, type PublicationProgram, type Snapshot } from "@/admin/api";
import JobCard from "@/admin/JobCard.vue";
import { Alert } from "@/ui/alert";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/ui/alert-dialog";
import { Badge } from "@/ui/badge";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { EmptyState } from "@/ui/empty-state";
import { Select } from "@/ui/select";
import { Skeleton } from "@/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

/** Publish a run, unpublish, roll back and freeze, per program; every action asks first. A frozen
 * live version cannot be unpublished, rolled back or replaced, and its labels are locked until it is unfrozen. */
const { t, d } = useI18n();
const programs = ref<PublicationProgram[]>();
const chosen = ref<Record<number, string>>({});
const watching = ref<number>();
const failure = ref("");

type Action = { kind: "publish" | "unpublish" | "rollback" | "freeze" | "unfreeze"; program: PublicationProgram; snapshot?: Snapshot };
const pending = ref<Action>();
const open = ref(false);
function ask(action: Action) {
  pending.value = action;
  open.value = true;
}

async function load() {
  try {
    programs.value = await admin.publication();
  } catch {
    failure.value = t("errors.load");
    return;
  }
  for (const program of programs.value) {
    chosen.value[program.id] ??= String(program.runs[0]?.id ?? "");
    watching.value = program.publishing[0]?.id ?? watching.value;
  }
}
onMounted(load);

const live = (program: PublicationProgram) => program.snapshots.find((s) => s.active);
const frozen = (program: PublicationProgram) => Boolean(live(program)?.frozen_at);
const runOptions = (program: PublicationProgram) => program.runs.map((run) => ({
  value: String(run.id), label: `${t("admin.reports.run", { id: run.id })} · ${run.params.method ?? ""} · K=${run.params.setting ?? run.topics}` }));
const INTENT = { draft: "neutral", published: "success", archived: "neutral" } as const;

async function confirm() {
  const action = pending.value;
  open.value = false;
  if (!action) return;
  failure.value = "";
  const id = action.program.id;
  try {
    if (action.kind === "publish") watching.value = (await admin.publish(id, Number(chosen.value[id]))).id;
    else if (action.kind === "unpublish") await admin.unpublish(id);
    else if (action.kind === "rollback" && action.snapshot) await admin.rollback(id, action.snapshot.id);
    else await admin.freeze(id, action.kind === "freeze");
    await load();
  } catch (error) {
    failure.value = t(`admin.errors.${error instanceof AdminError ? error.code : "error"}`, t("admin.errors.error"));
  }
}
const when = (value: string | null) => (value ? d(new Date(value), { dateStyle: "short", timeStyle: "short" }) : "—");
</script>

<template>
  <header class="flex flex-col gap-2">
    <h1 tabindex="-1" class="text-heading-3 font-semibold">{{ t("admin.nav.publication") }}</h1>
    <p class="max-w-prose text-body-md text-muted-foreground">{{ t("admin.publication.lead") }}</p>
  </header>
  <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>
  <JobCard v-if="watching" :job-id="watching" @finished="load" />

  <div v-if="!programs && !failure" class="flex flex-col gap-4" aria-busy="true"><Skeleton class="h-40 w-full" /></div>
  <EmptyState v-else-if="programs && !programs.length" :title="t('admin.publication.empty')" bordered />

  <Card v-for="program in programs" :key="program.id" class="flex flex-col gap-4 p-5">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h2 class="flex items-center gap-2 text-body-lg font-semibold">
        {{ program.acronym }}
        <Badge v-if="live(program)" variant="soft" intent="success" size="sm">{{ t("admin.publication.liveVersion", { version: live(program)!.version }) }}</Badge>
        <Badge v-else variant="soft" size="sm">{{ t("admin.publication.offline") }}</Badge>
        <Badge v-if="frozen(program)" variant="soft" intent="blue" size="sm">{{ t("admin.publication.frozen") }}</Badge>
      </h2>
      <div class="flex flex-wrap gap-2">
        <Button v-if="live(program) && !frozen(program)" variant="outline" size="sm" @click="ask({ kind: 'freeze', program })">{{ t("admin.publication.freeze") }}</Button>
        <Button v-if="frozen(program)" variant="outline" size="sm" @click="ask({ kind: 'unfreeze', program })">{{ t("admin.publication.unfreeze") }}</Button>
        <Button v-if="live(program)" variant="outline" size="sm" :disabled="frozen(program)" @click="ask({ kind: 'unpublish', program })">{{ t("admin.publication.unpublish") }}</Button>
      </div>
    </div>
    <Alert v-if="!program.publish_enabled" variant="soft" intent="warning">{{ t("admin.publication.disabled") }}</Alert>
    <p v-if="frozen(program)" class="text-body-sm text-muted-foreground">{{ t("admin.publication.frozenNote") }}</p>

    <div v-if="program.runs.length" class="flex flex-wrap items-end gap-3">
      <Select :id="`publicar-run-${program.id}`" v-model="chosen[program.id]" :options="runOptions(program)" :label="t('admin.publication.run')" class="w-full max-w-md" />
      <Button variant="primary" :disabled="!program.publish_enabled || frozen(program) || !chosen[program.id]" @click="ask({ kind: 'publish', program })">
        {{ t("admin.publication.publish") }}
      </Button>
    </div>
    <EmptyState v-else :title="t('admin.publication.noRuns')" bordered />

    <h3 class="text-body-md font-semibold">{{ t("admin.publication.history") }}</h3>
    <EmptyState v-if="!program.snapshots.length" :title="t('admin.publication.noSnapshots')" bordered />
    <div v-else class="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead scope="col">{{ t("admin.publication.version") }}</TableHead>
            <TableHead scope="col">{{ t("admin.publication.runColumn") }}</TableHead>
            <TableHead scope="col">{{ t("admin.publication.status") }}</TableHead>
            <TableHead scope="col">{{ t("admin.publication.publishedAt") }}</TableHead>
            <TableHead scope="col" class="text-right">{{ t("admin.publication.works") }}</TableHead>
            <TableHead scope="col"><span class="sr-only">{{ t("admin.publication.actions") }}</span></TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow v-for="snapshot in program.snapshots" :key="snapshot.id">
            <TableHead scope="row" class="font-normal tabular-nums">v{{ snapshot.version }}</TableHead>
            <TableCell class="tabular-nums">{{ snapshot.run_id }}</TableCell>
            <TableCell>
              <Badge variant="soft" :intent="snapshot.active ? 'success' : INTENT[snapshot.status]" size="sm">
                {{ snapshot.active ? t("admin.publication.live") : t(`admin.publication.state.${snapshot.status}`) }}
              </Badge>
            </TableCell>
            <TableCell class="tabular-nums">{{ when(snapshot.published_at) }}</TableCell>
            <TableCell class="text-right tabular-nums">{{ snapshot.counts.paper ?? "—" }}</TableCell>
            <TableCell class="text-right">
              <Button v-if="!snapshot.active" variant="ghost" size="sm" :disabled="frozen(program)" @click="ask({ kind: 'rollback', program, snapshot })">
                {{ t("admin.publication.rollback") }}
              </Button>
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>
  </Card>

  <AlertDialog v-model:open="open">
    <AlertDialogContent v-if="pending">
      <AlertDialogHeader>
        <AlertDialogTitle>{{ t(`admin.publication.confirm.${pending.kind}.title`, { program: pending.program.acronym, version: pending.snapshot?.version ?? "" }) }}</AlertDialogTitle>
        <AlertDialogDescription>{{ t(`admin.publication.confirm.${pending.kind}.text`) }}</AlertDialogDescription>
      </AlertDialogHeader>
      <AlertDialogFooter>
        <AlertDialogCancel>{{ t("admin.publication.cancel") }}</AlertDialogCancel>
        <AlertDialogAction :tone="pending.kind === 'unpublish' ? 'danger' : undefined" @click="confirm">{{ t(`admin.publication.${pending.kind}`) }}</AlertDialogAction>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
</template>
