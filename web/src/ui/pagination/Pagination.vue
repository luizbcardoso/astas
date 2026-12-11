<script setup lang="ts">
import { computed, type HTMLAttributes } from "vue";
import { PaginationRoot } from "reka-ui";
import { cn } from "@/lib/utils";
import PaginationList from "./PaginationList.vue";
import PaginationItem from "./PaginationItem.vue";
import PaginationEllipsis from "./PaginationEllipsis.vue";
import PaginationPrev from "./PaginationPrev.vue";
import PaginationNext from "./PaginationNext.vue";
import { paginationItemVariants } from ".";
import type { PaginationSize } from "./context";
import { useFuseLocale } from "@/lib/locale";

interface Props {
  total?: number;
  itemsPerPage?: number;
  siblingCount?: number;
  showEdges?: boolean;
  disabled?: boolean;
  size?: PaginationSize;
  variant?: "default" | "spread";
  prevLabel?: string;
  nextLabel?: string;
  label?: string;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  total: 0,
  itemsPerPage: 10,
  siblingCount: 1,
  showEdges: true,
  size: "md",
  variant: "default",
  prevLabel: () => useFuseLocale().pagination.prevLabel,
  nextLabel: () => useFuseLocale().pagination.nextLabel,
  label: () => useFuseLocale().pagination.label,
});

const page = defineModel<number>({ default: 1 });

const pageCount = computed(() =>
  Math.max(1, Math.ceil(props.total / props.itemsPerPage)),
);

const edgeButtonClass =
  "rounded-lg border border-border bg-background shadow-xs hover:bg-accent";
</script>

<template>
  <PaginationRoot
    v-model:page="page"
    :aria-label="label"
    :total="total"
    :items-per-page="itemsPerPage"
    :sibling-count="siblingCount"
    :show-edges="showEdges"
    :disabled="disabled"
  >
    <PaginationList
      v-if="variant === 'spread'"
      :size="size"
      :class="
        cn(
          'flex w-full items-center justify-between gap-2 divide-x-0 overflow-visible rounded-none border-0 bg-transparent shadow-none',
          props.class,
        )
      "
    >
      <template #default="{ items }">
        <PaginationPrev :label="prevLabel" :class="edgeButtonClass" />

        <span
          :class="
            cn(
              paginationItemVariants({ size, interactive: false }),
              'tabular-nums sm:hidden',
            )
          "
          aria-live="polite"
        >
          {{ page }} / {{ pageCount }}
        </span>

        <div class="hidden items-center gap-0.5 sm:flex">
          <template v-for="(item, index) in items" :key="index">
            <PaginationItem
              v-if="item.type === 'page'"
              :value="item.value"
              class="rounded-lg data-[selected]:bg-primary-soft data-[selected]:text-primary-soft-foreground"
            />
            <PaginationEllipsis v-else />
          </template>
        </div>

        <PaginationNext :label="nextLabel" :class="edgeButtonClass" />
      </template>
    </PaginationList>

    <PaginationList v-else :size="size" :class="props.class">
      <template #default="{ items }">
        <PaginationPrev :label="prevLabel" />

        <span
          :class="
            cn(
              paginationItemVariants({ size, interactive: false }),
              'px-3 whitespace-nowrap tabular-nums sm:hidden',
            )
          "
          aria-live="polite"
        >
          {{ page }} / {{ pageCount }}
        </span>

        <template v-for="(item, index) in items" :key="index">
          <PaginationItem
            v-if="item.type === 'page'"
            :value="item.value"
            class="hidden sm:inline-flex"
          />
          <PaginationEllipsis v-else class="hidden sm:inline-flex" />
        </template>

        <PaginationNext :label="nextLabel" />
      </template>
    </PaginationList>
  </PaginationRoot>
</template>
