<script setup lang="ts">
import { computed, ref } from "vue";
import type { LineCounts } from "@/api";
import { useDashboard } from "@/composables/useDashboard";
import { chartColor } from "@/charts/chart";
import { DonutChart } from "@/charts/donut-chart";
import { ChartCard } from "@/ui/chart-card";
import { Select } from "@/ui/select";

/** The program's works per research line (the CAPES line, or the LLM's where the catalogue has none), in all
 * years or one period; the donut follows the degree card beside it, and each line opens the works list filtered. */
const props = defineProps<{ lines: LineCounts; periods: string[] }>();
const { t, to, text, number } = useDashboard();

const period = ref("all");
const periodOptions = computed(() => [
  { value: "all", label: t("home.allYears") },
  ...props.periods.map((name) => ({ value: name, label: name })),
]);
const at = (all: number, byPeriod: number[]) =>
  period.value === "all" ? all : byPeriod[props.periods.indexOf(period.value)] ?? 0;
const items = computed(() => props.lines.lines.map((line) => ({ id: line.id, name: text(line.label), works: at(line.works, line.periods) })));
const total = computed(() => items.value.reduce((sum, item) => sum + item.works, 0));
const ai = computed(() => props.lines.lines.reduce((sum, line) => sum + at(line.ai, line.ai_periods), 0));
const none = computed(() => at(props.lines.none.works, props.lines.none.periods));
</script>

<template>
  <!-- Relative + overflow-x-clip: the donut's screen-reader table (FUSE ChartDataTable, sr-only) is as wide as the long
       line names and would widen the page; the card contains it, and the tooltip stays inside the card -->
  <ChartCard :title="t('lines.title')" :description="t('lines.note')" :heading-level="2" class="relative overflow-x-clip">
    <template #actions>
      <Select id="periodo-linhas" v-model="period" :options="periodOptions" :aria-label="t('lines.periodFilter')" class="w-40" />
    </template>
    <div v-if="total" class="flex flex-wrap items-center gap-x-5 gap-y-4">
      <DonutChart
        :data="items.map((item) => ({ name: item.name.text, works: item.works }))"
        category="name" value="works" :height="96" :arc-width="11" :legend="false" :value-format="number"
        class="w-24 shrink-0"
      />
      <ul class="flex min-w-48 flex-1 flex-col gap-2 text-body-sm">
        <li v-for="(item, index) in items" :key="item.id" class="grid grid-cols-[auto_1fr_auto] items-baseline gap-x-2">
          <span aria-hidden="true" class="size-2.5 rounded-full" :style="{ backgroundColor: chartColor(index) }" />
          <RouterLink :to="to('works', {}, { line: item.id })" :lang="item.name.lang" class="text-foreground underline underline-offset-4">{{ item.name.text }}</RouterLink>
          <span class="text-right font-medium tabular-nums">{{ number(item.works) }}</span>
        </li>
      </ul>
    </div>
    <p v-else class="text-body-sm text-muted-foreground">{{ t("lines.empty") }}</p>
    <ul v-if="ai || none" class="mt-5 flex flex-col gap-1 border-t border-border pt-4 text-body-sm text-muted-foreground">
      <li v-if="ai">{{ t("lines.ai", ai) }}</li>
      <li v-if="none">{{ t("lines.none", none) }}</li>
    </ul>
  </ChartCard>
</template>
