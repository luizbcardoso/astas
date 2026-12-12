<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { AdminProgram } from "@/admin/api";
import { localized, type Language } from "@/i18n";
import { Button } from "@/ui/button";
import { Input } from "@/ui/input";
import { Switch } from "@/ui/switch";

const props = defineProps<{ program: AdminProgram; saved: boolean }>();
const emit = defineEmits<{ change: [field: "process_enabled" | "publish_enabled" | "survey_url", value: unknown] }>();
const { t, n, locale } = useI18n();
const link = ref(props.program.survey_url ?? "");
watch(() => props.program.survey_url, (value) => (link.value = value ?? ""));
const name = computed(() => localized(props.program.name, locale.value as Language));
const SWITCHES = [{ field: "process_enabled", key: "process" }, { field: "publish_enabled", key: "publish" }] as const;
</script>

<template>
  <div class="grid grid-cols-1 gap-x-16 gap-y-6 desktop:grid-cols-2">
    <div class="flex flex-col gap-1">
      <h2 class="text-heading-6 font-semibold text-pretty" :lang="name.lang">{{ name.text }}</h2>
      <p class="flex flex-wrap gap-x-4 text-body-sm text-muted-foreground tabular-nums">
        <span>{{ program.acronym }}</span><span>{{ t("admin.programs.collection", { c: program.collection }) }}</span>
        <span>{{ t("topics.size", { n: n(program.papers) }, program.papers) }}</span><span>{{ t("admin.programs.pdfs", { n: n(program.pdfs_on_disk) }, program.pdfs_on_disk) }}</span>
      </p>
    </div>
    <div class="flex flex-col gap-5">
      <label v-for="item in SWITCHES" :key="item.field" class="flex cursor-pointer items-start gap-3">
        <Switch :model-value="program[item.field]" class="mt-0.5" @update:model-value="emit('change', item.field, $event)" />
        <span class="flex flex-col">
          <span class="text-body-md font-medium">{{ t(`admin.programs.${item.key}`) }}</span>
          <span class="text-body-sm text-pretty text-muted-foreground">{{ t(`admin.programs.${item.key}Note`) }}</span>
        </span>
      </label>
      <form class="flex items-start gap-2" @submit.prevent="emit('change', 'survey_url', link)">
        <Input :id="`link-${program.id}`" v-model="link" type="url" class="min-w-0 flex-1" :label="t('admin.programs.survey')" :hint="t('admin.programs.surveyHint')" placeholder="https://forms.gle/…" />
        <Button type="submit" variant="outline" class="mt-[1.625rem]">{{ t("admin.save") }}</Button>
      </form>
      <p v-if="saved" class="text-body-sm text-success" role="status">{{ t("admin.saved") }}</p>
    </div>
  </div>
</template>
