<script setup lang="ts">
import { ExternalLink } from "@lucide/vue";
import type { Article } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

defineProps<{ items: Article[] }>();
const { t } = useDashboard();
</script>

<template>
  <ul class="-mx-3 flex flex-col">
    <li v-for="item in items" :key="item.id" class="border-b border-border last:border-b-0">
      <div class="relative my-1.5 flex flex-col gap-1 rounded-lg p-3 transition-colors duration-75 hover:bg-foreground/[0.07]">
        <a
          :href="item.url"
          target="_blank"
          rel="noopener"
          lang="en"
          class="flex items-start justify-between gap-4 text-body-md font-medium text-foreground outline-none after:absolute after:inset-0 after:rounded-lg hover:text-primary-text focus-visible:after:ring-2 focus-visible:after:ring-ring"
        >
          <span class="min-w-0 text-pretty">{{ item.title }}<span class="sr-only">{{ t("a11y.newTab") }}</span></span>
          <ExternalLink aria-hidden="true" class="mt-[0.5lh] size-4 shrink-0 -translate-y-1/2 text-muted-foreground" />
        </a>
        <p class="flex flex-wrap gap-x-4 text-body-sm text-muted-foreground">
          <span v-if="item.venue" lang="en">{{ item.venue }}</span><span v-if="item.year" class="tabular-nums">{{ item.year }}</span>
        </p>
      </div>
    </li>
  </ul>
</template>
