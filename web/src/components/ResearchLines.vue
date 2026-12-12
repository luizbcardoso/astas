<script setup lang="ts">
import { computed } from "vue";
import type { LineCounts } from "@/api";
import { useDashboard } from "@/composables/useDashboard";
import { ribbons } from "@/ribbons";

const props = defineProps<{ lines: LineCounts }>();
const { t, to, text, number } = useDashboard();

const LEAST = 0.28;
const TINTS = [1, 0.6, 0.35];
const ai = computed(() => props.lines.lines.reduce((sum, line) => sum + line.ai, 0));
const flows = computed(() => {
  const { lines, none } = props.lines;
  const parts = [
    ...lines.filter((line) => line.works).sort((a, b) => b.works - a.works).map((line, index) => ({ ...line, opacity: TINTS[index] ?? TINTS[TINTS.length - 1], outside: false })),
    ...(none.works ? [{ id: 0, label: null, works: none.works, opacity: 0.25, outside: true }] : []),
  ];
  return ribbons(parts, LEAST);
});
</script>

<template>
  <div class="flex flex-col gap-4">
    <div class="grid h-[calc(var(--flows)*8rem)] grid-cols-[minmax(0,1fr)_minmax(0,3fr)] gap-x-1 min-[640px]:h-[calc(var(--flows)*6.5rem)] min-[640px]:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]" :style="{ '--flows': flows.length }">
      <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none" class="size-full">
        <path v-for="flow in flows" :key="flow.id" :d="flow.path" :opacity="flow.opacity" :class="flow.outside ? 'fill-foreground' : 'fill-primary'" />
      </svg>
      <ul class="flex min-h-0 flex-col">
        <li v-for="flow in flows" :key="flow.id" class="flex items-center" :style="{ height: `${flow.height}%` }">
          <p v-if="flow.outside" class="px-3 text-body-sm text-pretty text-muted-foreground">{{ t("lines.none", flow.works) }}</p>
          <RouterLink v-else :to="to('works', {}, { line: flow.id })" class="flex flex-1 flex-col gap-0.5 rounded-lg px-3 py-2 outline-none transition-colors duration-75 hover:bg-foreground/[0.07] focus-visible:ring-2 focus-visible:ring-ring">
            <span class="text-body-sm font-medium text-pretty" :lang="text(flow.label).lang">{{ text(flow.label).text }}</span>
            <span class="text-body-sm text-muted-foreground tabular-nums">{{ t("topics.size", { n: number(flow.works) }, flow.works) }}</span>
          </RouterLink>
        </li>
      </ul>
    </div>
    <p v-if="ai" class="text-body-sm text-pretty text-muted-foreground">{{ t("lines.ai", ai) }}</p>
  </div>
</template>
