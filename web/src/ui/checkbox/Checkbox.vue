<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { CheckboxIndicator, CheckboxRoot } from "reka-ui";
import { Check, Minus } from "@lucide/vue";
import { cn } from "@/lib/utils";

interface Props {
  disabled?: boolean;
  class?: HTMLAttributes["class"];
}

const props = defineProps<Props>();

const checked = defineModel<boolean | "indeterminate">({ default: false });
</script>

<template>
  <CheckboxRoot
    v-model="checked"
    :disabled="disabled"
    :class="
      cn(
        'inline-flex size-5 shrink-0 cursor-pointer items-center justify-center rounded-md border border-input bg-background text-primary-foreground transition-colors duration-150 ease-out-quart focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:ring-offset-2 focus-visible:ring-offset-background focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50 data-[state=checked]:border-primary data-[state=checked]:bg-primary data-[state=indeterminate]:border-primary data-[state=indeterminate]:bg-primary',
        props.class,
      )
    "
  >
    <CheckboxIndicator class="flex items-center justify-center">
      <Minus v-if="checked === 'indeterminate'" class="size-3.5" />
      <Check v-else class="size-3.5" />
    </CheckboxIndicator>
  </CheckboxRoot>
</template>
