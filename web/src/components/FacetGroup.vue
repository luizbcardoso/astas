<script setup lang="ts">
import { computed, ref } from "vue";
import { useDashboard } from "@/composables/useDashboard";
import { Button } from "@/ui/button";
import { Checkbox } from "@/ui/checkbox";

const props = defineProps<{ title: string; options: { value: string; label: string; lang?: string; code?: string; works: number }[]; chosen: string[] }>();
defineEmits<{ toggle: [value: string] }>();
const { t, number } = useDashboard();
const ROWS = 6;
const open = ref(false);
const useful = computed(() => props.options.filter((option) => option.works || props.chosen.includes(option.value)));
const shown = computed(() => useful.value.filter((option, index) => open.value || index < ROWS || props.chosen.includes(option.value)));
</script>

<template>
  <fieldset v-if="useful.length" class="min-w-0">
    <legend class="mb-1.5 text-body-sm font-semibold">{{ title }}</legend>
    <label v-for="option in shown" :key="option.value" class="-mx-2 flex cursor-pointer items-start gap-2.5 rounded-md px-2 py-1.5 text-body-sm transition-colors duration-75 hover:bg-foreground/[0.07]">
      <Checkbox :model-value="chosen.includes(option.value)" @update:model-value="$emit('toggle', option.value)" />
      <span class="min-w-0 flex-1" :class="chosen.includes(option.value) && 'font-medium'"><span v-if="option.code" class="mr-1.5 font-semibold tabular-nums">{{ option.code }}</span><span :lang="option.lang">{{ option.label }}</span></span>
      <span class="text-muted-foreground tabular-nums">{{ number(option.works) }}</span>
    </label>
    <Button v-if="useful.length > ROWS" variant="link" size="sm" class="px-0" :aria-expanded="open" @click="open = !open">{{ open ? t("works.less") : t("works.showAll", { n: useful.length }) }}</Button>
  </fieldset>
</template>
