<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { admin, AdminError, type AdminProgram } from "@/admin/api";
import ProgramCard from "@/admin/ProgramCard.vue";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";

/** Which programs to process and publish, the questionnaire link, and the OAI-PMH connection test. */
const { t } = useI18n();
const programs = ref<AdminProgram[]>([]);
const saved = ref<number>();
const failure = ref("");
const oai = ref<Awaited<ReturnType<typeof admin.testOai>>>();
const testing = ref(false);

async function load() {
  programs.value = await admin.programs();
}
onMounted(load);

async function change(program: AdminProgram, field: "process_enabled" | "publish_enabled" | "survey_url", value: unknown) {
  failure.value = "";
  try {
    await admin.changeProgram(program.id, { [field]: value });
    saved.value = program.id;
    await load();
  } catch (error) {
    failure.value = t(`admin.errors.${error instanceof AdminError ? error.code : "error"}`, t("admin.errors.error"));
  }
}

async function test() {
  failure.value = "";
  testing.value = true;
  try {
    oai.value = await admin.testOai();
  } catch (error) {
    failure.value = t(`admin.errors.${error instanceof AdminError ? error.code : "error"}`, t("admin.errors.error"));
  } finally {
    testing.value = false;
  }
}
</script>

<template>
  <header class="flex flex-col gap-2">
    <h1 tabindex="-1" class="text-heading-3 font-semibold">{{ t("admin.nav.programs") }}</h1>
    <p class="max-w-prose text-body-md text-muted-foreground">{{ t("admin.programs.lead") }}</p>
  </header>

  <Card class="flex flex-col gap-3 p-5">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h2 class="text-body-md font-semibold">{{ t("admin.programs.oai") }}</h2>
      <Button variant="outline" :loading="testing" @click="test">{{ t("admin.programs.test") }}</Button>
    </div>
    <p v-if="oai" class="text-body-sm" role="status">
      <template v-if="oai.ok">{{ t("admin.programs.oaiOk", { name: oai.repositoryName, url: oai.url }) }}</template>
      <template v-else>{{ t("admin.programs.oaiFailed", { url: oai.url, error: oai.error }) }}</template>
    </p>
  </Card>

  <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>

  <ul class="flex flex-col gap-4">
    <li v-for="program in programs" :key="program.id">
      <ProgramCard :program="program" :saved="saved === program.id" @change="(field, value) => change(program, field, value)" />
    </li>
  </ul>
</template>
