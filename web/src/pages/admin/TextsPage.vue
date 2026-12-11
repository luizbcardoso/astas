<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { admin, AdminError, type TextsStatus } from "@/admin/api";
import JobCard from "@/admin/JobCard.vue";
import { Alert } from "@/ui/alert";
import { Badge } from "@/ui/badge";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { EmptyState } from "@/ui/empty-state";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";

/** Version choice and sections, Qwen3 tokens, embeddings, and the works that need a look. */
const { t, n } = useI18n();
const status = ref<TextsStatus>();
const watching = ref<number>();
const failure = ref("");

async function load() {
  status.value = await admin.texts();
  watching.value = status.value.running[0]?.id ?? watching.value;
}
onMounted(load);

async function start(kind: string) {
  failure.value = "";
  try {
    watching.value = (await admin.startJob(kind)).id;
  } catch (error) {
    failure.value = t(`admin.errors.${error instanceof AdminError ? error.code : "error"}`, t("admin.errors.error"));
  }
}

const KINDS = ["resumo", "abstract", "introduction", "conclusion"] as const;
const STATES = ["found", "omitted", "out_of_range", "missing"] as const;
const context = computed(() => status.value?.last_tokens?.result?.context as { median: number; p95: number; max: number } | undefined);
const fit = computed(() => status.value?.last_tokens?.result?.fit as { budget: number; over_budget: string[]; over_window: string[] } | undefined);
const ISSUE_INTENT: Record<string, "warning" | "danger" | "neutral"> = { text_partial_only: "warning", text_none: "danger" };
</script>

<template>
  <header class="flex flex-col gap-2">
    <h1 tabindex="-1" class="text-heading-3 font-semibold">{{ t("admin.nav.texts") }}</h1>
    <p class="max-w-prose text-body-md text-muted-foreground">{{ t("admin.texts.lead") }}</p>
  </header>

  <div class="flex flex-wrap gap-3">
    <Button @click="start('extract')">{{ t("admin.texts.extract") }}</Button>
    <Button variant="outline" @click="start('tokens')">{{ t("admin.texts.tokens") }}</Button>
    <Button variant="outline" @click="start('embed')">{{ t("admin.texts.embed") }}</Button>
  </div>
  <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>
  <JobCard v-if="watching" :job-id="watching" @finished="load" />

  <section v-if="status" class="grid grid-cols-1 gap-6">
    <Card class="flex flex-col gap-3 p-5">
      <h2 class="text-body-md font-semibold">{{ t("admin.texts.sections") }}</h2>
      <p class="text-body-sm tabular-nums text-muted-foreground">
        {{ t("admin.texts.works", { n: status.works }) }} ·
        <template v-for="(count, name, index) in status.text_status" :key="name">{{ index ? " · " : "" }}{{ t(`admin.texts.status.${name}`) }} {{ count }}</template>
      </p>
      <div class="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead scope="col">{{ t("admin.texts.section") }}</TableHead>
              <TableHead v-for="state in STATES" :key="state" scope="col" class="text-right">{{ t(`admin.texts.state.${state}`) }}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="kind in KINDS" :key="kind">
              <TableHead scope="row" class="font-normal">{{ t(`admin.texts.kind.${kind}`) }}</TableHead>
              <TableCell v-for="state in STATES" :key="state" class="text-right tabular-nums">{{ status.sections[kind]?.[state] ?? 0 }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
    </Card>

    <Card class="flex flex-col gap-3 p-5">
      <h2 class="text-body-md font-semibold">{{ t("admin.texts.context") }}</h2>
      <p v-if="!context" class="text-body-sm text-muted-foreground">{{ t("admin.texts.noTokens") }}</p>
      <dl v-else class="grid grid-cols-3 gap-3">
        <div v-for="key in (['median', 'p95', 'max'] as const)" :key="key" class="flex flex-col">
          <dt class="text-body-sm text-muted-foreground">{{ t(`admin.texts.${key}`) }}</dt>
          <dd class="text-heading-5 font-semibold tabular-nums">{{ n(Math.round(context[key])) }}</dd>
        </div>
      </dl>
      <p v-if="fit" class="text-body-sm tabular-nums">{{ t("admin.texts.fit", { budget: n(fit.budget), over: fit.over_budget.length, overWindow: fit.over_window.length }) }}</p>
      <h3 class="text-body-sm font-semibold">{{ t("admin.texts.abstractEn") }}</h3>
      <p class="text-body-sm tabular-nums">
        <template v-for="(count, source, index) in status.abstract_en" :key="source">{{ index ? " · " : "" }}{{ t(`admin.texts.source.${source}`) }} {{ count }}</template>
      </p>
      <h3 class="text-body-sm font-semibold">{{ t("admin.texts.embeddings") }}</h3>
      <p class="text-body-sm tabular-nums">{{ t("admin.texts.embedded", { abstract: status.embeddings.abstract ?? 0, profile: status.embeddings.profile ?? 0 }) }}</p>
    </Card>
  </section>

  <section v-if="status" class="flex flex-col gap-4" aria-labelledby="atencao">
    <h2 id="atencao" class="text-heading-5 font-semibold">{{ t("admin.texts.attention") }}</h2>
    <EmptyState v-if="!status.attention.length" :title="t('admin.texts.none')" bordered />
    <ul v-else class="flex flex-col gap-3">
      <li v-for="work in status.attention" :key="work.handle">
        <Card class="flex flex-col gap-2 p-4">
          <p class="text-body-sm"><span class="font-semibold tabular-nums">{{ work.handle }}</span> · {{ work.title }}</p>
          <p class="flex flex-wrap gap-2">
            <Badge v-for="issue in work.issues" :key="issue" variant="soft" :intent="ISSUE_INTENT[issue] ?? 'neutral'" size="sm">{{ t(`admin.texts.issue.${issue}`) }}</Badge>
          </p>
          <p class="text-body-sm tabular-nums text-muted-foreground">
            {{ work.file }}
            <template v-for="(section, kind) in work.sections" :key="kind"> · {{ t(`admin.texts.kind.${kind}`) }} p. {{ section.pages[0] }}–{{ section.pages[1] }} ({{ n(section.chars) }})</template>
          </p>
        </Card>
      </li>
    </ul>
  </section>
</template>
