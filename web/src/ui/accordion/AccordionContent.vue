<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { AccordionContent } from "reka-ui";
import { cn } from "@/lib/utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <AccordionContent
    class="accordion-content overflow-hidden text-body-sm text-muted-foreground"
  >
    <div :class="cn('px-4 pb-4', props.class)">
      <slot />
    </div>
  </AccordionContent>
</template>

<style>
.accordion-content[data-state="open"] {
  animation: var(--animate-accordion-down);
}
.accordion-content[data-state="closed"] {
  animation: var(--animate-accordion-up);
}
</style>
