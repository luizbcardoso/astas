<script setup lang="ts">
import { GraduationCap } from "@lucide/vue";
import RoundFlag from "@/components/RoundFlag.vue";
import type { TrendColumn } from "@/composables/useTrend";

defineProps<{ origin: TrendColumn }>();
</script>

<template>
  <span aria-hidden="true" class="grid size-6 shrink-0 place-items-center">
    <span v-if="origin === 'program'" class="grid size-full place-items-center rounded-full bg-primary text-primary-foreground"><GraduationCap class="size-2/3" /></span>
    <svg v-else-if="origin === 'world'" viewBox="0 0 24 24" class="size-full overflow-hidden rounded-full">
      <path fill="var(--earth-sea)" d="M0 0h24v24H0z" />
      <path fill="var(--earth-land)" d="M3.500 4.500 7 2l4.500-.5 1 1.500-2 1.300.5 1.700-2 .7-1.300 1.800-1.700.2.300 1.600 1.700.7-.5.800L5 10.500 3.300 8.500 2 7zM8.500 11.500l2.300-.3 2 1.300 2.200.9.200 1.500-1.400 1.600-.4 1.700-1.700 1.300-.7 2.500-1 .3-.8-2.800.200-2.500-1.600-2zM17 6.500l1.500-1.700L22 4l3 3v10l-2.500 1-1.300-2.800.3-2.200-2.500-.2-1.800-2 .3-2.300z" />
    </svg>
    <RoundFlag v-else country="br" class="size-full" />
  </span>
</template>
