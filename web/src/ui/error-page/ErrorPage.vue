<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { ArrowLeft } from "@lucide/vue";
import { cn } from "@/lib/utils";
import { BackgroundPattern } from "@/ui/background-pattern";
import { Button } from "@/ui/button";
import { useFuseLocale } from "@/lib/locale";

interface Props {
  code?: string;
  title?: string;
  description?: string;
  layout?: "centered" | "split";
  pattern?: boolean;
  backLabel?: string;
  homeLabel?: string;
  homeHref?: string;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  code: () => useFuseLocale().errorPage.code,
  title: () => useFuseLocale().errorPage.title,
  description: () => useFuseLocale().errorPage.description,
  layout: "centered",
  pattern: false,
  backLabel: () => useFuseLocale().errorPage.backLabel,
  homeLabel: () => useFuseLocale().errorPage.homeLabel,
  homeHref: "/",
});

defineEmits<{ back: [] }>();
</script>

<template>
  <main
    :class="
      cn(
        'relative isolate flex min-h-svh w-full items-center overflow-hidden bg-background px-4 py-16 sm:px-6 lg:px-8',
        props.class,
      )
    "
  >
    <BackgroundPattern
      v-if="pattern"
      variant="grid"
      :size="48"
      fade="edges"
      class="absolute inset-x-0 top-0 -z-10 h-[36rem] w-full"
    />
    <div
      :class="
        cn(
          'mx-auto grid w-full max-w-6xl items-center gap-12',
          layout === 'split' && $slots.illustration && 'lg:grid-cols-2',
        )
      "
    >
      <div
        :class="
          cn(
            'flex flex-col gap-6',
            layout === 'centered' && 'items-center text-center',
          )
        "
      >
        <slot v-if="layout === 'centered'" name="illustration" />
        <div class="flex flex-col gap-3">
          <p class="text-overline-sm text-primary-text">{{ code }}</p>
          <h1
            class="text-heading-2 font-semibold text-foreground sm:text-display-sm"
          >
            {{ title }}
          </h1>
          <p class="max-w-xl text-body-lg text-muted-foreground">
            {{ description }}
          </p>
        </div>
        <div
          :class="
            cn(
              'flex flex-col-reverse gap-3 sm:flex-row',
              layout === 'centered' && 'sm:justify-center',
            )
          "
        >
          <slot name="actions">
            <Button variant="outline" size="lg" @click="$emit('back')">
              <ArrowLeft />
              {{ backLabel }}
            </Button>
            <Button as="a" :href="homeHref" size="lg">{{ homeLabel }}</Button>
          </slot>
        </div>
        <div v-if="$slots.default" class="w-full max-w-xl">
          <slot />
        </div>
      </div>
      <div
        v-if="layout === 'split' && $slots.illustration"
        class="hidden lg:block"
      >
        <slot name="illustration" />
      </div>
    </div>
  </main>
</template>
