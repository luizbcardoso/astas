<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { PaginationFirst } from "reka-ui";
import { ChevronsLeft } from "@lucide/vue";
import { cn } from "@/lib/utils";
import { paginationItemVariants } from ".";
import { usePaginationContext, type PaginationSize } from "./context";
import { useFuseLocale } from "@/lib/locale";

interface Props {
  label?: string;
  size?: PaginationSize;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  label: () => useFuseLocale().paginationFirst.label,
});

defineOptions({ inheritAttrs: false });

const context = usePaginationContext();
const size = computed(() => props.size ?? context.size.value);
</script>

<template>
  <PaginationFirst
    v-bind="$attrs"
    :aria-label="label"
    :class="cn(paginationItemVariants({ size }), props.class)"
  >
    <slot>
      <ChevronsLeft />
    </slot>
  </PaginationFirst>
</template>
