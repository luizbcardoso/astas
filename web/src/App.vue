<script setup lang="ts">
import { ConfigProvider } from "reka-ui";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { fuseLocale } from "@/i18n";

const { t } = useI18n();
/** Reka UI names some buttons itself in English ("Previous Page"); its accessible names follow the FUSE text shown. */
const translations = computed(() => ({
  paginationPrev: fuseLocale.paginationPrev.label,
  paginationNext: fuseLocale.paginationNext.label,
  paginationFirst: fuseLocale.paginationFirst.label,
  paginationLast: fuseLocale.paginationLast.label,
}));
</script>

<template>
  <ConfigProvider :translations="translations">
    <a
      href="#conteudo"
      class="sr-only z-[60] rounded-md bg-primary px-4 py-3 text-action-md text-primary-foreground focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
    >
      {{ t("a11y.skip") }}
    </a>
    <RouterView />
  </ConfigProvider>
</template>
