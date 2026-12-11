<script setup lang="ts">
import { useId, type HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";
import { backgroundPatternVariants, type BackgroundPatternVariants } from ".";

interface Props {
  variant?: "grid" | "dots" | "lines";
  size?: number;
  fade?: BackgroundPatternVariants["fade"];
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  variant: "grid",
  size: 24,
});

const patternId = useId();
</script>

<template>
  <svg
    aria-hidden="true"
    :class="cn(backgroundPatternVariants({ fade }), props.class)"
  >
    <defs>
      <pattern
        :id="patternId"
        :width="size"
        :height="size"
        patternUnits="userSpaceOnUse"
      >
        <path
          v-if="variant === 'grid'"
          :d="`M ${size} 0 L 0 0 0 ${size}`"
          fill="none"
          stroke="currentColor"
          stroke-width="1"
        />
        <circle
          v-else-if="variant === 'dots'"
          :cx="1"
          :cy="1"
          r="1"
          fill="currentColor"
        />
        <path
          v-else
          :d="`M 0 ${size} L ${size} 0`"
          fill="none"
          stroke="currentColor"
          stroke-width="1"
        />
      </pattern>
    </defs>
    <rect width="100%" height="100%" :fill="`url(#${patternId})`" />
  </svg>
</template>
