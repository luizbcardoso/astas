<script setup lang="ts">
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { admin } from "@/admin/api";
import FactList from "@/admin/FactList.vue";
import StageSteps from "@/admin/StageSteps.vue";
import { useStage } from "@/admin/useStage";
import { useTime } from "@/admin/useTime";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

const { t, n } = useI18n();
const { when } = useTime();
const { status, watching, failure, load, start } = useStage(admin.harvest);

const last = computed(() => status.value?.last_harvest);
const web = computed(() => (status.value?.web_check?.result?.collections ?? {}) as Record<string, { oai: number; web: number; oai_only?: string[] }>);
const steps = computed(() => [
  { key: "update", last: last.value?.result.mode === "incremental" ? last.value : null, start: () => start("harvest", "incremental") },
  { key: "full", last: last.value?.result.mode === "full" ? last.value : null, start: () => start("harvest", "full") },
  { key: "check", last: status.value?.web_check, start: () => start("web_check") },
].map((step) => ({ ...step, action: t(`admin.harvest.${step.key}`), text: t(`admin.harvest.steps.${step.key}`) })));
const facts = computed(() => (["new", "changed", "unchanged", "deleted"] as const).map((key) => ({ label: t(`admin.harvest.${key}`), value: n(last.value?.result[key] ?? 0) })));
</script>

<template>
  <article class="flex flex-col gap-12">
    <PageHeader :title="t('admin.nav.harvest')" :description="t('admin.harvest.lead')" :bordered="false" />
    <StageSteps :steps="steps" :watching="watching" :failure="failure" @finished="load" />

    <div v-if="status" class="grid grid-cols-1 gap-x-16 gap-y-12 desktop:grid-cols-2">
      <section class="flex flex-col gap-6">
        <SectionHeader :title="t('admin.harvest.last')" :description="last ? when(last.finished_at) : t('admin.harvest.never')" :bordered="false" />
        <template v-if="last">
          <FactList :facts="facts" />
          <p class="text-body-sm text-muted-foreground tabular-nums">{{ t("admin.harvest.declared", { received: n(last.result.received ?? 0), size: n(last.result.complete_list_size ?? 0) }) }}</p>
        </template>
      </section>

      <section class="flex flex-col gap-4">
        <SectionHeader :title="t('admin.harvest.collections')" :description="t('admin.harvest.total', { n: n(status.records), deleted: n(status.deleted) })" :bordered="false" />
        <div class="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{{ t("admin.harvest.collection") }}</TableHead>
                <TableHead scope="col" class="text-right">{{ t("admin.harvest.here") }}</TableHead>
                <TableHead scope="col" class="text-right">{{ t("admin.harvest.web") }}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow v-for="(count, collection) in status.per_collection" :key="collection">
                <TableHead scope="row" class="font-normal tabular-nums">{{ collection }}</TableHead>
                <TableCell class="text-right tabular-nums">{{ n(count) }}</TableCell>
                <TableCell class="text-right tabular-nums">
                  {{ web[collection] ? n(web[collection].web) : "—" }}
                  <span v-if="web[collection]?.oai_only?.length" class="block text-caption text-muted-foreground">{{ t("admin.harvest.oaiOnly", { items: web[collection].oai_only!.join(", ") }) }}</span>
                </TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
      </section>
    </div>
  </article>
</template>
