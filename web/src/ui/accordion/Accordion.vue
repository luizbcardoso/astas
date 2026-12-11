<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { AccordionRoot } from "reka-ui";
import { cn } from "@/lib/utils";
import { accordionVariants, type AccordionVariants } from ".";
import { provideAccordionVariant, type AccordionVariant } from "./context";

interface Props {
  variant?: AccordionVariants["variant"];
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  variant: "default",
});

defineOptions({ inheritAttrs: false });

provideAccordionVariant(
  computed(() => (props.variant ?? "default") as AccordionVariant),
);
</script>

<template>
  <AccordionRoot
    v-bind="$attrs"
    :class="cn(accordionVariants({ variant }), props.class)"
  >
    <slot />
  </AccordionRoot>
</template>
