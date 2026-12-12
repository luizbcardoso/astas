<script setup lang="ts">
import { CircleDashed } from "@lucide/vue";
import type { Area } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";

defineProps<{ area: Area | null }>();
</script>

<template>
  <span aria-hidden="true" class="grid shrink-0 place-items-center rounded-full bg-[color-mix(in_oklab,currentColor_22%,var(--background))]" :style="{ color: area ? AREA_VAR[area] : 'var(--muted-foreground)' }"><component :is="area ? AREA_ICON[area] : CircleDashed" class="size-3/5" /></span>
</template>
