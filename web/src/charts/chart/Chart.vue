<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";
import { chartVariants, type ChartVariants } from "./index";

interface Props {
  title?: string;
  description?: string;
  size?: ChartVariants["size"];
  class?: HTMLAttributes["class"];
}

const props = defineProps<Props>();
</script>

<template>
  <div :class="cn('fuse-chart', chartVariants({ size }), props.class)">
    <div
      v-if="title || description || $slots.header"
      class="flex flex-col gap-1"
    >
      <slot name="header">
        <h3 v-if="title" class="text-heading-6 font-semibold text-foreground">
          {{ title }}
        </h3>
        <p v-if="description" class="text-body-sm text-muted-foreground">
          {{ description }}
        </p>
      </slot>
    </div>
    <div class="min-w-0 flex-1">
      <slot />
    </div>
  </div>
</template>

<style>
.fuse-chart h3 {
  margin: 0;
  line-height: 1;
  text-box-trim: trim-start;
  text-box-edge: cap alphabetic;
}
</style>
