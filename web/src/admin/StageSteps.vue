<script setup lang="ts">
import { useI18n } from "vue-i18n";
import type { Job } from "@/admin/api";
import JobCard from "@/admin/JobCard.vue";
import { useTime } from "@/admin/useTime";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";

defineProps<{ steps: { key: string; action: string; text: string; last?: Job | null; start: () => void }[]; watching?: number; failure: string }>();
defineEmits<{ finished: [] }>();
const { t } = useI18n();
const { when } = useTime();
</script>

<template>
  <div class="flex flex-col gap-6">
    <ul class="border-y border-border">
      <li v-for="(step, index) in steps" :key="step.key" class="flex flex-col gap-3 border-b border-border py-4 last:border-b-0 tablet:flex-row tablet:items-center tablet:justify-between tablet:gap-8">
        <div class="flex flex-col gap-0.5">
          <p class="max-w-prose text-body-md text-pretty">{{ step.text }}</p>
          <p v-if="step.last?.finished_at" class="text-body-sm text-muted-foreground">{{ t("admin.lastTime", { date: when(step.last.finished_at) }) }}</p>
        </div>
        <Button :variant="index ? 'outline' : 'primary'" class="shrink-0 self-start tablet:self-center" @click="step.start">{{ step.action }}</Button>
      </li>
    </ul>
    <Alert v-if="failure" variant="soft" intent="danger" role="alert">{{ failure }}</Alert>
    <JobCard v-if="watching" :job-id="watching" @finished="$emit('finished')" />
  </div>
</template>
