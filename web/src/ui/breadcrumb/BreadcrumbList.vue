<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <ol :class="cn('flex flex-wrap items-center gap-2 break-words', props.class)">
    <slot />
  </ol>
</template>
