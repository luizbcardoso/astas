<script setup lang="ts">
import { ChevronRight } from "@lucide/vue";
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { api, type ProgramSummary } from "@/api";
import AppFooter from "@/components/AppFooter.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import LanguageSelect from "@/components/LanguageSelect.vue";
import ThemeSwitch from "@/components/ThemeSwitch.vue";
import { usePageTitle } from "@/composables/usePageTitle";
import { localized, type Language } from "@/i18n";
import { SOFT_DARK } from "@/notice";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { Card, CardContent } from "@/ui/card";
import { Container } from "@/ui/container";
import { Skeleton } from "@/ui/skeleton";

const { t, locale } = useI18n();
const route = useRoute();
const programs = ref<ProgramSummary[]>();
const failed = ref(false);
usePageTitle();

async function load() {
  failed.value = false;
  try {
    programs.value = await api.programs();
  } catch {
    failed.value = true;
  }
}
onMounted(load);
</script>

<template>
  <div class="flex min-h-svh flex-col bg-background text-foreground">
    <header class="flex flex-wrap items-center justify-between gap-2 border-b border-border px-4 py-2 md:px-8">
      <BrandLogo
        light="/brand/astas/astas-horizontal-solid-on-light.svg"
        dark="/brand/astas/astas-horizontal-solid-on-dark.svg"
        :alt="t('app.name')"
        :height="28"
      />
      <div class="flex items-center gap-2">
        <LanguageSelect class="w-36" />
        <ThemeSwitch />
      </div>
    </header>
    <main id="conteudo" tabindex="-1" class="mx-auto flex w-full max-w-3xl flex-1 animate-fade flex-col gap-6 px-4 py-8">
      <h1 tabindex="-1" class="text-heading-3 font-semibold tablet:text-heading-2">{{ t("programs.title") }}</h1>
      <p class="text-body-md text-muted-foreground tablet:text-body-lg">{{ t("programs.lead") }}</p>
      <Skeleton v-if="!programs && !failed" class="h-24 w-full" />
      <Alert v-else-if="failed" variant="soft" intent="danger" :class="SOFT_DARK.danger" role="alert">
        {{ t("errors.load") }}
        <Button variant="link" size="sm" @click="load">{{ t("errors.retry") }}</Button>
      </Alert>
      <p v-else-if="!programs?.length" class="text-body-md text-muted-foreground">{{ t("programs.empty") }}</p>
      <ul v-else class="flex flex-col gap-3">
        <li v-for="program in programs" :key="program.slug">
          <Card class="relative transition-colors focus-within:ring-2 focus-within:ring-ring">
            <CardContent class="flex items-center gap-4 p-4">
              <div class="min-w-0 flex-1">
                <RouterLink
                  :to="{ path: `/dashboard/${program.slug}`, query: route.query.lang ? { lang: route.query.lang } : {} }"
                  class="text-action-lg font-semibold text-primary-text after:absolute after:inset-0 focus-visible:outline-none"
                >
                  {{ program.acronym }}
                </RouterLink>
                <p class="text-body-md text-muted-foreground" :lang="localized(program.name, locale as Language).lang">
                  {{ localized(program.name, locale as Language).text }}
                </p>
              </div>
              <ChevronRight class="size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
            </CardContent>
          </Card>
        </li>
      </ul>
    </main>
    <footer class="border-t border-border text-body-sm text-muted-foreground">
      <Container class="flex flex-col gap-3 py-5 tablet:flex-row tablet:items-center tablet:justify-between">
        <AppFooter />
      </Container>
    </footer>
  </div>
</template>
