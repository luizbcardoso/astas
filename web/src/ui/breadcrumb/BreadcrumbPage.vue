<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";
import { breadcrumbItemVariants } from ".";
import { useBreadcrumbContext, type BreadcrumbSize } from "./context";

interface Props {
  size?: BreadcrumbSize;
  class?: HTMLAttributes["class"];
}

const props = defineProps<Props>();

const context = useBreadcrumbContext();
const size = computed(() => props.size ?? context.size.value);
</script>

<template>
  <span
    role="link"
    aria-disabled="true"
    aria-current="page"
    :class="
      cn(
        breadcrumbItemVariants({ size }),
        'font-medium text-foreground',
        props.class,
      )
    "
  >
    <slot />
  </span>
</template>
