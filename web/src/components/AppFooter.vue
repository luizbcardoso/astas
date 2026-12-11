<script setup lang="ts">
import { inject } from "vue";
import { useI18n } from "vue-i18n";
import BrandLogo from "@/components/BrandLogo.vue";
import InviteLink from "@/components/InviteLink.vue";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { PROGRAM } from "@/program";

/** Content of the App Shell footer, as on FUSE's own site: a small UFN logo on the left (dropped below 360 px, where it does not fit), "Desenvolvido por" and the Overclock logo on the right; the invite above. */
const { t } = useI18n();
const program = inject(PROGRAM, undefined);
/** The full invite does not wrap; below 300 px (240 px with a large font) it takes its short form. */
const narrow = useMediaQuery("(max-width: 299.98px)");
</script>

<template>
  <div class="flex w-full flex-col gap-4">
    <InviteLink v-if="program?.survey_url" :href="program.survey_url" :short="narrow" class="self-start" />
    <div class="flex w-full items-center justify-between gap-4 max-[359.98px]:justify-end">
      <BrandLogo :height="24" :width="59" light="/brand/ufn-on-light.svg" dark="/brand/ufn-on-dark.svg" :alt="t('brand.ufn')" class="max-[359.98px]:hidden" />
      <p class="flex flex-wrap items-center justify-end gap-x-2 gap-y-1">
        <span class="whitespace-nowrap">{{ t("footer.credit") }}</span>
        <BrandLogo :height="20" :width="97" light="/brand/overclock-horizontal-on-light.svg" dark="/brand/overclock-horizontal-on-dark.svg" :alt="t('brand.overclock')" />
      </p>
    </div>
  </div>
</template>
