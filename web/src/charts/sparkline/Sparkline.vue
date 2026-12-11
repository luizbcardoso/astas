<script setup lang="ts">
import { computed, useId, type HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";
import { sparklineVariants, type SparklineVariants } from ".";

interface Props {
  data: number[];
  height?: number;
  intent?: SparklineVariants["intent"] | "auto";
  area?: boolean;
  label?: string;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  height: 40,
  intent: "auto",
  area: true,
});

const width = 100;
const inset = 2;
const gradientId = `${useId()}-sparkline`;

const resolvedIntent = computed<SparklineVariants["intent"]>(() => {
  if (props.intent !== "auto") return props.intent;
  const first = props.data[0] ?? 0;
  const last = props.data[props.data.length - 1] ?? 0;
  return last >= first ? "success" : "danger";
});

const points = computed(() => {
  const values = props.data;
  if (values.length === 0) return [];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const step = values.length > 1 ? width / (values.length - 1) : 0;
  const usable = props.height - inset * 2;
  return values.map((value, index) => [
    values.length > 1 ? index * step : width / 2,
    inset + usable - ((value - min) / range) * usable,
  ]);
});

const linePath = computed(() =>
  points.value
    .map(([x, y], index) => `${index === 0 ? "M" : "L"}${x},${y}`)
    .join(" "),
);

const areaPath = computed(() =>
  points.value.length > 1
    ? `${linePath.value} L${width},${props.height} L0,${props.height} Z`
    : "",
);
</script>

<template>
  <svg
    :viewBox="`0 0 ${width} ${height}`"
    :height="height"
    preserveAspectRatio="none"
    :role="label ? 'img' : undefined"
    :aria-label="label"
    :aria-hidden="label ? undefined : 'true'"
    :class="cn(sparklineVariants({ intent: resolvedIntent }), props.class)"
  >
    <defs v-if="area">
      <linearGradient :id="gradientId" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="currentColor" stop-opacity="0.25" />
        <stop offset="100%" stop-color="currentColor" stop-opacity="0" />
      </linearGradient>
    </defs>
    <path v-if="area && areaPath" :d="areaPath" :fill="`url(#${gradientId})`" />
    <path
      :d="linePath"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      stroke-linejoin="round"
      vector-effect="non-scaling-stroke"
    />
  </svg>
</template>
