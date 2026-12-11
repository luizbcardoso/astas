<script setup lang="ts">
import { useI18n } from "vue-i18n";
import { usePageTitle } from "@/composables/usePageTitle";
import { ErrorPage } from "@/ui/error-page";

const { t } = useI18n();
usePageTitle();
</script>

<template>
  <main id="conteudo" tabindex="-1" class="bg-background text-foreground">
    <ErrorPage
      :code="t('errors.notFoundCode')"
      :title="t('errors.notFoundTitle')"
      :description="t('errors.notFoundDescription')"
      :back-label="t('errors.back')"
      :home-label="t('errors.home')"
      home-href="/dashboard"
    />
  </main>
</template>
