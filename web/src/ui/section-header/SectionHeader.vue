<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";

interface Props {
  title: string;
  description?: string;
  as?: "h2" | "h3" | "h4";
  bordered?: boolean;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  as: "h2",
  bordered: true,
});
</script>

<template>
  <div
    :class="
      cn(
        'flex flex-col gap-5',
        bordered && 'border-b border-border pb-5',
        props.class,
      )
    "
  >
    <div class="flex flex-col gap-4 md:flex-row md:items-center">
      <div class="flex min-w-0 flex-1 flex-col gap-1">
        <component
          :is="as"
          class="flex items-center gap-2 text-heading-6 font-semibold text-foreground"
        >
          {{ title }}
          <slot name="badge" />
        </component>
        <p v-if="description" class="text-body-sm text-muted-foreground">
          {{ description }}
        </p>
      </div>
      <div
        v-if="$slots.actions"
        class="flex shrink-0 flex-wrap items-center gap-3"
      >
        <slot name="actions" />
      </div>
    </div>
    <slot />
  </div>
</template>
