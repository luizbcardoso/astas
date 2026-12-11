<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { PaginationList } from "reka-ui";
import { cn } from "@/lib/utils";
import { providePaginationContext, type PaginationSize } from "./context";

interface Props {
  size?: PaginationSize;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  size: "md",
});

defineOptions({ inheritAttrs: false });

providePaginationContext({ size: computed(() => props.size) });
</script>

<template>
  <PaginationList
    v-bind="$attrs"
    :class="
      cn(
        'inline-flex items-center divide-x divide-border overflow-hidden rounded-lg border border-border bg-background shadow-xs',
        props.class,
      )
    "
  >
    <template #default="slotProps">
      <slot v-bind="slotProps" />
    </template>
  </PaginationList>
</template>
