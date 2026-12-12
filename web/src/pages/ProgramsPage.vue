<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "@/api";
import AppFooter from "@/components/AppFooter.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import BrokenMolecule from "@/components/BrokenMolecule.vue";
import LanguageSelect from "@/components/LanguageSelect.vue";
import PageState from "@/components/PageState.vue";
import ProgramCard from "@/components/ProgramCard.vue";
import ThemeSwitch from "@/components/ThemeSwitch.vue";
import { useDashboard } from "@/composables/useDashboard";
import { usePageTitle } from "@/composables/usePageTitle";
import { useResource } from "@/composables/useResource";
import { Container } from "@/ui/container";

const { t, to } = useDashboard();
const router = useRouter();
usePageTitle();

const { data: programs, state, reload } = useResource(ref(), async () => {
  const found = await api.programs();
  if (found.length === 1) await router.replace(to("home", { slug: found[0].slug }));
  return found;
});
</script>

<template>
  <div class="flex min-h-svh flex-col bg-background text-foreground">
    <Container as="header" class="flex flex-wrap items-center justify-between gap-1 py-4">
      <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" :height="28" />
      <div class="flex items-center gap-1 tablet:gap-2">
        <LanguageSelect class="w-36" />
        <ThemeSwitch />
      </div>
    </Container>
    <main id="conteudo" tabindex="-1" class="flex flex-1 flex-col outline-none">
      <Container class="flex flex-1 flex-col gap-10 py-8 tablet:py-14">
        <PageState v-if="state !== 'ready'" :state="state" @retry="reload" />
        <div v-else-if="!programs?.length" class="flex flex-1 flex-col items-center justify-center gap-6 text-center">
          <BrokenMolecule missing class="size-44 tablet:size-56" />
          <div class="flex max-w-md flex-col gap-2">
            <h1 class="text-heading-5 font-semibold text-balance tablet:text-heading-4">{{ t("programs.empty") }}</h1>
            <p class="text-body-md text-pretty text-muted-foreground">{{ t("programs.emptyText") }}</p>
          </div>
        </div>
        <template v-else-if="programs.length > 1">
          <div class="flex max-w-2xl flex-col gap-4">
            <h1 class="text-heading-2 font-bold tracking-tight text-balance tablet:text-display-sm">{{ t("programs.heading") }}</h1>
            <p class="text-body-lg text-pretty text-muted-foreground">{{ t("programs.lead") }}</p>
          </div>
          <ul class="grid gap-4 tablet:grid-cols-2">
            <li v-for="program in programs" :key="program.slug" class="flex tablet:last:odd:col-span-2"><ProgramCard :program="program" /></li>
          </ul>
        </template>
      </Container>
    </main>
    <Container as="footer">
      <div class="border-t border-border py-6 text-body-sm text-muted-foreground"><AppFooter /></div>
    </Container>
  </div>
</template>
