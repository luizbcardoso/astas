<script setup lang="ts">
import { ExternalLink } from "@lucide/vue";
import { useI18n } from "vue-i18n";
import { Button } from "@/ui/button";

/** Questionnaire invite: shown only when the program has a form link; never a pop-up. */
defineProps<{ href: string; short?: boolean }>();
const { t } = useI18n();
</script>

<template>
  <Button as="a" :href="href" target="_blank" rel="noopener" variant="outline" size="md" class="shrink-0" :icon-trailing="ExternalLink">
    {{ short ? t("invite.short") : t("invite.full") }}
    <span class="sr-only">{{ t("a11y.newTab") }}</span>
  </Button>
</template>
