<script setup lang="ts">
import type { CSSProperties, HTMLAttributes } from "vue";
import { computed } from "vue";
import { Primitive, type PrimitiveProps } from "reka-ui";
import { cn } from "@/lib/utils";

interface Props extends PrimitiveProps {
  span?: number;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  as: "div",
});

const style = computed<CSSProperties | undefined>(() =>
  props.span
    ? { gridColumn: `span ${props.span} / span ${props.span}` }
    : undefined,
);
</script>

<template>
  <Primitive
    :as="as"
    :as-child="asChild"
    :style="style"
    :class="cn(props.class)"
  >
    <slot />
  </Primitive>
</template>
