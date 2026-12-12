<script setup lang="ts">
import { Building2, CloudDownload, FileChartColumn, FileText, Globe, ListChecks, ListTodo, Rocket } from "@lucide/vue";
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import AccountMenu from "@/admin/AccountMenu.vue";
import { admin, AdminError, type Me } from "@/admin/api";
import LanguageSelect from "@/components/LanguageSelect.vue";
import PageState from "@/components/PageState.vue";
import { usePageTitle } from "@/composables/usePageTitle";
import type { NavGroup } from "@/layouts/shell";
import SiteShell from "@/layouts/SiteShell.vue";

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

const GROUPS = [
  { items: [{ name: "admin-programs", key: "programs", icon: Building2 }] },
  { label: "admin.groups.prepare", items: [
    { name: "admin-harvest", key: "harvest", icon: CloudDownload }, { name: "admin-cleaning", key: "cleaning", icon: ListChecks },
    { name: "admin-texts", key: "texts", icon: FileText }, { name: "admin-openalex", key: "openalex", icon: Globe },
  ] },
  { label: "admin.groups.publish", items: [{ name: "admin-reports", key: "reports", icon: FileChartColumn }, { name: "admin-publication", key: "publication", icon: Rocket }] },
  { label: "admin.groups.follow", items: [{ name: "admin-jobs", key: "jobs", icon: ListTodo }] },
];
const to = (name: string) => ({ name, query: route.query.lang ? { lang: route.query.lang } : {} });
const groups = computed<NavGroup[]>(() => GROUPS.map(({ label, items }) => ({
  label: label && t(label),
  items: items.map(({ name, key, icon }) => ({ label: t(`admin.nav.${key}`), href: router.resolve(to(name)).href, icon, active: route.name === name })),
})));
</script>

<template>
  <SiteShell :groups="groups" :label="t('admin.title')" :home="to('admin-programs')">
    <template #account>
      <AccountMenu v-if="me" :email="me.email" @logout="logout" />
      <LanguageSelect v-else />
    </template>
    <RouterView v-if="me" />
    <PageState v-else :state="failed ? 'error' : 'loading'" @retry="loadMe" />
  </SiteShell>
</template>
