<script setup lang="ts">
import { computed } from "vue";
import type { Overview } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

const props = defineProps<{ stats: Overview["stats"]; years: Overview["per_year"] }>();
const { t, number } = useDashboard();

const columns = computed(() => props.years.map((row) => ({ ...row, works: row.master + row.doctorate })));
const most = computed(() => Math.max(...columns.value.map((row) => row.works), 1));
const FILL = { master: "bg-white", doctorate: "bg-blue-spark-400" };
const DEGREES = ["master", "doctorate"] as const;
</script>

<template>
  <div class="flex flex-col gap-6">
    <div class="flex flex-wrap items-end justify-between gap-x-10 gap-y-5">
      <h2 class="flex flex-wrap items-baseline gap-x-3"><span class="text-4xl font-semibold tabular-nums tablet:text-5xl">{{ number(stats.works) }}</span> <span class="text-body-md font-medium">{{ t("home.sinceYear", { year: stats.first_year ?? "—" }) }}</span></h2>
      <ul class="flex flex-wrap gap-x-6 gap-y-2 text-body-sm tablet:pb-1.5">
        <li v-for="degree in DEGREES" :key="degree" class="flex items-center gap-2.5">
          <span aria-hidden="true" class="size-3 rounded-xs" :class="FILL[degree]" />
          <span><span class="font-semibold tabular-nums">{{ number(stats[degree]) }}</span> {{ t(`home.degrees.${degree}`, stats[degree]) }}</span>
        </li>
      </ul>
    </div>
    <ol class="flex h-48 items-stretch gap-[3px] px-1.5 min-[640px]:px-0 min-[640px]:gap-1.5">
      <li v-for="(row, index) in columns" :key="row.year" class="flex min-w-0 flex-1 flex-col text-center text-[0.625rem] tabular-nums min-[640px]:text-caption desktop:text-body-sm">
        <span aria-hidden="true" class="flex min-h-0 flex-1 flex-col justify-end">
          <span class="pb-1.5 font-semibold">{{ row.works || "" }}</span>
          <span class="flex flex-col-reverse gap-0.5" :style="{ height: `${(row.works / most) * 88}%` }">
            <template v-for="degree in DEGREES" :key="degree"><span v-if="row[degree]" class="min-h-0 basis-0 rounded-xs" :class="FILL[degree]" :style="{ flexGrow: row[degree] }" /></template>
          </span>
        </span>
        <span aria-hidden="true" class="flex h-7 justify-center pt-2 whitespace-nowrap">
          <span class="w-0" :class="{ 'max-[639.98px]:hidden': index % 3 }"><span class="inline-block -translate-x-1/2">{{ row.year }}</span></span>
        </span>
        <span class="sr-only">{{ t("home.yearText", { year: row.year, master: row.master, doctorate: row.doctorate }) }}</span>
      </li>
    </ol>
  </div>
</template>
