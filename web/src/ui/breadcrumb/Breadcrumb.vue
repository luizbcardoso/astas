<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { Primitive, type PrimitiveProps } from "reka-ui";
import { cn } from "@/lib/utils";
import { provideBreadcrumbContext, type BreadcrumbSize } from "./context";
import { useFuseLocale } from "@/lib/locale";

interface Props extends PrimitiveProps {
  size?: BreadcrumbSize;
  label?: string;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  as: "nav",
  size: "md",
  label: () => useFuseLocale().breadcrumb.label,
});

provideBreadcrumbContext({ size: computed(() => props.size) });
</script>

<template>
  <Primitive
    :as="as"
    :as-child="asChild"
    :aria-label="label"
    :class="cn('text-muted-foreground', props.class)"
  >
    <slot />
  </Primitive>
</template>
