<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { ChevronRight } from "@lucide/vue";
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
  <li
    role="presentation"
    aria-hidden="true"
    :class="
      cn(
        breadcrumbItemVariants({ size }),
        'text-muted-foreground/60',
        props.class,
      )
    "
  >
    <slot>
      <ChevronRight />
    </slot>
  </li>
</template>
