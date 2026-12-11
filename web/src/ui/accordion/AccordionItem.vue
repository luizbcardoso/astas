<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { AccordionItem } from "reka-ui";
import { cn } from "@/lib/utils";
import { accordionItemVariants } from ".";
import { useAccordionVariant } from "./context";

interface Props {
  value: string;
  disabled?: boolean;
  class?: HTMLAttributes["class"];
}

const props = defineProps<Props>();

const variant = useAccordionVariant();
</script>

<template>
  <AccordionItem
    :value="props.value"
    :disabled="props.disabled"
    :class="cn(accordionItemVariants({ variant }), props.class)"
  >
    <slot />
  </AccordionItem>
</template>
