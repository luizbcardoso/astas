<script setup lang="ts">
import { computed } from "vue";
import type { Sdg } from "@/api";
import { BarList } from "@/charts/bar-list";
import { useDashboard } from "@/composables/useDashboard";

/** Works per SDG as a Bar List with the number written; each goal links to the works search filtered by it. */
const props = defineProps<{ sdgs: (Sdg & { works: number })[]; topic?: string }>();
const { t, to, text, number } = useDashboard();
const items = computed(() => props.sdgs.map((sdg) => ({ name: String(sdg.id), value: sdg.works })));
const of = (name: string) => props.sdgs.find((sdg) => String(sdg.id) === name)!;
</script>

<template>
  <BarList :items="items" :value-format="number">
    <template #name="{ item }">
      <RouterLink
        :to="to('works', {}, { sdg: item.name, ...(topic ? { topic } : {}) })"
        class="inline-flex max-w-full items-center gap-2 rounded-sm whitespace-normal text-foreground underline decoration-muted-foreground/60 underline-offset-4 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        <span aria-hidden="true" class="size-2.5 shrink-0 rounded-full" :style="{ backgroundColor: of(item.name).color }" />
        <span>{{ t("sdg.tag", { id: item.name, name: text(of(item.name).short).text }) }}<span class="sr-only">: {{ text(of(item.name).name).text }}</span></span>
      </RouterLink>
    </template>
  </BarList>
</template>
