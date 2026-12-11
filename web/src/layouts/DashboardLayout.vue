<script setup lang="ts">
import { FileText, Globe, House, Info, Menu, Shapes } from "@lucide/vue";
import { computed, provide, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { api, NotFound, type Program } from "@/api";
import AppFooter from "@/components/AppFooter.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import InviteLink from "@/components/InviteLink.vue";
import LanguageSelect from "@/components/LanguageSelect.vue";
import ShellLink from "@/components/ShellLink.vue";
import ThemeSwitch from "@/components/ThemeSwitch.vue";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { usePageTitle } from "@/composables/usePageTitle";
import NotFoundPage from "@/pages/NotFoundPage.vue";
import { PROGRAM } from "@/program";
import { SOFT_DARK } from "@/notice";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { Container } from "@/ui/container";
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarHeader, SidebarMenu, SidebarMenuButton, SidebarMenuItem,
  SidebarProvider, SidebarTrigger,
} from "@/ui/sidebar";
import { Skeleton } from "@/ui/skeleton";

/**
 * Composed from FUSE's Sidebar the way FUSE's own site is: the sidebar from 1280 px and a drawer below it;
 * below 1280 px a top bar with the menu trigger, the ASTAS logo and the theme switch; the footer closes the content.
 */
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const isPhone = useMediaQuery("(max-width: 767.98px)");
/** As on FUSE's own site: below 1280 px the top bar holds the menu, the ASTAS logo and the theme switch. */
const isDesktop = useMediaQuery("(min-width: 1280px)");
/** Below 300 px (240 px with a large font) the invite stays in the footer only. */
const narrow = useMediaQuery("(max-width: 299.98px)");

const program = ref<Program>();
const state = ref<"loading" | "ready" | "missing" | "error">("loading");
provide(PROGRAM, program);

async function load() {
  state.value = "loading";
  try {
    program.value = await api.program(String(route.params.slug));
    state.value = "ready";
  } catch (error) {
    state.value = error instanceof NotFound ? "missing" : "error";
  }
}
watch(() => route.params.slug, load, { immediate: true });

usePageTitle(computed(() => program.value?.acronym));

const to = (name: string) => ({ name, params: { slug: route.params.slug }, query: route.query.lang ? { lang: route.query.lang } : {} });
const SECTIONS = [
  { name: "home", label: "nav.home", icon: House, also: [] as string[] },
  { name: "topics", label: "nav.topics", icon: Shapes, also: ["topic"] },
  { name: "works", label: "nav.works", icon: FileText, also: ["work"] },
  { name: "world", label: "nav.world", icon: Globe, also: [] },
  { name: "method", label: "nav.method", icon: Info, also: [] },
];
const navigation = computed(() => SECTIONS.map((section) => ({
  label: t(section.label),
  href: router.resolve(to(section.name)).href,
  icon: section.icon,
  active: route.name === section.name || section.also.includes(String(route.name)),
})));
</script>

<template>
  <NotFoundPage v-if="state === 'missing'" />

  <SidebarProvider v-else class="bg-background text-foreground">
    <Sidebar :label="t('a11y.sections')" :mobile-label="t('app.name')" class="sticky top-0">
      <SidebarHeader class="justify-between">
        <RouterLink :to="to('home')" class="rounded-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
          <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" class="h-7 w-auto" />
        </RouterLink>
        <ThemeSwitch v-if="isDesktop" />
      </SidebarHeader>
      <SidebarContent>
        <nav :aria-label="t('a11y.sections')" class="contents">
          <SidebarGroup>
            <SidebarMenu>
              <SidebarMenuItem v-for="item in navigation" :key="item.href">
                <SidebarMenuButton :as="ShellLink" :href="item.href" :active="item.active" :aria-current="item.active ? 'page' : undefined">
                  <component :is="item.icon" />
                  <span class="truncate">{{ item.label }}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroup>
        </nav>
      </SidebarContent>
      <SidebarFooter class="border-t border-border/60">
        <InviteLink v-if="program?.survey_url && isDesktop" :href="program.survey_url" class="w-full" />
        <LanguageSelect class="w-full" />
      </SidebarFooter>
    </Sidebar>

    <div class="flex min-w-0 flex-1 flex-col">
      <header class="sticky top-0 z-40 flex h-14 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur-md tablet:px-8 desktop:hidden">
        <SidebarTrigger class="-ml-2 size-9"><Menu /></SidebarTrigger>
        <RouterLink :to="to('home')" class="rounded-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
          <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" class="h-6 w-auto" />
        </RouterLink>
        <div class="ml-auto flex items-center gap-2">
          <InviteLink v-if="program?.survey_url && !narrow" :href="program.survey_url" :short="isPhone" />
          <ThemeSwitch v-if="!isDesktop" />
        </div>
      </header>

      <main id="conteudo" tabindex="-1" class="flex-1 outline-none">
        <Container class="flex min-h-svh flex-col gap-8 py-8 desktop:py-12">
          <div v-if="state === 'loading'" class="flex flex-col gap-4" aria-busy="true">
            <Skeleton class="h-9 w-2/3" />
            <Skeleton class="h-24 w-full" />
          </div>
          <Alert v-else-if="state === 'error'" variant="soft" intent="danger" :class="SOFT_DARK.danger" role="alert">
            {{ t("errors.load") }}
            <Button variant="link" size="sm" @click="load">{{ t("errors.retry") }}</Button>
          </Alert>
          <template v-else>
            <Alert v-if="program && !program.is_validated" variant="soft" intent="info" :class="SOFT_DARK.info">{{ t("programs.notValidated") }}</Alert>
            <RouterView />
          </template>
        </Container>
      </main>

      <Container as="footer" class="w-full">
        <div class="border-t border-border/60 py-6 text-body-sm text-muted-foreground">
          <AppFooter />
        </div>
      </Container>
    </div>
  </SidebarProvider>
</template>
