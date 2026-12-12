<script setup lang="ts">
import { useI18n } from "vue-i18n";
import BrandLogo from "@/components/BrandLogo.vue";

const { t } = useI18n();
const LINK = "flex min-h-6 items-center rounded-sm outline-none transition-opacity hover:opacity-75 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-4 focus-visible:ring-offset-background";
</script>

<template>
  <div class="flex w-full items-center justify-between gap-4 max-[359.98px]:justify-end">
    <a href="https://ufn.edu.br" target="_blank" rel="noopener" :class="LINK" class="max-[359.98px]:hidden">
      <BrandLogo :height="24" :width="59" light="/brand/ufn-on-light.svg" dark="/brand/ufn-on-dark.svg" :alt="`${t('brand.ufn')} ${t('a11y.newTab')}`" />
    </a>
    <p class="flex flex-wrap items-center justify-end gap-x-2 gap-y-1">
      <span class="whitespace-nowrap">{{ t("footer.credit") }}</span>
      <a href="https://overclk.tech" target="_blank" rel="noopener" :class="LINK">
        <BrandLogo :height="20" :width="97" light="/brand/overclock-horizontal-on-light.svg" dark="/brand/overclock-horizontal-on-dark.svg" :alt="`${t('brand.overclock')} ${t('a11y.newTab')}`" />
      </a>
    </p>
  </div>
</template>
