<script setup lang="ts">
import type { Sdg } from "@/api";
import { useDashboard } from "@/composables/useDashboard";
import { ink } from "@/ink";
import { Badge } from "@/ui/badge";

defineProps<{ sdgs: (Sdg & { works?: number })[]; topic?: string }>();
const { t, to, text } = useDashboard();
</script>

<template>
  <ul class="flex flex-col">
    <li v-for="sdg in sdgs" :key="sdg.id" class="flex">
      <RouterLink :to="to('works', {}, { sdg: sdg.id, ...(topic && { topic }) })" class="flex flex-1 rounded-lg px-3 py-2 outline-none transition-colors duration-75 hover:bg-foreground/[0.07] focus-visible:ring-2 focus-visible:ring-ring">
        <span class="flex min-w-0 flex-col justify-center gap-1.5">
          <span class="text-body-sm font-medium text-pretty">{{ text(sdg.name).text }}</span>
          <span class="flex items-center gap-x-2.5 text-body-sm text-muted-foreground tabular-nums"><Badge variant="solid" class="font-semibold" :style="{ backgroundColor: sdg.color, color: ink(sdg.color) }">{{ t("sdg.code", { id: sdg.id }) }}</Badge><span v-if="sdg.works">{{ t("sdg.works", sdg.works) }}</span></span>
        </span>
      </RouterLink>
    </li>
  </ul>
</template>
