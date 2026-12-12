<script setup lang="ts">
import { ChartScatter, ChevronRight, CircleDashed, Earth, FlaskConical, House, LibraryBig, Menu, X } from "@lucide/vue";
import { computed, provide, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { api, NotFound, type Program } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import AppFooter from "@/components/AppFooter.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import LanguageSelect from "@/components/LanguageSelect.vue";
import ShellLink from "@/components/ShellLink.vue";
import ThemeSwitch from "@/components/ThemeSwitch.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { usePageTitle } from "@/composables/usePageTitle";
import { useResource } from "@/composables/useResource";
import NotFoundPage from "@/pages/NotFoundPage.vue";
import { PROGRAM } from "@/program";
import { SOFT_DARK } from "@/notice";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/ui/collapsible";
import { Container } from "@/ui/container";
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupLabel, SidebarHeader, SidebarMenu, SidebarMenuButton, SidebarMenuItem,
  SidebarMenuSub, SidebarMenuSubButton, SidebarMenuSubItem, SidebarProvider, SidebarSeparator, SidebarTrigger,
} from "@/ui/sidebar";
import { Skeleton } from "@/ui/skeleton";

const { t } = useI18n();
const { text } = useDashboard();
const route = useRoute();
const router = useRouter();
const isDesktop = useMediaQuery("(min-width: 1280px)");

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

const { data: overview } = useResource(() => route.params.slug, () => api.overview(String(route.params.slug)));

const to = (name: string, params = {}) => ({ name, params: { slug: route.params.slug, ...params }, query: route.query.lang ? { lang: route.query.lang } : {} });
const SECTIONS = [
  { name: "home", label: "nav.home", icon: House, also: [] as string[] },
  { name: "topics", label: "nav.topics", icon: ChartScatter, also: ["topic"] },
  { name: "works", label: "nav.works", icon: LibraryBig, also: ["work"] },
  { name: "world", label: "nav.world", icon: Earth, also: [] },
  { name: "method", label: "nav.method", icon: FlaskConical, also: [] },
];
const topics = computed(() => (overview.value?.topics ?? []).map((topic) => ({
  code: topic.code,
  area: topic.area,
  label: text(topic.label),
  href: router.resolve(to("topic", { code: topic.code })).href,
  active: topic.code === route.params.code,
})));
const areas = computed(() => [...new Set(topics.value.map((topic) => topic.area))].map((area) => ({
  key: area ?? "none",
  icon: area ? AREA_ICON[area] : CircleDashed,
  color: area ? AREA_VAR[area] : undefined,
  topics: topics.value.filter((topic) => topic.area === area),
})));
const opened = ref<Record<string, boolean>>({});
watch(() => topics.value.find((topic) => topic.active), (topic) => {
  if (topic) opened.value[topic.area ?? "none"] = true;
}, { immediate: true });
const navigation = computed(() => SECTIONS.map((section) => ({
  label: t(section.label),
  href: router.resolve(to(section.name)).href,
  icon: section.icon,
  active: route.name === section.name || section.also.includes(String(route.name)),
})));
const HOVER = "hover:bg-obsidian-200/80 dark:hover:bg-secondary/60";
const ACTIVE = "data-[active=true]:bg-blue-spark-200 data-[active=true]:font-semibold data-[active=true]:text-primary-text data-[active=true]:shadow-none dark:data-[active=true]:bg-primary-soft data-[active=true]:[&_svg]:text-primary-text";
const TOPIC = "h-auto items-start gap-2 px-2 py-1.5 text-body-sm leading-snug data-[active=true]:bg-transparent dark:data-[active=true]:bg-transparent data-[active=true]:text-primary-text data-[active=true]:before:absolute data-[active=true]:before:inset-y-1 data-[active=true]:before:-left-[13px] data-[active=true]:before:w-0.5 data-[active=true]:before:rounded-full data-[active=true]:before:bg-primary-text";
</script>

<template>
  <NotFoundPage v-if="state === 'missing'" />

  <SidebarProvider v-else class="bg-background text-foreground">
    <Sidebar :label="t('a11y.sections')" :mobile-label="t('app.name')" class="sticky top-0 data-[collapsed=false]:w-72">
      <SidebarContent>
        <SidebarHeader class="justify-between px-1! pt-2 pb-0">
          <RouterLink :to="to('home')" class="rounded-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
            <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" class="h-7 w-auto" />
          </RouterLink>
          <ThemeSwitch v-if="isDesktop" />
          <SidebarTrigger v-else :label="t('a11y.closeMenu')" class="inline-flex! size-9"><X /></SidebarTrigger>
        </SidebarHeader>
        <nav :aria-label="t('a11y.sections')" class="contents">
          <SidebarGroup>
            <SidebarMenu>
              <SidebarMenuItem v-for="item in navigation" :key="item.href">
                <SidebarMenuButton
                  :as="ShellLink" :href="item.href" :active="item.active" :aria-current="item.active ? 'page' : undefined"
                  :class="[HOVER, ACTIVE]"
                >
                  <component :is="item.icon" />
                  <span class="truncate">{{ item.label }}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroup>
        </nav>
        <template v-if="areas.length">
          <SidebarSeparator class="my-0" />
          <nav :aria-label="t('topics.byArea')">
            <SidebarGroup>
              <SidebarGroupLabel class="pb-2 text-body-sm font-semibold text-foreground">{{ t("topics.byArea") }}</SidebarGroupLabel>
              <SidebarMenu>
                <SidebarMenuItem v-for="area in areas" :key="area.key">
                  <Collapsible v-model:open="opened[area.key]">
                    <CollapsibleTrigger as-child>
                      <SidebarMenuButton :class="HOVER">
                        <component :is="area.icon" :style="{ color: area.color }" />
                        <span class="truncate">{{ t(`areas.${area.key}`) }}</span>
                        <ChevronRight class="ml-auto transition-transform duration-200 group-data-[state=open]/menu-button:rotate-90 [&&]:size-4" />
                      </SidebarMenuButton>
                    </CollapsibleTrigger>
                    <CollapsibleContent>
                      <SidebarMenuSub>
                        <SidebarMenuSubItem v-for="topic in area.topics" :key="topic.code">
                          <SidebarMenuSubButton :as="ShellLink" :href="topic.href" :active="topic.active" :class="[HOVER, TOPIC]">
                            <span class="shrink-0 tabular-nums">{{ topic.code }}</span>
                            <span class="min-w-0" :lang="topic.label.lang">{{ topic.label.text }}</span>
                          </SidebarMenuSubButton>
                        </SidebarMenuSubItem>
                      </SidebarMenuSub>
                    </CollapsibleContent>
                  </Collapsible>
                </SidebarMenuItem>
              </SidebarMenu>
            </SidebarGroup>
          </nav>
        </template>
      </SidebarContent>
      <SidebarFooter class="border-t border-border">
        <LanguageSelect class="w-full" />
      </SidebarFooter>
    </Sidebar>

    <div class="flex min-w-0 flex-1 flex-col">
      <header class="sticky top-0 z-40 flex h-14 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur-md tablet:px-8 desktop:hidden">
        <SidebarTrigger class="-ml-2 size-9"><Menu /></SidebarTrigger>
        <RouterLink :to="to('home')" class="rounded-md focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
          <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" class="h-6 w-auto" />
        </RouterLink>
        <ThemeSwitch v-if="!isDesktop" class="ml-auto" />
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
        <div class="border-t border-border py-6 text-body-sm text-muted-foreground">
          <AppFooter />
        </div>
      </Container>
    </div>
  </SidebarProvider>
</template>
