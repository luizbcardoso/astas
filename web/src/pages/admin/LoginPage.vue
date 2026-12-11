<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { admin, AdminError } from "@/admin/api";
import BrandLogo from "@/components/BrandLogo.vue";
import { usePageTitle } from "@/composables/usePageTitle";
import { Alert } from "@/ui/alert";
import { AuthCard } from "@/ui/auth-card";
import { Button } from "@/ui/button";
import { Input } from "@/ui/input";

/** The first visit creates the account with the one-time code; afterwards, e-mail and password. */
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
usePageTitle();
const setup = ref<boolean>();
const form = reactive({ code: "", email: "", password: "" });
const error = ref("");
const busy = ref(false);

onMounted(async () => (setup.value = (await admin.setupRequired()).required));

async function submit() {
  error.value = "";
  busy.value = true;
  try {
    if (setup.value) await admin.setup(form.code, form.email, form.password);
    else await admin.login(form.email, form.password);
    const next = typeof route.query.next === "string" && route.query.next.startsWith("/admin") ? route.query.next : "/admin/programas";
    router.replace(next);
  } catch (failure) {
    const code = failure instanceof AdminError ? failure.code : "error";
    error.value = t(`admin.errors.${code}`, t("admin.errors.error"));
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <main id="conteudo" tabindex="-1" class="min-h-svh bg-background text-foreground">
    <AuthCard
      v-if="setup !== undefined" :title="setup ? t('admin.setup.title') : t('admin.login.title')"
      :description="setup ? t('admin.setup.description') : t('admin.login.description')"
    >
      <template #logo>
        <BrandLogo light="/brand/astas/astas-horizontal-solid-on-light.svg" dark="/brand/astas/astas-horizontal-solid-on-dark.svg" :alt="t('app.name')" class="h-8 w-auto" />
      </template>
      <form class="flex flex-col gap-4" @submit.prevent="submit">
        <Alert v-if="error" variant="soft" intent="danger" role="alert">{{ error }}</Alert>
        <Input v-if="setup" id="codigo" v-model="form.code" :label="t('admin.setup.code')" autocomplete="one-time-code" required />
        <Input id="email" v-model="form.email" type="email" :label="t('admin.login.email')" autocomplete="username" required />
        <Input
          id="senha" v-model="form.password" type="password" :label="t('admin.login.password')"
          :hint="setup ? t('admin.setup.passwordHint') : undefined" :autocomplete="setup ? 'new-password' : 'current-password'" required
        />
        <Button type="submit" :loading="busy">{{ setup ? t("admin.setup.submit") : t("admin.login.submit") }}</Button>
      </form>
    </AuthCard>
  </main>
</template>
