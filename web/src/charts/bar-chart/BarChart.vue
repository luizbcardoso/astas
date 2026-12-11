<script setup lang="ts">
import { computed, useId, type HTMLAttributes } from "vue";
import {
  VisXYContainer,
  VisGroupedBar,
  VisStackedBar,
  VisAxis,
  VisTooltip,
} from "@unovis/vue";
import { GroupedBar, StackedBar } from "@unovis/ts";
import {
  ChartContainer,
  ChartLegend,
  ChartDataTable,
  chartColor,
  chartTooltip,
  niceScale,
  type ChartLegendItem,
} from "@/charts/chart";

type Datum = Record<string, number | string>;

interface Series {
  key: string;
  name?: string;
  color?: string;
}

interface Props {
  data: Datum[];
  x: string;
  series: Series[];
  stacked?: boolean;
  height?: number;
  xLabel?: string;
  yLabel?: string;
  valueFormat?: (value: number) => string;
  legend?: boolean;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  stacked: false,
  height: 260,
  valueFormat: (value: number) => value.toLocaleString(),
  legend: true,
});

const padding = { top: 5, right: 5, bottom: 5, left: 5 };

const uid = useId();

const colors = computed(() =>
  props.series.map((s, i) => s.color ?? chartColor(i)),
);

const xAccessor = (_d: Datum, i: number) => i;
const yAccessors = computed(() =>
  props.series.map((s) => (d: Datum) => Number(d[s.key])),
);

const yScale = computed(() =>
  niceScale(
    props.stacked
      ? props.data.map((d) =>
          props.series.reduce((sum, s) => sum + Number(d[s.key]), 0),
        )
      : props.series.flatMap((s) => props.data.map((d) => Number(d[s.key]))),
  ),
);

const xTickFormat = (i: number) => String(props.data[i]?.[props.x] ?? "");

const legendItems = computed<ChartLegendItem[]>(() =>
  props.series.map((s, i) => ({
    name: s.name ?? s.key,
    color: colors.value[i] ?? chartColor(i),
  })),
);

const tooltipTemplate = (d: Datum) =>
  chartTooltip(
    props.series.map((s, i) => ({
      label: s.name ?? s.key,
      value: props.valueFormat(Number(d[s.key])),
      color: colors.value[i],
    })),
    String(d[props.x]),
  );

const triggers = computed(() => ({
  [(props.stacked ? StackedBar : GroupedBar).selectors.bar]: tooltipTemplate,
}));

const table = computed(() => ({
  headers: [props.x, ...props.series.map((s) => s.name ?? s.key)],
  rows: props.data.map((d) => [
    String(d[props.x]),
    ...props.series.map((s) => props.valueFormat(Number(d[s.key]))),
  ]),
}));
</script>

<template>
  <ChartContainer :class="props.class">
    <VisXYContainer
      :key="`${uid}-${stacked}`"
      :data="data"
      :height="height"
      :padding="padding"
      :y-domain="yScale.domain"
    >
      <VisStackedBar
        v-if="stacked"
        :x="xAccessor"
        :y="yAccessors"
        :color="colors"
        :rounded-corners="4"
        :bar-padding="0.3"
      />
      <VisGroupedBar
        v-else
        :x="xAccessor"
        :y="yAccessors"
        :color="colors"
        :rounded-corners="4"
        :group-padding="0.2"
        :bar-padding="0.1"
      />
      <VisAxis
        type="x"
        :tick-format="xTickFormat"
        :label="xLabel"
        :grid-line="false"
        :tick-line="false"
        :domain-line="false"
      />
      <VisAxis
        type="y"
        :tick-format="valueFormat"
        :label="yLabel"
        :tick-values="yScale.ticks"
        :tick-line="false"
        :domain-line="false"
        :grid-line="true"
      />
      <VisTooltip :triggers="triggers" />
    </VisXYContainer>
    <ChartLegend
      v-if="legend"
      :items="legendItems"
      class="mt-3 justify-center"
    />
    <ChartDataTable :headers="table.headers" :rows="table.rows" />
  </ChartContainer>
</template>
