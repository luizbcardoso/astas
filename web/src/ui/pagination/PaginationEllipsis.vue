<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { PaginationEllipsis } from "reka-ui";
import { MoreHorizontal } from "@lucide/vue";
import { cn } from "@/lib/utils";
import { paginationItemVariants } from ".";
import { usePaginationContext, type PaginationSize } from "./context";

interface Props {
  size?: PaginationSize;
  class?: HTMLAttributes["class"];
}

const props = defineProps<Props>();

defineOptions({ inheritAttrs: false });

const context = usePaginationContext();
const size = computed(() => props.size ?? context.size.value);
</script>

<template>
  <PaginationEllipsis
    v-bind="$attrs"
    :class="
      cn(paginationItemVariants({ size, interactive: false }), props.class)
    "
  >
    <slot>
      <MoreHorizontal />
    </slot>
  </PaginationEllipsis>
</template>
