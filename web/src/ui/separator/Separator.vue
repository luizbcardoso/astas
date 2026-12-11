<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { Separator } from "reka-ui";
import { cn } from "@/lib/utils";
import { separatorVariants, type SeparatorVariants } from ".";

interface Props {
  orientation?: SeparatorVariants["orientation"];
  decorative?: boolean;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  orientation: "horizontal",
  decorative: true,
});
</script>

<template>
  <Separator
    :orientation="orientation ?? 'horizontal'"
    :decorative="decorative"
    :class="cn(separatorVariants({ orientation }), props.class)"
  />
</template>
