<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";

interface Props {
  class?: HTMLAttributes["class"];
}

const props = defineProps<Props>();
</script>

<template>
  <div :class="cn('fuse-chart w-full animate-chart-in', props.class)">
    <slot />
  </div>
</template>

<style>
.fuse-chart {
  --vis-font-family: var(--font-sans);
  --vis-axis-font-family: var(--font-sans);
  --vis-legend-font-family: var(--font-sans);

  --vis-axis-grid-color: var(--color-border);
  --vis-axis-domain-color: var(--color-border);
  --vis-axis-tick-color: var(--color-border);
  --vis-axis-tick-label-color: var(--color-muted-foreground);
  --vis-axis-tick-label-font-size: 0.75rem;
  --vis-axis-label-color: var(--color-foreground);
  --vis-axis-label-font-size: 0.75rem;
  --vis-axis-grid-line-width: 1px;

  --vis-crosshair-line-stroke-color: var(--color-border);
  --vis-crosshair-line-stroke-width: 1px;
  --vis-crosshair-circle-stroke-color: var(--color-background);

  --vis-legend-label-color: var(--color-foreground);
  --vis-legend-label-font-size: 0.75rem;
  --vis-legend-bullet-size: 0.625rem;

  --vis-tooltip-background-color: var(--color-popover);
  --vis-tooltip-text-color: var(--color-popover-foreground);
  --vis-tooltip-border-color: var(--color-border);
  --vis-tooltip-border-radius: var(--radius);
  --vis-tooltip-box-shadow: var(--shadow-l);
  --vis-tooltip-backdrop-filter: none;
  --vis-tooltip-padding: 0.5rem 0.75rem;

  --vis-tooltip-title-color: var(--color-foreground);
  --vis-tooltip-title-font-size: 0.8125rem;
  --vis-tooltip-title-font-weight: 600;
  --vis-tooltip-title-text-transform: none;
  --vis-tooltip-title-border-bottom: 1px solid var(--color-border);
  --vis-tooltip-content-gap: 0.25rem 0.75rem;

  --vis-tooltip-label-color: var(--color-muted-foreground);
  --vis-tooltip-label-font-size: 0.8125rem;
  --vis-tooltip-value-color: var(--color-foreground);
  --vis-tooltip-value-font-size: 0.8125rem;
  --vis-tooltip-value-font-weight: 600;
  --vis-tooltip-dot-border-radius: 9999px;
}

.fuse-chart svg {
  overflow: visible;
}
</style>
