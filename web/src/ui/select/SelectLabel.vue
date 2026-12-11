<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { SelectLabel } from "reka-ui";
import { cn } from "@/lib/utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <SelectLabel
    :class="
      cn(
        'px-2 py-1.5 text-caption font-medium text-muted-foreground',
        props.class,
      )
    "
  >
    <slot />
  </SelectLabel>
</template>
