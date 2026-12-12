<script setup lang="ts">
import { computed } from "vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { ribbons, thickness } from "@/ribbons";

const props = defineProps<{ works: number; facets: { kind: string; items: { name: string; works: number }[] }[] }>();
const { t, number } = useDashboard();
const isPhone = useMediaQuery("(max-width: 639.98px)");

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
  <div v-if="isPhone" class="flex flex-col gap-10">
    <div v-for="group in groups" :key="group.kind" class="flex flex-col gap-4">
      <h3 class="text-body-md font-semibold">{{ t(`facets.${group.kind}`) }}</h3>
      <ul class="flex flex-col gap-4">
        <li v-for="part in group.parts" :key="part.name" class="flex flex-col gap-2 text-body-sm">
          <span class="flex items-baseline justify-between gap-4">
            <span class="min-w-0 font-medium text-pretty">{{ part.name }}</span>
            <span class="shrink-0 text-muted-foreground tabular-nums">{{ t("topics.size", { n: number(part.works) }, part.works) }}</span>
          </span>
          <span aria-hidden="true" class="h-2.5 overflow-hidden rounded-full bg-muted"><span class="block h-full rounded-full bg-primary" :style="{ width: `${(100 * part.works) / works}%` }" /></span>
        </li>
      </ul>
    </div>
  </div>
  <div v-else class="relative grid grid-cols-2" :style="{ '--rows': rows }">
    <div v-for="(side, index) in sides" :key="side.kind" class="flex min-w-0 flex-col gap-4" :class="index === 0 ? 'text-right' : 'items-end *:text-left'">
      <h3 class="flex items-end text-body-md font-semibold h-13 w-1/2 px-4 desktop:h-auto desktop:w-52" :class="index === 0 ? 'justify-end pl-0' : 'pr-0'">{{ t(`facets.${side.kind}`) }}</h3>
      <div class="flex h-[calc(var(--rows)*6.5rem)] w-full" :class="index === 0 && 'flex-row-reverse'">
        <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none" class="h-full w-auto min-w-0 flex-1 overflow-visible [&_*]:[vector-effect:non-scaling-stroke]" :class="index === 0 && '-scale-x-100'">
          <path v-for="flow in side.flows" :key="flow.name" :d="flow.path" stroke-width="2" class="fill-[color-mix(in_oklab,var(--primary)_34%,var(--background))] stroke-background" />
          <path v-for="flow in side.flows" :key="flow.name" :d="flow.cap" stroke-width="6" stroke-linecap="round" class="stroke-primary" />
          <path :d="`M0,${(100 - whole) / 2} v${whole}`" stroke-width="10" stroke-linecap="round" class="stroke-primary" />
        </svg>
        <ul class="flex w-1/2 flex-none flex-col px-4 desktop:w-52" :class="index === 0 ? 'pl-0' : 'pr-0'">
          <li v-for="flow in side.flows" :key="flow.name" class="flex flex-col justify-center text-body-sm" :style="{ height: `${flow.height}%` }">
            <span class="line-clamp-3 shrink-0 font-medium text-pretty">{{ flow.name }}</span>
            <span class="text-muted-foreground tabular-nums">{{ t("topics.size", { n: number(flow.works) }, flow.works) }}</span>
          </li>
        </ul>
      </div>
    </div>
    <p v-if="sides.length > 1" aria-hidden="true" class="absolute inset-x-0 top-0 flex h-13 items-end justify-center text-body-md font-semibold tabular-nums desktop:h-auto">{{ t("topics.size", { n: number(works) }, works) }}</p>
  </div>
</template>
