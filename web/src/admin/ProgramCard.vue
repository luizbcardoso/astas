<script setup lang="ts">
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { AdminProgram } from "@/admin/api";
import { localized, type Language } from "@/i18n";
import { Button } from "@/ui/button";
import { Card } from "@/ui/card";
import { Input } from "@/ui/input";
import { Switch } from "@/ui/switch";

/** One program in Programas: the two switches and the questionnaire link. */
const props = defineProps<{ program: AdminProgram; saved: boolean }>();
const emit = defineEmits<{ change: [field: "process_enabled" | "publish_enabled" | "survey_url", value: unknown] }>();
const { t, locale } = useI18n();
const link = ref(props.program.survey_url ?? "");
watch(() => props.program.survey_url, (value) => (link.value = value ?? ""));
const name = () => localized(props.program.name, locale.value as Language);
</script>

<template>
  <Card class="flex flex-col gap-4 p-5">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <h2 class="text-body-lg font-semibold">
        {{ program.acronym }} <span class="font-normal text-muted-foreground">· {{ t("admin.programs.collection", { c: program.collection }) }}</span>
      </h2>
      <p class="text-body-sm tabular-nums text-muted-foreground">{{ t("admin.programs.counts", { papers: program.papers, pdfs: program.pdfs_on_disk }) }}</p>
    </div>
    <p class="text-body-sm" :lang="name().lang">{{ name().text }}</p>
    <div class="flex flex-wrap gap-6">
      <label class="flex items-center gap-3 text-body-sm">
        <Switch :model-value="program.process_enabled" @update:model-value="emit('change', 'process_enabled', $event)" />
        {{ t("admin.programs.process") }}
      </label>
      <label class="flex items-center gap-3 text-body-sm">
        <Switch :model-value="program.publish_enabled" @update:model-value="emit('change', 'publish_enabled', $event)" />
        {{ t("admin.programs.publish") }}
      </label>
    </div>
    <form class="flex flex-col gap-2 tablet:flex-row tablet:items-start" @submit.prevent="emit('change', 'survey_url', link)">
      <Input
        :id="`link-${program.id}`" v-model="link" type="url" class="flex-1" :label="t('admin.programs.survey')"
        :hint="t('admin.programs.surveyHint')" placeholder="https://forms.gle/…"
      />
      <Button type="submit" variant="outline" class="tablet:mt-6">{{ t("admin.save") }}</Button>
    </form>
    <p v-if="saved" class="text-body-sm text-success" role="status">{{ t("admin.saved") }}</p>
  </Card>
</template>
