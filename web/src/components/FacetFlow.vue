<script setup lang="ts">
import { computed } from "vue";
import { useDashboard } from "@/composables/useDashboard";
import { ribbons, thickness } from "@/ribbons";

const props = defineProps<{ works: number; facets: { kind: string; items: { name: string; works: number }[] }[] }>();
const { t, number } = useDashboard();

const SHOWN = 5;
const LEAST = 0.25;
const groups = computed(() => props.facets.map(({ kind, items }) => {
  const rest = items.slice(SHOWN);
  const parts = rest.length > 1
    ? [...items.slice(0, SHOWN), { name: t("facets.others", { names: rest.map((item) => item.name).join(", ") }), works: rest.reduce((sum, item) => sum + item.works, 0) }]
    : items;
  return { kind, parts };
}));
const whole = computed(() => Math.min(...groups.value.map((group) => thickness(group.parts, LEAST))));
const sides = computed(() => groups.value.map(({ kind, parts }) => ({ kind, flows: ribbons(parts, LEAST, whole.value) })));
const rows = computed(() => Math.max(...sides.value.map((side) => side.flows.length), 3));
</script>

<template>
  <div class="relative grid gap-y-10 min-[640px]:grid-cols-2" :style="{ '--rows': rows }">
    <div v-for="(side, index) in sides" :key="side.kind" class="flex min-w-0 flex-col gap-4" :class="index === 0 ? 'min-[640px]:text-right' : 'min-[640px]:items-end min-[640px]:*:text-left'">
      <h3 class="flex items-end text-body-md font-semibold min-[640px]:h-13 min-[640px]:w-1/2 min-[640px]:px-4 desktop:h-auto desktop:w-52" :class="index === 0 ? 'min-[640px]:justify-end min-[640px]:pl-0' : 'min-[640px]:pr-0'">{{ t(`facets.${side.kind}`) }}</h3>
      <div class="flex h-[calc(var(--rows)*6.5rem)] w-full" :class="index === 0 && 'min-[640px]:flex-row-reverse'">
        <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none" class="ml-1.25 h-full w-1/4 shrink-0 overflow-visible min-[640px]:ml-0 min-[640px]:w-auto min-[640px]:min-w-0 min-[640px]:flex-1 [&_*]:[vector-effect:non-scaling-stroke]" :class="index === 0 && 'min-[640px]:-scale-x-100'">
          <path v-for="flow in side.flows" :key="flow.name" :d="flow.path" stroke-width="2" class="fill-[color-mix(in_oklab,var(--primary)_34%,var(--background))] stroke-background" />
          <path v-for="flow in side.flows" :key="flow.name" :d="flow.cap" stroke-width="6" stroke-linecap="round" class="stroke-primary" />
          <path :d="`M0,${(100 - whole) / 2} v${whole}`" stroke-width="10" stroke-linecap="round" class="stroke-primary" />
        </svg>
        <ul class="flex min-w-0 flex-1 flex-col px-4 min-[640px]:w-1/2 min-[640px]:flex-none desktop:w-52" :class="index === 0 ? 'min-[640px]:pl-0' : 'min-[640px]:pr-0'">
          <li v-for="flow in side.flows" :key="flow.name" class="flex flex-col justify-center text-body-sm" :style="{ height: `${flow.height}%` }">
            <span class="line-clamp-3 shrink-0 font-medium text-pretty">{{ flow.name }}</span>
            <span class="text-muted-foreground tabular-nums">{{ t("topics.size", { n: number(flow.works) }, flow.works) }}</span>
          </li>
        </ul>
      </div>
    </div>
    <p v-if="sides.length > 1" aria-hidden="true" class="absolute inset-x-0 top-0 hidden items-end justify-center text-body-md font-semibold tabular-nums min-[640px]:flex min-[640px]:h-13 desktop:h-auto">{{ t("topics.size", { n: number(works) }, works) }}</p>
  </div>
</template>
