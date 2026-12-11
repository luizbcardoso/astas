<script setup lang="ts">
import { computed, ref, type HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";
import { ChartContainer } from "@/charts/chart";
import type { BarListItem } from ".";
import { useFuseLocale } from "@/lib/locale";

interface Props {
  items: BarListItem[];
  sort?: "descending" | "ascending" | "none";
  valueFormat?: (value: number) => string;
  showConversion?: boolean;
  limit?: number;
  showMoreLabel?: string;
  showLessLabel?: string;
  barClass?: HTMLAttributes["class"];
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  sort: "descending",
  valueFormat: (value: number) => value.toLocaleString(),
  showConversion: false,
  showMoreLabel: () => useFuseLocale().barList.showMoreLabel,
  showLessLabel: () => useFuseLocale().barList.showLessLabel,
});

const expanded = ref(false);

const sorted = computed(() => {
  if (props.sort === "none") return props.items;
  const direction = props.sort === "descending" ? -1 : 1;
  return [...props.items].sort((a, b) => (a.value - b.value) * direction);
});

const max = computed(() => Math.max(0, ...props.items.map((i) => i.value)));

const rows = computed(() =>
  sorted.value.map((item, index) => {
    const previous = sorted.value[index - 1]?.value;
    return {
      ...item,
      width: max.value ? (item.value / max.value) * 100 : 0,
      conversion:
        previous && index > 0
          ? Math.round((item.value / previous) * 100)
          : undefined,
    };
  }),
);

const visible = computed(() =>
  props.limit && !expanded.value
    ? rows.value.slice(0, props.limit)
    : rows.value,
);

const canExpand = computed(
  () => !!props.limit && rows.value.length > props.limit,
);
</script>

<template>
  <ChartContainer :class="cn('flex flex-col gap-3', props.class)">
    <ul class="flex flex-col gap-3">
      <li
        v-for="row in visible"
        :key="row.name"
        class="flex flex-col gap-1.5 text-body-sm"
      >
        <div class="flex items-baseline gap-4">
          <div class="min-w-0 flex-1 truncate">
            <slot name="name" :item="row">
              <a
                v-if="row.href"
                :href="row.href"
                class="text-foreground underline-offset-4 hover:underline focus-visible:rounded-sm focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none"
              >
                {{ row.name }}
              </a>
              <span v-else class="text-foreground">{{ row.name }}</span>
            </slot>
          </div>
          <span
            v-if="showConversion"
            class="w-10 shrink-0 text-right text-caption text-muted-foreground tabular-nums"
          >
            {{ row.conversion !== undefined ? `${row.conversion}%` : "" }}
          </span>
          <span
            class="shrink-0 text-right font-medium text-foreground tabular-nums"
          >
            {{ valueFormat(row.value) }}
          </span>
        </div>
        <div
          aria-hidden="true"
          :class="cn('h-1.5 rounded-full bg-primary', barClass)"
          :style="{ width: `${row.width}%` }"
        />
      </li>
    </ul>
    <button
      v-if="canExpand"
      type="button"
      :aria-expanded="expanded"
      class="cursor-pointer self-start rounded-sm text-action-sm text-primary-text underline-offset-4 hover:underline focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none"
      @click="expanded = !expanded"
    >
      {{ expanded ? showLessLabel : showMoreLabel }}
    </button>
  </ChartContainer>
</template>
