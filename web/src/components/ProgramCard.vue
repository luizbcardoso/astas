<script setup lang="ts">
import { ArrowRight } from "@lucide/vue";
import { computed } from "vue";
import type { ProgramSummary } from "@/api";
import { useDashboard } from "@/composables/useDashboard";
import { BANNER_COLOR, programArea } from "@/program";

const props = defineProps<{ program: ProgramSummary }>();
const { t, to, text, number } = useDashboard();
const name = computed(() => text(props.program.name));
const photo = computed(() => props.program.slug in BANNER_COLOR);
</script>

<template>
  <RouterLink
    :to="to('home', { slug: program.slug })" :style="{ '--banner': BANNER_COLOR[program.slug] ?? 'var(--color-blue-spark-800)' }"
    class="group relative isolate flex min-h-56 flex-1 flex-col justify-between gap-8 overflow-hidden rounded-2xl bg-(--banner) p-6 text-white outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background tablet:min-h-72 tablet:p-8"
  >
    <span v-if="photo" aria-hidden="true" class="absolute inset-0 -z-10 bg-cover bg-center opacity-30 transition-opacity duration-200 group-hover:opacity-45" :style="{ backgroundImage: `url(/brand/programs/${program.slug}-banner.webp)` }" />
    <img v-else src="/brand/astas/astas-icon-solid-on-dark.svg" alt="" class="absolute -right-10 -bottom-14 -z-10 size-48 opacity-15 transition-opacity duration-200 group-hover:opacity-25 tablet:-bottom-16 tablet:size-64">
    <div class="flex flex-col gap-2">
      <p class="text-body-md font-medium text-white/85">{{ program.acronym }}</p>
      <h2 class="max-w-md text-heading-4 font-bold tracking-tight text-balance tablet:text-heading-2" :lang="name.lang">{{ programArea(name.text) }}</h2>
    </div>
    <div class="flex items-center justify-between gap-4 text-body-md font-medium">
      <span v-if="program.works" class="tabular-nums">{{ t("topics.size", { n: number(program.works) }, program.works) }}</span>
      <ArrowRight aria-hidden="true" class="ml-auto size-5 transition-transform duration-200 group-hover:translate-x-1" />
    </div>
  </RouterLink>
</template>
