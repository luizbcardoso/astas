<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { TrendingDown, TrendingUp } from "@lucide/vue";
import { cn } from "@/lib/utils";
import { Badge } from "@/ui/badge";

interface Props {
  title: string;
  description?: string;
  value?: string | number;
  delta?: number;
  deltaLabel?: string;
  deltaFormat?: (delta: number) => string;
  invertTrend?: boolean;
  headingLevel?: 2 | 3 | 4 | 5 | 6;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  deltaFormat: (delta: number) => `${Math.abs(delta)}%`,
  invertTrend: false,
  headingLevel: 3,
});

const hasDelta = computed(() => typeof props.delta === "number");
const isUp = computed(() => (props.delta ?? 0) >= 0);
const isPositive = computed(() =>
  props.invertTrend ? !isUp.value : isUp.value,
);
</script>

<template>
  <section
    :class="
      cn(
        'flex min-w-0 flex-col rounded-xl border border-border bg-card text-card-foreground shadow-xs',
        props.class,
      )
    "
  >
    <header
      class="flex flex-col gap-4 p-5 pb-0 sm:flex-row sm:items-start sm:justify-between"
    >
      <div class="flex min-w-0 flex-col gap-1">
        <component
          :is="`h${headingLevel}`"
          class="text-body-md font-semibold text-foreground"
        >
          {{ title }}
        </component>
        <p v-if="description" class="text-body-sm text-muted-foreground">
          {{ description }}
        </p>
        <div
          v-if="value !== undefined"
          class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1"
        >
          <span
            class="text-heading-2 font-semibold text-foreground tabular-nums"
          >
            {{ value }}
          </span>
          <Badge
            v-if="hasDelta"
            variant="soft"
            :intent="isPositive ? 'success' : 'danger'"
            shape="badge"
            size="sm"
            :icon-leading="isUp ? TrendingUp : TrendingDown"
            class="tabular-nums"
          >
            {{ deltaFormat(delta!) }}
          </Badge>
          <span v-if="deltaLabel" class="text-caption text-muted-foreground">
            {{ deltaLabel }}
          </span>
        </div>
      </div>
      <div
        v-if="$slots.actions"
        class="flex shrink-0 flex-wrap items-center gap-2"
      >
        <slot name="actions" />
      </div>
    </header>

    <div class="min-w-0 flex-1 p-5">
      <slot />
    </div>

    <footer
      v-if="$slots.insight || $slots.footer"
      class="flex flex-col gap-3 border-t border-border px-5 py-3.5 sm:flex-row sm:items-center sm:justify-between"
    >
      <p
        v-if="$slots.insight"
        class="text-body-sm text-muted-foreground [&_strong]:font-semibold [&_strong]:text-foreground"
      >
        <slot name="insight" />
      </p>
      <div
        v-if="$slots.footer"
        class="flex shrink-0 items-center gap-2 sm:ml-auto"
      >
        <slot name="footer" />
      </div>
    </footer>
  </section>
</template>
