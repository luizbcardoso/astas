<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { PaginationPrev } from "reka-ui";
import { ArrowLeft } from "@lucide/vue";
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
  label: () => useFuseLocale().paginationPrev.label,
});

defineOptions({ inheritAttrs: false });

const context = usePaginationContext();
const size = computed(() => props.size ?? context.size.value);
</script>

<template>
  <PaginationPrev
    v-bind="$attrs"
    :class="cn(paginationItemVariants({ size }), props.class)"
  >
    <slot name="icon">
      <ArrowLeft />
    </slot>
    <slot>{{ label }}</slot>
  </PaginationPrev>
</template>
