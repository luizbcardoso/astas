<script setup lang="ts">
import { ExternalLink } from "@lucide/vue";
import type { Article } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

defineProps<{ items: Article[] }>();
const { t } = useDashboard();
</script>

<template>
  <ul class="flex flex-col">
    <li v-for="item in items" :key="item.id" class="flex flex-col gap-1 border-b border-border py-3 last:border-b-0">
      <a
        :href="item.url"
        target="_blank"
        rel="noopener"
        lang="en"
        class="flex items-start justify-between gap-4 rounded-sm text-body-md font-medium text-foreground transition-colors duration-75 hover:text-primary-text focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        <span class="min-w-0 text-pretty">{{ item.title }}<span class="sr-only">{{ t("a11y.newTab") }}</span></span>
        <ExternalLink aria-hidden="true" class="mt-[0.5lh] size-4 shrink-0 -translate-y-1/2 text-muted-foreground" />
      </a>
      <p class="flex flex-wrap gap-x-4 text-body-sm text-muted-foreground">
        <span v-if="item.venue" lang="en">{{ item.venue }}</span><span v-if="item.year" class="tabular-nums">{{ item.year }}</span>
      </p>
      <p v-if="item.terms.length" class="text-body-sm text-muted-foreground">
        {{ t("topics.sharedTerms", { terms: "" }) }}<span lang="en">{{ item.terms.join(", ") }}</span>
      </p>
    </li>
  </ul>
</template>
