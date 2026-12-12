<script setup lang="ts">
import { ChartScatter, ChevronRight, CircleDashed, Earth, FlaskConical, House, LibraryBig } from "@lucide/vue";
import { computed, provide, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { api, NotFound, type Program } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import PageState from "@/components/PageState.vue";
import ProgramSwitch from "@/components/ProgramSwitch.vue";
import ShellLink from "@/components/ShellLink.vue";
import { useDashboard } from "@/composables/useDashboard";
import { usePageTitle } from "@/composables/usePageTitle";
import { useResource } from "@/composables/useResource";
import { HOVER } from "@/layouts/shell";
import SiteShell from "@/layouts/SiteShell.vue";
import NotFoundPage from "@/pages/NotFoundPage.vue";
import { PROGRAM } from "@/program";
import { SOFT_DARK } from "@/notice";
import { Alert } from "@/ui/alert";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/ui/collapsible";
import {
  SidebarGroup, SidebarGroupLabel, SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarMenuSub, SidebarMenuSubButton, SidebarMenuSubItem,
  SidebarSeparator,
} from "@/ui/sidebar";

const { t } = useI18n();
const { text } = useDashboard();
const route = useRoute();
const router = useRouter();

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

const { data: overview, reload: reloadOverview } = useResource(() => route.params.slug, () => api.overview(String(route.params.slug)));
const { data: programs } = useResource(ref(), api.programs);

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
const current = computed(() => SECTIONS.find((section) => section.name === route.name || section.also.includes(String(route.name))));
const navigation = computed(() => SECTIONS.map((section) => ({
  label: t(section.label),
  href: router.resolve(to(section.name)).href,
  icon: section.icon,
  active: section === current.value,
})));
const TOPIC = "h-auto items-start gap-2 px-2 py-1.5 text-body-sm leading-snug data-[active=true]:bg-transparent dark:data-[active=true]:bg-transparent data-[active=true]:text-primary-text data-[active=true]:before:absolute data-[active=true]:before:inset-y-1 data-[active=true]:before:-left-[13px] data-[active=true]:before:w-0.5 data-[active=true]:before:rounded-full data-[active=true]:before:bg-primary-text";
</script>

<template>
  <NotFoundPage v-if="state === 'missing'" />

  <SiteShell v-else :groups="[{ items: navigation }]" :label="t('a11y.sections')" :home="to('home')">
    <template #switch><ProgramSwitch v-if="programs && programs.length > 1" :programs="programs" :section="current?.name ?? 'home'" /></template>
    <template v-if="areas.length" #nav>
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
                    <span class="ml-auto text-muted-foreground tabular-nums">{{ area.topics.length }}</span>
                    <ChevronRight class="transition-transform duration-200 group-data-[state=open]/menu-button:rotate-90 [&&]:size-4" />
                  </SidebarMenuButton>
                </CollapsibleTrigger>
                <CollapsibleContent>
                  <SidebarMenuSub>
                    <SidebarMenuSubItem v-for="topic in area.topics" :key="topic.code">
                      <SidebarMenuSubButton :as="ShellLink" :href="topic.href" :active="topic.active" :class="[HOVER, TOPIC]">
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
    <PageState v-if="state !== 'ready'" :state="state" @retry="load(), reloadOverview()" />
    <template v-else>
      <Alert v-if="program && !program.is_validated" variant="soft" intent="info" :class="SOFT_DARK.info">{{ t("programs.notValidated") }}</Alert>
      <RouterView />
    </template>
  </SiteShell>
</template>
