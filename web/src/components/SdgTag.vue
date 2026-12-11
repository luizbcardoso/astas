<script setup lang="ts">
import type { Sdg } from "@/api";
import { useDashboard } from "@/composables/useDashboard";
import { Badge } from "@/ui/badge";

/** "ODS 13 · Clima", the official colour only as a dot (the number is always written); full name hidden. */
defineProps<{ sdg: Sdg }>();
const { t, text } = useDashboard();
</script>

<template>
  <Badge variant="modern" intent="neutral" size="md" class="h-auto max-w-full py-1">
    <template #icon><span aria-hidden="true" class="size-2.5 shrink-0 rounded-full" :style="{ backgroundColor: sdg.color }" /></template>
    <span class="whitespace-normal">{{ t("sdg.tag", { id: sdg.id, name: text(sdg.short).text }) }}</span><span class="sr-only">: {{ text(sdg.name).text }}</span>
  </Badge>
</template>
