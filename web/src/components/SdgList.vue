<script setup lang="ts">
import type { Sdg } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

defineProps<{ sdgs: (Sdg & { works?: number })[]; topic?: string }>();
const { t, to, text } = useDashboard();

function ink(color: string) {
  const [red, green, blue] = [1, 3, 5].map((at) => (parseInt(color.slice(at, at + 2), 16) / 255) ** 2.2);
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue > 0.2 ? "var(--color-obsidian-900)" : "#fff";
}
</script>

<template>
  <ul class="flex flex-col">
    <li v-for="sdg in sdgs" :key="sdg.id" class="flex">
      <RouterLink :to="to('works', {}, { sdg: sdg.id, ...(topic && { topic }) })" class="flex flex-1 gap-3 rounded-lg px-3 py-2 outline-none transition-colors duration-75 hover:bg-foreground/[0.07] focus-visible:ring-2 focus-visible:ring-ring">
        <span class="grid size-9 shrink-0 place-items-center rounded-sm text-body-md font-bold tabular-nums" :style="{ backgroundColor: sdg.color, color: ink(sdg.color) }"><span class="sr-only">{{ t("sdg.code", { id: "" }) }}</span>{{ sdg.id }}</span>
        <span class="flex min-w-0 flex-col justify-center gap-0.5">
          <span class="text-body-sm font-medium text-pretty">{{ text(sdg.name).text }}</span>
          <span v-if="sdg.works" class="text-body-sm text-muted-foreground tabular-nums">{{ t("sdg.works", sdg.works) }}</span>
        </span>
      </RouterLink>
    </li>
  </ul>
</template>
