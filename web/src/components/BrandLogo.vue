<script setup lang="ts">
import { computed } from "vue";
import { useColorMode } from "@/composables/useColorMode";

/** Logos come in an on-light and an on-dark file; the full logo is never under 200 px wide. */
const props = defineProps<{ light: string; dark: string; alt: string; height?: number; width?: number }>();
const { isDark } = useColorMode();
const src = computed(() => (isDark.value ? props.dark : props.light));
</script>

<template>
  <img
    :src="src"
    :alt="alt"
    :height="height"
    :width="width"
    class="block max-w-full"
    :style="height ? { height: `${height}px`, width: width ? `${width}px` : 'auto' } : undefined"
  />
</template>
