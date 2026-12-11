<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { VisSingleContainer, VisDonut, VisTooltip } from "@unovis/vue";
import { Donut } from "@unovis/ts";
import {
  ChartContainer,
  ChartDataTable,
  ChartLegend,
  chartColor,
  chartTooltip,
  type ChartLegendItem,
} from "@/charts/chart";

type Datum = Record<string, number | string>;

interface Props {
  data: Datum[];
  category: string;
  value: string;
  colors?: string[];
  height?: number;
  arcWidth?: number;
  valueFormat?: (value: number) => string;
  legend?: boolean;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  height: 200,
  arcWidth: 20,
  valueFormat: (value: number) => value.toLocaleString(),
  legend: true,
});

const colorOf = (i: number) => props.colors?.[i] ?? chartColor(i);

const total = computed(() =>
  props.data.reduce((sum, d) => sum + Number(d[props.value]), 0),
);

const valueAccessor = (d: Datum) => Number(d[props.value]);
const colorAccessor = (_d: Datum, i: number) => colorOf(i);

const legendItems = computed<ChartLegendItem[]>(() =>
  props.data.map((d, i) => ({
    name: String(d[props.category]),
    color: colorOf(i),
  })),
);

const tooltipTemplate = (arc: { data: Datum; index: number }) => {
  const d = arc.data;
  const share = total.value
    ? Math.round((Number(d[props.value]) / total.value) * 100)
    : 0;
  return chartTooltip([
    {
      label: String(d[props.category]),
      value: props.valueFormat(Number(d[props.value])),
      color: colorOf(arc.index),
      meta: `${share}%`,
    },
  ]);
};

const table = computed(() => ({
  headers: [props.category, props.value],
  rows: props.data.map((d) => [
    String(d[props.category]),
    props.valueFormat(Number(d[props.value])),
  ]),
}));

const triggers = { [Donut.selectors.segment]: tooltipTemplate };
</script>

<template>
  <ChartContainer :class="props.class">
    <div class="relative">
      <VisSingleContainer :data="data" :height="height">
        <VisDonut
          :value="valueAccessor"
          :color="colorAccessor"
          :arc-width="arcWidth"
          :show-background="false"
          :pad-angle="0.02"
          :corner-radius="4"
        />
        <VisTooltip :triggers="triggers" />
      </VisSingleContainer>
      <div
        v-if="$slots.default"
        class="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center"
      >
        <slot :total="total" />
      </div>
    </div>
    <ChartLegend
      v-if="legend"
      :items="legendItems"
      class="mt-3 justify-center"
    />
    <ChartDataTable :headers="table.headers" :rows="table.rows" />
  </ChartContainer>
</template>
