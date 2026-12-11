<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div
    :class="
      cn(
        'grid grid-cols-[minmax(0,1fr)_auto] items-start gap-y-1 py-3.5 group-data-[layout=horizontal]/description:sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)_auto]',
        props.class,
      )
    "
  >
    <slot />
    <dd
      v-if="$slots.action"
      class="col-start-2 row-span-2 row-start-1 -my-1 flex items-center gap-1 self-center pl-4 group-data-[layout=horizontal]/description:sm:col-start-3 group-data-[layout=horizontal]/description:sm:row-span-1"
    >
      <slot name="action" />
    </dd>
  </div>
</template>
