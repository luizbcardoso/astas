<script setup lang="ts">
import type { ProgramSummary } from "@/api";
import { BANNER_COLOR } from "@/program";

defineProps<{ program: ProgramSummary }>();
</script>

<template>
  <span aria-hidden="true" class="grid size-9 shrink-0 place-items-center rounded-lg bg-(--banner)" :style="{ '--banner': BANNER_COLOR[program.slug] ?? 'var(--color-blue-spark-800)' }">
    <img :src="`/${program.logo?.vertical_on_dark ?? 'brand/astas/astas-icon-solid-on-dark.svg'}`" alt="" class="size-7 object-cover object-top">
  </span>
</template>
