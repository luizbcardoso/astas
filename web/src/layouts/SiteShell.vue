<script setup lang="ts">
import { Menu, X } from "@lucide/vue";
import { useI18n } from "vue-i18n";
import type { RouteLocationRaw } from "vue-router";
import AppFooter from "@/components/AppFooter.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import LanguageSelect from "@/components/LanguageSelect.vue";
import ShellLink from "@/components/ShellLink.vue";
import ThemeSwitch from "@/components/ThemeSwitch.vue";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { HOVER, type NavGroup } from "@/layouts/shell";
import { Container } from "@/ui/container";
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupLabel, SidebarHeader, SidebarMenu, SidebarMenuButton, SidebarMenuItem,
  SidebarProvider, SidebarTrigger,
} from "@/ui/sidebar";

defineProps<{ groups: NavGroup[]; label: string; home: RouteLocationRaw }>();
const { t } = useI18n();
const isDesktop = useMediaQuery("(min-width: 1280px)");
const ACTIVE = "data-[active=true]:bg-blue-spark-200 data-[active=true]:font-semibold data-[active=true]:text-primary-text data-[active=true]:shadow-none dark:data-[active=true]:bg-primary-soft data-[active=true]:[&_svg]:text-primary-text";
</script>

<template>
  <SidebarProvider class="site-shell bg-background text-foreground">
    <Sidebar :label="label" :mobile-label="t('app.name')" class="sticky top-0 data-[collapsed=false]:w-72">
      <SidebarContent>
        <SidebarHeader class="justify-between px-1! pt-2 pb-0">
          <RouterLink :to="home" class="rounded-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
            <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" class="h-7 w-auto" />
          </RouterLink>
          <ThemeSwitch v-if="isDesktop" />
          <SidebarTrigger v-else :label="t('a11y.closeMenu')" class="inline-flex! size-9"><X /></SidebarTrigger>
        </SidebarHeader>
        <slot name="switch" />
        <nav :aria-label="label" class="contents">
          <SidebarGroup v-for="(group, index) in groups" :key="index">
            <SidebarGroupLabel v-if="group.label" class="pb-2 text-body-sm font-semibold text-foreground">{{ group.label }}</SidebarGroupLabel>
            <SidebarMenu>
              <SidebarMenuItem v-for="item in group.items" :key="item.href">
                <SidebarMenuButton :as="ShellLink" :href="item.href" :active="item.active" :aria-current="item.active ? 'page' : undefined" :class="[HOVER, ACTIVE]">
                  <component :is="item.icon" />
                  <span class="truncate">{{ item.label }}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroup>
        </nav>
        <slot name="nav" />
      </SidebarContent>
      <SidebarFooter class="border-t border-border">
        <slot name="account"><LanguageSelect class="w-full" /></slot>
      </SidebarFooter>
    </Sidebar>

    <div class="flex min-w-0 flex-1 flex-col">
      <header class="sticky top-0 z-40 flex h-14 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur-md tablet:px-8 desktop:hidden">
        <SidebarTrigger class="-ml-2 size-9"><Menu /></SidebarTrigger>
        <RouterLink :to="home" class="rounded-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
          <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" class="h-6 w-auto" />
        </RouterLink>
        <ThemeSwitch v-if="!isDesktop" class="ml-auto" />
      </header>

      <main id="conteudo" tabindex="-1" class="flex-1 outline-none">
        <Container class="flex flex-col gap-8 py-8 desktop:py-12"><slot /></Container>
      </main>

      <Container as="footer" class="w-full">
        <div class="border-t border-border py-6 text-body-sm text-muted-foreground"><AppFooter /></div>
      </Container>
    </div>
  </SidebarProvider>
</template>
