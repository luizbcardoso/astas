<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div
    :class="
      cn(
        'flex flex-col overflow-hidden rounded-xl border border-border bg-card shadow-xs lg:flex-row [&>*]:flex-1 [&>*]:rounded-none [&>*]:border-0 [&>*]:shadow-none [&>*:not(:first-child)]:border-t lg:[&>*:not(:first-child)]:border-t-0 lg:[&>*:not(:first-child)]:border-l',
        props.class,
      )
    "
  >
    <slot />
  </div>
</template>
