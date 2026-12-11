<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";

export interface ChartLegendItem {
  name: string;
  color: string;
}

interface Props {
  items: ChartLegendItem[];
  class?: HTMLAttributes["class"];
}

const props = defineProps<Props>();
</script>

<template>
  <ul :class="cn('flex flex-wrap items-center gap-x-4 gap-y-1.5', props.class)">
    <li
      v-for="item in items"
      :key="item.name"
      class="inline-flex items-center gap-1.5 text-caption leading-none text-muted-foreground"
    >
      <span
        class="block size-2.5 shrink-0 rounded-full"
        :style="{ backgroundColor: item.color }"
      />
      {{ item.name }}
    </li>
  </ul>
</template>
