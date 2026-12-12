<script setup lang="ts">
import { computed } from "vue";
import type { Area, TopicSummary } from "@/api";
import { AREA_ICON } from "@/areas";
import AreaSeal from "@/components/AreaSeal.vue";
import { useDashboard } from "@/composables/useDashboard";
import { EARTH_LAND, EARTH_RADIUS, EARTH_WIDTH } from "@/earth";

const props = defineProps<{ groups: { key: string; rows: { code: string; name?: TopicSummary }[] }[] }>();
const { t } = useDashboard();

const WIDTH = 1300;
const HEIGHT = 420;
const edge = EARTH_RADIUS - Math.sqrt(EARTH_RADIUS ** 2 - (WIDTH / 2) ** 2);
const ORDER = ["there", "both", "here", "neither"];
const stands = computed(() => [...props.groups].sort((a, b) => ORDER.indexOf(a.key) - ORDER.indexOf(b.key)).map((group, index) => {
  const x = ((index + 0.5) / props.groups.length - 0.5) * WIDTH;
  const areas = (Object.keys(AREA_ICON) as Area[])
    .map((area) => ({ area, count: group.rows.filter((row) => (row.name?.area ?? "multidisciplinary") === area).length }))
    .filter(({ count }) => count).sort((a, b) => b.count - a.count);
  return { ...group, areas, drop: `${((EARTH_RADIUS - Math.sqrt(EARTH_RADIUS ** 2 - x ** 2)) / WIDTH) * 100}cqw`, tilt: `${Math.asin(x / EARTH_RADIUS)}rad` };
}));
const seat = computed(() => `${88 / stands.value.length / Math.max(...stands.value.map((stand) => stand.areas.length))}cqw`);
</script>

<template>
  <nav :aria-label="t('world.summary')" class="@container overflow-hidden rounded-b-xl">
    <ul class="relative z-10 grid items-end" :style="{ gridTemplateColumns: `repeat(${stands.length}, minmax(0, 1fr))` }">
      <li v-for="stand in stands" :key="stand.key" :style="{ transform: `translateY(${stand.drop})` }">
        <a :href="`#ritmo-${stand.key}`" class="group flex flex-col items-center rounded-lg px-1 text-center outline-none focus-visible:ring-2 focus-visible:ring-ring">
          <span class="text-4xl font-semibold tabular-nums tablet:text-5xl">{{ stand.rows.length }}</span>
          <span class="mt-1 max-w-48 text-body-sm font-medium text-balance transition-colors duration-75 group-hover:text-primary-text tablet:text-body-md">{{ t(`world.${stand.key}`) }}</span>
          <span aria-hidden="true" class="-mb-3 mt-4 flex justify-center tablet:-mb-5 tablet:mt-6" :style="{ rotate: stand.tilt }">
            <span v-for="{ area, count } in stand.areas" :key="area" class="flex w-[min(1.75rem,var(--seat))] flex-col items-center tablet:w-[min(3rem,var(--seat))]" :style="{ '--seat': seat }">
              <span class="text-body-sm font-medium tabular-nums tablet:text-body-md">{{ count }}</span>
              <span class="aspect-square w-full rounded-full bg-background p-1 tablet:p-1.5"><AreaSeal :area="area" class="size-full" /></span>
            </span>
          </span>
        </a>
      </li>
    </ul>
    <div aria-hidden="true" class="max-h-52 overflow-hidden rounded-b-xl">
      <svg :viewBox="`${(EARTH_WIDTH - WIDTH) / 2} 0 ${WIDTH} ${HEIGHT}`" class="block w-full">
        <defs><clipPath id="earth"><path :d="`M${(EARTH_WIDTH - WIDTH) / 2} ${edge}a${EARTH_RADIUS} ${EARTH_RADIUS} 0 0 1 ${WIDTH} 0V${HEIGHT}h-${WIDTH}z`" /></clipPath></defs>
        <g clip-path="url(#earth)">
          <rect :width="EARTH_WIDTH" :height="HEIGHT" fill="var(--earth-sea)" />
          <path :d="EARTH_LAND" fill="var(--earth-land)" stroke="var(--earth-land)" />
        </g>
      </svg>
    </div>
  </nav>
</template>
