<script setup lang="ts">
import type { Sdg } from "@/api";
import SdgList from "@/components/SdgList.vue";
import { useDashboard } from "@/composables/useDashboard";

defineProps<{ sdgs: (Sdg & { works: number })[] }>();
const { t } = useDashboard();

const GOALS = 17;
</script>

<template>
  <div class="flex flex-col items-center gap-x-6 gap-y-6 min-[640px]:flex-row">
    <div class="relative w-52 shrink-0">
      <svg aria-hidden="true" viewBox="0 0 100 100" class="block w-full" fill="none" stroke-width="17">
        <circle
          v-for="goal in GOALS" :key="goal" cx="50" cy="50" r="41" :pathLength="GOALS" :stroke-dasharray="`0.88 ${GOALS}`" :transform="`rotate(${(360 / GOALS) * (goal - 1) - 90} 50 50)`"
          class="stroke-foreground/10" :style="{ stroke: sdgs.find((sdg) => sdg.id === goal)?.color }"
        />
      </svg>
      <p class="absolute inset-0 flex flex-col items-center justify-center text-center"><span class="text-3xl leading-none font-semibold tabular-nums">{{ sdgs.length }}</span><span class="mt-1 max-w-20 text-body-sm leading-tight text-muted-foreground">{{ t("home.sdgsOf", { n: GOALS }) }}</span></p>
    </div>
    <SdgList :sdgs="sdgs" class="w-full min-w-0 flex-1" />
  </div>
</template>
