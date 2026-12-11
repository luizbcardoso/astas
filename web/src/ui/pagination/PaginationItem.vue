<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { PaginationListItem } from "reka-ui";
import { cn } from "@/lib/utils";
import { paginationItemVariants } from ".";
import { usePaginationContext, type PaginationSize } from "./context";

interface Props {
  value: number;
  size?: PaginationSize;
  class?: HTMLAttributes["class"];
}

const props = defineProps<Props>();

defineOptions({ inheritAttrs: false });

const context = usePaginationContext();
const size = computed(() => props.size ?? context.size.value);
</script>

<template>
  <PaginationListItem
    v-bind="$attrs"
    :value="props.value"
    :class="cn(paginationItemVariants({ size }), props.class)"
  >
    <slot>{{ value }}</slot>
  </PaginationListItem>
</template>
