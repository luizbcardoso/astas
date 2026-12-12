<script setup lang="ts">
import { CircleDashed } from "@lucide/vue";
import type { Area } from "@/api";
import { AREA_ICON, AREA_VAR, landOf } from "@/areas";

defineProps<{ area: Area | null }>();
</script>

<template>
  <span aria-hidden="true" class="grid shrink-0 place-items-center rounded-full bg-[color-mix(in_srgb,var(--seal)_62.5%,var(--background))] text-foreground ring-3 ring-[color-mix(in_srgb,var(--seal)_25%,var(--background))]" :style="{ '--seal': area ? landOf(AREA_VAR[area]) : 'var(--muted-foreground)' }"><component :is="area ? AREA_ICON[area] : CircleDashed" class="size-3/5" /></span>
</template>
