<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <dt
    :class="
      cn('col-start-1 text-body-sm font-medium text-foreground', props.class)
    "
  >
    <slot />
  </dt>
</template>
