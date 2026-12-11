<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <dd
    :class="
      cn(
        'col-start-1 min-w-0 text-body-sm break-words text-muted-foreground group-data-[layout=horizontal]/description:sm:col-start-2 group-data-[layout=horizontal]/description:sm:row-start-1 group-data-[layout=horizontal]/description:sm:pl-4',
        props.class,
      )
    "
  >
    <slot />
  </dd>
</template>
