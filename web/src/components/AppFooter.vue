<script setup lang="ts">
import { useI18n } from "vue-i18n";
import BrandLogo from "@/components/BrandLogo.vue";

const { t } = useI18n();
</script>

<template>
  <div class="flex w-full items-center justify-between gap-4 max-[359.98px]:justify-end">
    <BrandLogo :height="24" :width="59" light="/brand/ufn-on-light.svg" dark="/brand/ufn-on-dark.svg" :alt="t('brand.ufn')" class="max-[359.98px]:hidden" />
    <p class="flex flex-wrap items-center justify-end gap-x-2 gap-y-1">
      <span class="whitespace-nowrap">{{ t("footer.credit") }}</span>
      <BrandLogo :height="20" :width="97" light="/brand/overclock-horizontal-on-light.svg" dark="/brand/overclock-horizontal-on-dark.svg" :alt="t('brand.overclock')" />
    </p>
  </div>
</template>
