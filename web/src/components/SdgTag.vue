<script setup lang="ts">
import type { Sdg } from "@/api";
import { useDashboard } from "@/composables/useDashboard";
import { Badge } from "@/ui/badge";

defineProps<{ sdg: Sdg }>();
const { t, text } = useDashboard();
</script>

<template>
  <Badge variant="modern" intent="neutral" size="md" class="h-auto max-w-full py-1">
    <span class="whitespace-normal">{{ t("sdg.tag", { id: sdg.id, name: text(sdg.short).text }) }}</span><span class="sr-only">: {{ text(sdg.name).text }}</span>
  </Badge>
</template>
