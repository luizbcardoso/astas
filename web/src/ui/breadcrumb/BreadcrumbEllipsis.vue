<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { MoreHorizontal } from "@lucide/vue";
import { cn } from "@/lib/utils";
import { breadcrumbItemVariants } from ".";
import { useBreadcrumbContext, type BreadcrumbSize } from "./context";
import { useFuseLocale } from "@/lib/locale";

interface Props {
  size?: BreadcrumbSize;
  srLabel?: string;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  srLabel: () => useFuseLocale().breadcrumbEllipsis.srLabel,
});

const context = useBreadcrumbContext();
const size = computed(() => props.size ?? context.size.value);
</script>

<template>
  <span
    role="presentation"
    aria-hidden="true"
    :class="
      cn(
        breadcrumbItemVariants({ size }),
        'justify-center text-muted-foreground',
        props.class,
      )
    "
  >
    <slot>
      <MoreHorizontal />
    </slot>
    <span class="sr-only">{{ srLabel }}</span>
  </span>
</template>
