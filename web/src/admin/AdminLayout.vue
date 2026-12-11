<script setup lang="ts">
import { Building2, CloudDownload, FileChartColumn, FileText, Globe, ListChecks, ListTodo, LogOut, Rocket } from "@lucide/vue";
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { admin, AdminError, type Me } from "@/admin/api";
import BrandLogo from "@/components/BrandLogo.vue";
import LanguageSelect from "@/components/LanguageSelect.vue";
import ShellLink from "@/components/ShellLink.vue";
import ThemeSwitch from "@/components/ThemeSwitch.vue";
import { usePageTitle } from "@/composables/usePageTitle";
import { Alert } from "@/ui/alert";
import { AppShellSidebar, type AppShellNavGroup } from "@/ui/app-shell";
import { Button } from "@/ui/button";
import { Skeleton } from "@/ui/skeleton";

/** Admin frame: the same FUSE App Shell as the dashboard. Without a session it sends to the sign-in page. */
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const me = ref<Me>();
const failed = ref(false);
usePageTitle();

async function loadMe() {
  failed.value = false;
  try {
    me.value = await admin.me();
  } catch (error) {
    if (error instanceof AdminError && error.status === 401) router.replace({ name: "admin-login", query: { next: route.fullPath } });
    else failed.value = true;
  }
}
onMounted(loadMe);

async function logout() {
  await admin.logout();
  router.replace({ name: "admin-login" });
}

const SECTIONS = [
  { name: "admin-programs", label: "admin.nav.programs", icon: Building2 },
  { name: "admin-harvest", label: "admin.nav.harvest", icon: CloudDownload },
  { name: "admin-cleaning", label: "admin.nav.cleaning", icon: ListChecks },
  { name: "admin-texts", label: "admin.nav.texts", icon: FileText },
  { name: "admin-openalex", label: "admin.nav.openalex", icon: Globe },
  { name: "admin-reports", label: "admin.nav.reports", icon: FileChartColumn },
  { name: "admin-publication", label: "admin.nav.publication", icon: Rocket },
  { name: "admin-jobs", label: "admin.nav.jobs", icon: ListTodo },
];
const navigation = computed<AppShellNavGroup[]>(() => [{
  label: t("admin.title"),
  items: SECTIONS.map((s) => ({ label: t(s.label), href: router.resolve({ name: s.name, query: route.query.lang ? { lang: route.query.lang } : {} }).href, icon: s.icon, active: route.name === s.name })),
}]);
</script>

<template>
  <AppShellSidebar :navigation="navigation" :link-as="ShellLink" :navigation-label="t('admin.title')" class="admin-shell text-foreground">
    <template #logo>
      <div class="flex items-center justify-between gap-2">
        <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" class="h-7 w-auto" />
        <ThemeSwitch />
      </div>
    </template>
    <template #breadcrumb>
      <p class="text-body-sm font-medium text-muted-foreground">{{ t("admin.title") }}</p>
    </template>
    <template #sidebar-footer>
      <LanguageSelect class="w-full" />
      <div v-if="me" class="flex items-center justify-between gap-2 px-1">
        <span class="min-w-0 truncate text-body-sm text-muted-foreground">{{ me.email }}</span>
        <Button variant="ghost" size="sm" :icon-leading="LogOut" @click="logout">{{ t("admin.logout") }}</Button>
      </div>
    </template>
    <div id="conteudo" tabindex="-1" class="flex flex-col gap-8 outline-none">
      <RouterView v-if="me" />
      <Alert v-else-if="failed" variant="soft" intent="danger" role="alert">
        {{ t("errors.load") }}
        <Button variant="link" size="sm" @click="loadMe">{{ t("errors.retry") }}</Button>
      </Alert>
      <div v-else class="flex flex-col gap-4" aria-busy="true"><Skeleton class="h-9 w-1/2" /><Skeleton class="h-40 w-full" /></div>
    </div>
  </AppShellSidebar>
</template>
