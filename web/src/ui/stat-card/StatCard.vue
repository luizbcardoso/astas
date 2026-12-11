<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { TrendingDown, TrendingUp } from "@lucide/vue";
import { cn } from "@/lib/utils";
import { Badge } from "@/ui/badge";
import { Sparkline } from "@/charts/sparkline";

interface Props {
  label: string;
  value: string | number;
  delta?: number;
  deltaLabel?: string;
  deltaFormat?: (delta: number) => string;
  invertTrend?: boolean;
  headingLevel?: 2 | 3 | 4 | 5 | 6;
  chart?: number[];
  chartLabel?: string;
  expressive?: boolean;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  deltaFormat: (delta: number) => `${Math.abs(delta)}%`,
  invertTrend: false,
  headingLevel: 3,
  expressive: false,
});

const hasDelta = computed(() => typeof props.delta === "number");
const isUp = computed(() => (props.delta ?? 0) >= 0);
const isPositive = computed(() =>
  props.invertTrend ? !isUp.value : isUp.value,
);
</script>

<template>
  <div
    :class="
      cn(
        'relative flex min-w-0 flex-col gap-4 overflow-hidden rounded-xl border p-5 shadow-xs',
        expressive
          ? 'border-transparent bg-primary text-primary-foreground'
          : 'border-border bg-card text-card-foreground',
        props.class,
      )
    "
  >
    <div class="flex items-center gap-3 pr-8">
      <slot name="icon" />
      <component
        :is="`h${headingLevel}`"
        :class="
          cn(
            'truncate text-body-sm font-medium',
            expressive ? 'text-primary-foreground' : 'text-muted-foreground',
          )
        "
      >
        {{ label }}
      </component>
    </div>

    <div v-if="$slots.actions" class="absolute top-3.5 right-3.5">
      <slot name="actions" />
    </div>

    <div class="flex items-end justify-between gap-4">
      <div class="flex min-w-0 flex-col gap-2">
        <p
          :class="
            cn(
              'truncate text-heading-2 font-semibold tabular-nums',
              expressive ? 'text-primary-foreground' : 'text-foreground',
            )
          "
        >
          {{ value }}
        </p>
        <div
          v-if="hasDelta || deltaLabel"
          class="flex flex-wrap items-center gap-2"
        >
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
          <span
            v-if="deltaLabel"
            :class="
              cn(
                'text-caption',
                expressive
                  ? 'text-primary-foreground'
                  : 'text-muted-foreground',
              )
            "
          >
            {{ deltaLabel }}
          </span>
        </div>
      </div>
      <div v-if="$slots.visual" class="w-28 shrink-0">
        <slot name="visual" />
      </div>
    </div>

    <Sparkline
      v-if="chart?.length"
      :data="chart"
      :label="chartLabel"
      area
      :height="56"
      :intent="isPositive ? 'primary' : 'danger'"
      :class="
        cn(
          '-mx-5 w-auto',
          !$slots.footer && '-mb-5',
          expressive && 'text-primary-foreground',
        )
      "
    />

    <slot />

    <div
      v-if="$slots.footer"
      :class="
        cn(
          '-mx-5 -mb-5 flex items-center justify-end gap-3 border-t px-5 py-3',
          expressive ? 'border-primary-foreground/20' : 'border-border',
        )
      "
    >
      <slot name="footer" />
    </div>
  </div>
</template>
