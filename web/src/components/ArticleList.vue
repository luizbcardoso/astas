<script setup lang="ts">
import { ExternalLink } from "@lucide/vue";
import type { Article } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

/** Related OpenAlex articles, chosen at generation; each opens its DOI or OpenAlex page in a new tab. */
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
        class="block rounded-sm text-body-md font-medium text-foreground underline decoration-muted-foreground/60 underline-offset-4 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        {{ item.title }}<ExternalLink aria-hidden="true" class="ml-1.5 inline size-3.5 align-baseline text-muted-foreground" />
        <span class="sr-only">{{ t("a11y.newTab") }}</span>
      </a>
      <p class="text-body-sm text-muted-foreground">
        <span v-if="item.venue" lang="en">{{ item.venue }}</span><template v-if="item.venue && item.year"> · </template>{{ item.year }}
      </p>
      <p v-if="item.terms.length" class="text-body-sm text-muted-foreground">
        {{ t("topics.sharedTerms", { terms: "" }) }}<span lang="en">{{ item.terms.join(", ") }}</span>
      </p>
    </li>
  </ul>
</template>
