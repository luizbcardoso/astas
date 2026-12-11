<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { cn } from "@/lib/utils";
import { ProductPreview } from "@/ui/product-preview";
import type { AuthCardLayout } from ".";

interface Props {
  title: string;
  description?: string;
  layout?: AuthCardLayout;
  expressive?: boolean;
  asideTitle?: string;
  asideDescription?: string;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  layout: "card",
  expressive: false,
});
</script>

<template>
  <div :class="cn('flex min-h-svh w-full bg-background', props.class)">
    <div class="flex flex-1 items-center justify-center px-4 py-12 sm:px-6">
      <div
        :class="
          cn(
            'flex w-full max-w-sm flex-col gap-8',
            layout === 'card' &&
              'max-w-md sm:rounded-xl sm:border sm:border-border sm:bg-card sm:p-8 sm:text-card-foreground sm:shadow-s',
          )
        "
      >
        <div class="flex flex-col items-center gap-6 text-center">
          <slot name="logo" />
          <div class="flex flex-col gap-2">
            <h1 class="text-heading-4 font-semibold text-foreground">
              {{ title }}
            </h1>
            <p v-if="description" class="text-body-md text-muted-foreground">
              {{ description }}
            </p>
          </div>
        </div>

        <slot />

        <div
          v-if="$slots.footer"
          class="text-center text-body-sm text-muted-foreground"
        >
          <slot name="footer" />
        </div>
      </div>
    </div>

    <div
      v-if="layout === 'split' && $slots.aside"
      class="relative hidden flex-1 overflow-hidden bg-muted lg:block"
    >
      <slot name="aside" />
    </div>
    <div
      v-else-if="layout === 'split'"
      :class="
        cn(
          'relative hidden flex-1 flex-col justify-center gap-12 overflow-hidden px-12 py-16 lg:flex xl:px-16',
          expressive
            ? 'bg-primary text-primary-foreground'
            : 'bg-muted text-foreground',
        )
      "
    >
      <div v-if="asideTitle" class="flex max-w-md flex-col gap-3">
        <p class="text-heading-3 font-semibold text-balance">
          {{ asideTitle }}
        </p>
        <p
          v-if="asideDescription"
          :class="
            cn(
              'text-body-lg text-pretty',
              expressive ? 'text-primary-foreground' : 'text-muted-foreground',
            )
          "
        >
          {{ asideDescription }}
        </p>
      </div>
      <ProductPreview class="max-w-xl" />
    </div>
  </div>
</template>
