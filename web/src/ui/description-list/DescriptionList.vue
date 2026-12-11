<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";
import { descriptionListVariants, type DescriptionListVariants } from ".";

interface Props {
  layout?: DescriptionListVariants["layout"];
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  layout: "horizontal",
});
</script>

<template>
  <dl
    :data-layout="layout"
    :class="cn(descriptionListVariants({ layout }), props.class)"
  >
    <slot />
  </dl>
</template>
