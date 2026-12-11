<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { AccordionHeader, AccordionTrigger } from "reka-ui";
import { ChevronDown } from "@lucide/vue";
import { cn } from "@/lib/utils";
import { accordionTriggerVariants } from ".";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();

defineOptions({ inheritAttrs: false });
</script>

<template>
  <AccordionHeader class="flex">
    <AccordionTrigger
      v-bind="$attrs"
      :class="cn(accordionTriggerVariants(), props.class)"
    >
      <slot />
      <slot name="icon">
        <ChevronDown />
      </slot>
    </AccordionTrigger>
  </AccordionHeader>
</template>
