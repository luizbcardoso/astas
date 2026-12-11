import "@/assets/css/globals.css";
import "@/assets/css/theme.css";
import { createApp } from "vue";
import App from "@/App.vue";
import { fuseLocale, i18n } from "@/i18n";
import { createFuseLocale } from "@/lib/locale";
import { router } from "@/router";

createApp(App).use(i18n).use(router).use(createFuseLocale(fuseLocale)).mount("#app");
