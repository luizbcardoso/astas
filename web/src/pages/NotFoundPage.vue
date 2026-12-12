<script setup lang="ts">
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import BrokenMolecule from "@/components/BrokenMolecule.vue";
import { usePageTitle } from "@/composables/usePageTitle";
import { ErrorPage } from "@/ui/error-page";

const { t } = useI18n();
const router = useRouter();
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
      @back="router.back()"
    >
      <template #illustration><BrokenMolecule missing class="size-44 tablet:size-56" /></template>
    </ErrorPage>
  </main>
</template>
