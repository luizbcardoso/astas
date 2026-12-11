<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { Primitive, type PrimitiveProps } from "reka-ui";
import { cn } from "@/lib/utils";
import { breadcrumbItemVariants } from ".";
import { useBreadcrumbContext, type BreadcrumbSize } from "./context";

interface Props extends PrimitiveProps {
  size?: BreadcrumbSize;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  as: "a",
});

defineOptions({ inheritAttrs: false });

const context = useBreadcrumbContext();
const size = computed(() => props.size ?? context.size.value);
</script>

<template>
  <Primitive
    :as="as"
    :as-child="asChild"
    v-bind="$attrs"
    :class="
      cn(
        breadcrumbItemVariants({ size }),
        'cursor-pointer rounded-sm text-muted-foreground transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none aria-disabled:pointer-events-none aria-disabled:opacity-50',
        props.class,
      )
    "
  >
    <slot />
  </Primitive>
</template>
