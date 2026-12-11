<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { admin, AdminError, type HarvestStatus } from "@/admin/api";
import JobCard from "@/admin/JobCard.vue";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

/** Incremental or full harvest, and the check of each collection against the TEDE web page. */
const { t } = useI18n();
const status = ref<HarvestStatus>();
const watching = ref<number>();
const failure = ref("");

async function load() {
  status.value = await admin.harvest();
  watching.value = status.value.running[0]?.id ?? watching.value;
}
onMounted(load);

async function start(kind: string, mode?: string) {
  failure.value = "";
  try {
    watching.value = (await admin.startJob(kind, mode)).id;
  } catch (error) {
    failure.value = t(`admin.errors.${error instanceof AdminError ? error.code : "error"}`, t("admin.errors.error"));
  }
}

const web = computed(() => (status.value?.web_check?.result?.collections ?? {}) as Record<string, { oai: number; web: number; oai_only?: string[] }>);
const last = computed(() => status.value?.last_harvest?.result ?? {});
const COUNTS = ["new", "changed", "unchanged", "deleted"] as const;
</script>

<template>
  <header class="flex flex-col gap-2">
    <h1 tabindex="-1" class="text-heading-3 font-semibold">{{ t("admin.nav.harvest") }}</h1>
    <p class="max-w-prose text-body-md text-muted-foreground">{{ t("admin.harvest.lead") }}</p>
  </header>

  <div class="flex flex-wrap gap-3">
    <Button @click="start('harvest', 'incremental')">{{ t("admin.harvest.update") }}</Button>
    <Button variant="outline" @click="start('harvest', 'full')">{{ t("admin.harvest.full") }}</Button>
    <Button variant="outline" @click="start('web_check')">{{ t("admin.harvest.check") }}</Button>
  </div>
  <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>
  <JobCard v-if="watching" :job-id="watching" @finished="load" />

  <section v-if="status" class="grid grid-cols-1 gap-6 desktop:grid-cols-2">
    <Card class="flex flex-col gap-3 p-5">
      <h2 class="text-body-md font-semibold">{{ t("admin.harvest.last") }}</h2>
      <p v-if="!status.last_harvest" class="text-body-sm text-muted-foreground">{{ t("admin.harvest.never") }}</p>
      <template v-else>
        <p class="text-body-sm text-muted-foreground">
          {{ t(`admin.harvest.mode.${last.mode}`) }} · {{ new Date(status.last_harvest.finished_at ?? "").toLocaleString() }}
        </p>
        <dl class="grid grid-cols-2 gap-3 tablet:grid-cols-4">
          <div v-for="key in COUNTS" :key="key" class="flex flex-col">
            <dt class="text-body-sm text-muted-foreground">{{ t(`admin.harvest.${key}`) }}</dt>
            <dd class="text-heading-5 font-semibold tabular-nums">{{ last[key] ?? 0 }}</dd>
          </div>
        </dl>
        <p class="text-body-sm tabular-nums">{{ t("admin.harvest.declared", { received: last.received, size: last.complete_list_size }) }}</p>
      </template>
    </Card>

    <Card class="flex flex-col gap-3 p-5">
      <h2 class="text-body-md font-semibold">{{ t("admin.harvest.collections") }}</h2>
      <div class="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead scope="col">{{ t("admin.harvest.collection") }}</TableHead>
              <TableHead scope="col" class="text-right">OAI-PMH</TableHead>
              <TableHead scope="col" class="text-right">{{ t("admin.harvest.web") }}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="(count, collection) in status.per_collection" :key="collection">
              <TableHead scope="row" class="font-normal tabular-nums">{{ collection }}</TableHead>
              <TableCell class="text-right tabular-nums">{{ count }}</TableCell>
              <TableCell class="text-right tabular-nums">
                {{ web[collection]?.web ?? "—" }}
                <span v-if="web[collection]?.oai_only?.length" class="block text-caption text-muted-foreground">
                  {{ t("admin.harvest.oaiOnly", { items: web[collection].oai_only!.join(", ") }) }}
                </span>
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <p class="text-body-sm tabular-nums text-muted-foreground">{{ t("admin.harvest.total", { n: status.records, deleted: status.deleted }) }}</p>
    </Card>
  </section>
</template>
