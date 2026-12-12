import { nextTick } from "vue";
import { createRouter, createWebHistory, type RouteLocationNormalized } from "vue-router";
import { i18n, isLanguage, setLanguage, storedLanguage } from "@/i18n";

export const SECTIONS = [
  { name: "home", path: "", icon: "home" },
  { name: "topics", path: "topicos", icon: "topics" },
  { name: "works", path: "trabalhos", icon: "works" },
  { name: "world", path: "mundo", icon: "world" },
] as const;

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/dashboard" },
    { path: "/dashboard", name: "programs", component: () => import("@/pages/ProgramsPage.vue"), meta: { title: "programs.title" } },
    {
      path: "/dashboard/:slug",
      component: () => import("@/layouts/DashboardLayout.vue"),
      children: [
        { path: "", name: "home", component: () => import("@/pages/HomePage.vue"), meta: { title: "pages.home" } },
        { path: "topicos", name: "topics", component: () => import("@/pages/TopicsPage.vue"), meta: { title: "pages.topics" } },
        { path: "topicos/:code", name: "topic", component: () => import("@/pages/TopicPage.vue"), meta: { title: "pages.topic" } },
        { path: "trabalhos", name: "works", component: () => import("@/pages/WorksPage.vue"), meta: { title: "pages.works" } },
        { path: "trabalhos/:id", name: "work", component: () => import("@/pages/WorkPage.vue"), meta: { title: "pages.work" } },
        { path: "mundo", name: "world", component: () => import("@/pages/WorldPage.vue"), meta: { title: "pages.world" } },
        { path: "metodo", name: "method", component: () => import("@/pages/MethodPage.vue"), meta: { title: "pages.method" } },
      ],
    },
    { path: "/admin/entrar", name: "admin-login", component: () => import("@/pages/admin/LoginPage.vue"), meta: { title: "admin.login.title" } },
    {
      path: "/admin",
      component: () => import("@/admin/AdminLayout.vue"),
      children: [
        { path: "", redirect: { name: "admin-programs" } },
        { path: "programas", name: "admin-programs", component: () => import("@/pages/admin/ProgramsPage.vue"), meta: { title: "admin.nav.programs" } },
        { path: "coleta", name: "admin-harvest", component: () => import("@/pages/admin/HarvestPage.vue"), meta: { title: "admin.nav.harvest" } },
        { path: "limpeza", name: "admin-cleaning", component: () => import("@/pages/admin/CleaningPage.vue"), meta: { title: "admin.nav.cleaning" } },
        { path: "textos", name: "admin-texts", component: () => import("@/pages/admin/TextsPage.vue"), meta: { title: "admin.nav.texts" } },
        { path: "openalex", name: "admin-openalex", component: () => import("@/pages/admin/OpenAlexPage.vue"), meta: { title: "admin.nav.openalex" } },
        { path: "relatorios", name: "admin-reports", component: () => import("@/pages/admin/ReportsPage.vue"), meta: { title: "admin.nav.reports" } },
        { path: "publicacao", name: "admin-publication", component: () => import("@/pages/admin/PublicationPage.vue"), meta: { title: "admin.nav.publication" } },
        { path: "jobs", name: "admin-jobs", component: () => import("@/pages/admin/JobsPage.vue"), meta: { title: "admin.nav.jobs" } },
      ],
    },
    { path: "/:rest(.*)*", name: "not-found", component: () => import("@/pages/NotFoundPage.vue"), meta: { title: "errors.notFoundTitle" } },
  ],
  scrollBehavior: (to, _from, saved) => saved ?? (to.hash ? { el: to.hash } : { top: 0 }),
});

/** `?lang` wins, then the stored choice, then Portuguese; `?lang` is carried across internal links. */
router.beforeEach((to, from) => {
  const asked = to.query.lang;
  if (isLanguage(asked)) {
    if (asked !== i18n.global.locale.value) setLanguage(asked);
    return true;
  }
  if (isLanguage(from.query.lang)) return { ...to, query: { ...to.query, lang: from.query.lang } };
  if (!from.matched.length) setLanguage(storedLanguage() ?? "pt-BR");
  return true;
});

export function documentTitle(route: RouteLocationNormalized, program?: string): string {
  const page = i18n.global.t(String(route.meta.title ?? "app.name"));
  return program ? i18n.global.t("app.documentTitle", { page, program }) : `${page} · ASTAS`;
}

/** WCAG 2.4.3: after an in-app navigation, focus moves to the new page's heading. */
router.afterEach(async (to, from) => {
  if (!from.matched.length || to.path === from.path) return;
  await nextTick();
  // Pages that load data render their h1 only when it arrives: look again for up to 2 s.
  let tries = 0;
  const focusHeading = () => {
    const heading = document.querySelector<HTMLElement>("main h1");
    if (!heading) {
      if (++tries < 40) window.setTimeout(focusHeading, 50);
      return;
    }
    if (!heading.hasAttribute("tabindex")) heading.setAttribute("tabindex", "-1");
    heading.style.outline = "none";
    heading.focus();
  };
  window.setTimeout(focusHeading, 0);
});
