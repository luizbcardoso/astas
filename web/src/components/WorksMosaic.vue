<script setup lang="ts">
import { computed } from "vue";
import type { World } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import { useDashboard } from "@/composables/useDashboard";
import { fieldKey } from "@/openalex";

const props = defineProps<{ domains: World["domains"]; fields: World["fields"]; total: number }>();
const { t, number, percent } = useDashboard();

const TONES = [80, 64, 50, 39, 30];
const areas = computed(() => props.domains.map((domain) => {
  const area = domain.area ?? "multidisciplinary";
  return {
    ...domain, label: domain.area ? t(`areas.${domain.area}`) : domain.name, icon: AREA_ICON[area], color: AREA_VAR[area],
    fields: props.fields.filter((field) => field.area === domain.area).map((field, index) => ({
      ...field, fill: `color-mix(in oklab, var(--land-${area.replaceAll("_", "-")}) ${TONES[Math.min(index, TONES.length - 1)]}%, white)`,
    })),
  };
}));
</script>

<template>
  <div class="grid gap-x-1 gap-y-10 desktop:grid-cols-(--areas)" :style="{ '--areas': areas.map((area) => `minmax(14rem, ${area.works}fr)`).join(' ') }">
    <section v-for="area in areas" :key="area.name" :aria-label="area.label" class="group/area flex flex-col">
      <h3 class="flex items-center gap-3 pb-4">
        <span aria-hidden="true" class="grid size-11 shrink-0 place-items-center rounded-full" :style="{ color: area.color, backgroundColor: `color-mix(in oklab, ${area.color} 22%, var(--background))` }"><component :is="area.icon" class="size-3/5" /></span>
        <span class="flex flex-col">
          <span class="text-body-lg font-semibold">{{ area.label }}</span>
          <span class="text-body-sm font-normal text-muted-foreground tabular-nums">{{ t("topics.size", area.works) }} ({{ percent(area.works / total) }})</span>
        </span>
      </h3>
      <ul
        class="flex min-h-(--height) flex-1 flex-col gap-1 overflow-hidden rounded-xl text-obsidian-900 desktop:min-h-96 desktop:rounded-none desktop:group-first/area:rounded-l-xl desktop:group-last/area:rounded-r-xl"
        :style="{ '--height': `${area.works * 2.6}px` }"
      >
        <li
          v-for="(field, index) in area.fields" :key="field.name" class="flex basis-0 justify-between gap-3 px-4 leading-6"
          :class="index ? 'py-1.5 text-body-sm' : 'py-3 text-body-md'" :style="{ flexGrow: field.works, backgroundColor: field.fill }"
        >
          <span class="min-w-0 font-medium">{{ t(fieldKey(field.name), field.name) }}</span>
          <span class="font-semibold tabular-nums" :class="!index && 'text-3xl leading-8'">{{ number(field.works) }}</span>
        </li>
      </ul>
    </section>
  </div>
</template>
