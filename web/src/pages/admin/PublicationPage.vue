<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { admin, type PublicationProgram, type Snapshot } from "@/admin/api";
import JobCard from "@/admin/JobCard.vue";
import { modelParts } from "@/admin/modelName";
import { useFailure } from "@/admin/useFailure";
import { useTime } from "@/admin/useTime";
import { SOFT_DARK } from "@/notice";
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
import { EmptyState } from "@/ui/empty-state";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { Select } from "@/ui/select";
import { Skeleton } from "@/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

const { t, n } = useI18n();
const { when } = useTime();
const { failure, attempt } = useFailure();
const programs = ref<PublicationProgram[]>();
const chosen = ref<Record<number, string>>({});
const watching = ref<number>();

type Action = { kind: "publish" | "unpublish" | "rollback" | "freeze" | "unfreeze"; program: PublicationProgram; snapshot?: Snapshot };
const pending = ref<Action>();
const open = ref(false);
function ask(action: Action) {
  pending.value = action;
  open.value = true;
}

const load = () => attempt(async () => {
  programs.value = await admin.publication();
  for (const program of programs.value) {
    chosen.value[program.id] ??= String(program.runs[0]?.id ?? "");
    watching.value = program.publishing[0]?.id ?? watching.value;
  }
});
onMounted(load);

const live = (program: PublicationProgram) => program.snapshots.find((s) => s.active);
const frozen = (program: PublicationProgram) => Boolean(live(program)?.frozen_at);
const runOptions = (program: PublicationProgram) => program.runs.map((run) => ({ value: String(run.id), label: t("admin.model", modelParts(run)) }));
const INTENT = { draft: "neutral", published: "success", archived: "neutral" } as const;

function confirm() {
  const action = pending.value;
  open.value = false;
  if (!action) return;
  const id = action.program.id;
  return attempt(async () => {
    if (action.kind === "publish") watching.value = (await admin.publish(id, Number(chosen.value[id]))).id;
    else if (action.kind === "unpublish") await admin.unpublish(id);
    else if (action.kind === "rollback" && action.snapshot) await admin.rollback(id, action.snapshot.id);
    else await admin.freeze(id, action.kind === "freeze");
    await load();
  });
}
const onAir = (program: PublicationProgram) => {
  const snapshot = live(program);
  return snapshot ? t("admin.publication.liveVersion", { version: snapshot.version, date: when(snapshot.published_at) }) : t("admin.publication.offline");
};
</script>

<template>
  <article class="flex flex-col gap-12">
    <PageHeader :title="t('admin.nav.publication')" :description="t('admin.publication.lead')" :bordered="false" />
    <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>
    <JobCard v-if="watching" :job-id="watching" @finished="load" />

    <Skeleton v-if="!programs && !failure" class="h-40 w-full" />
    <EmptyState v-else-if="programs && !programs.length" :title="t('admin.publication.empty')" bordered />

    <section v-for="program in programs" :key="program.id" class="flex flex-col gap-8">
      <SectionHeader :title="program.acronym" :description="onAir(program)" :bordered="false">
        <template v-if="frozen(program)" #badge><Badge variant="soft" intent="blue">{{ t("admin.publication.frozen") }}</Badge></template>
        <template v-if="live(program)" #actions>
          <Button variant="outline" @click="ask({ kind: frozen(program) ? 'unfreeze' : 'freeze', program })">{{ t(frozen(program) ? "admin.publication.unfreeze" : "admin.publication.freeze") }}</Button>
          <Button variant="outline" :disabled="frozen(program)" @click="ask({ kind: 'unpublish', program })">{{ t("admin.publication.unpublish") }}</Button>
        </template>
      </SectionHeader>
      <Alert v-if="!program.publish_enabled" variant="soft" intent="warning" :class="SOFT_DARK.warning">{{ t("admin.publication.disabled") }}</Alert>
      <p v-if="frozen(program)" class="max-w-prose text-body-md text-pretty">{{ t("admin.publication.frozenNote") }}</p>

      <div v-if="program.runs.length" class="flex flex-wrap items-end gap-3">
        <Select :id="`publicar-run-${program.id}`" v-model="chosen[program.id]" :options="runOptions(program)" :label="t('admin.publication.run')" class="w-full max-w-md" />
        <Button :disabled="!program.publish_enabled || frozen(program) || !chosen[program.id]" @click="ask({ kind: 'publish', program })">{{ t("admin.publication.publish") }}</Button>
      </div>
      <EmptyState v-else :title="t('admin.publication.noRuns')" bordered />

      <div class="flex flex-col gap-3">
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
                <TableHead scope="row" class="font-normal tabular-nums">{{ snapshot.version }}</TableHead>
                <TableCell class="tabular-nums">{{ snapshot.run_id }}</TableCell>
                <TableCell>
                  <Badge variant="soft" :intent="snapshot.active ? 'success' : INTENT[snapshot.status]" size="sm">
                    {{ snapshot.active ? t("admin.publication.live") : t(`admin.publication.state.${snapshot.status}`) }}
                  </Badge>
                </TableCell>
                <TableCell class="tabular-nums">{{ when(snapshot.published_at) }}</TableCell>
                <TableCell class="text-right tabular-nums">{{ snapshot.counts.paper ? n(snapshot.counts.paper) : "—" }}</TableCell>
                <TableCell class="text-right">
                  <Button v-if="!snapshot.active" variant="ghost" size="sm" :disabled="frozen(program)" @click="ask({ kind: 'rollback', program, snapshot })">
                    {{ t("admin.publication.rollback") }}
                  </Button>
                </TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
      </div>
    </section>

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
  </article>
</template>
