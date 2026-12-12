<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { admin, type AdminProgram } from "@/admin/api";
import ProgramSettings from "@/admin/ProgramSettings.vue";
import { useFailure } from "@/admin/useFailure";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { PageHeader } from "@/ui/page-header";
import { Skeleton } from "@/ui/skeleton";

const { t } = useI18n();
const { failure, attempt } = useFailure();
const programs = ref<AdminProgram[]>();
const saved = ref<number>();
const oai = ref<Awaited<ReturnType<typeof admin.testOai>>>();
const testing = ref(false);

const load = async () => (programs.value = await admin.programs());
onMounted(() => attempt(load));

const change = (program: AdminProgram, field: "process_enabled" | "publish_enabled" | "survey_url", value: unknown) => attempt(async () => {
  saved.value = undefined;
  await admin.changeProgram(program.id, { [field]: value });
  saved.value = program.id;
  await load();
});

async function test() {
  testing.value = true;
  oai.value = await attempt(admin.testOai);
  testing.value = false;
}
</script>

<template>
  <article class="flex flex-col gap-12">
    <PageHeader :title="t('admin.nav.programs')" :description="t('admin.programs.lead')" :bordered="false">
      <template #actions><Button variant="outline" :loading="testing" @click="test">{{ t("admin.programs.test") }}</Button></template>
    </PageHeader>
    <Alert v-if="oai" variant="soft" :intent="oai.ok ? 'success' : 'warning'" role="status">
      {{ oai.ok ? t("admin.programs.oaiOk", { name: oai.repositoryName, url: oai.url }) : t("admin.programs.oaiFailed", { url: oai.url, error: oai.error }) }}
    </Alert>
    <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>

    <Skeleton v-if="!programs && !failure" class="h-40 w-full" />
    <ul v-else class="border-t border-border">
      <li v-for="program in programs" :key="program.id" class="border-b border-border py-8 last:border-b-0">
        <ProgramSettings :program="program" :saved="saved === program.id" @change="(field, value) => change(program, field, value)" />
      </li>
    </ul>
  </article>
</template>
