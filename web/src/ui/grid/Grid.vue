<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { Primitive, type PrimitiveProps } from "reka-ui";
import { cn } from "@/lib/utils";

interface Props extends PrimitiveProps {
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  as: "div",
});
</script>

<template>
  <Primitive
    :as="as"
    :as-child="asChild"
    :class="
      cn(
        'grid grid-cols-4 gap-4 tablet:grid-cols-6 tablet:gap-8 desktop:grid-cols-12',
        props.class,
      )
    "
  >
    <slot />
  </Primitive>
</template>
