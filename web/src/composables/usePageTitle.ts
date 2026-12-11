import { watchEffect, type Ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { documentTitle } from "@/router";

export function usePageTitle(program?: Ref<string | undefined>) {
  const route = useRoute();
  const { locale } = useI18n();
  watchEffect(() => {
    void locale.value;
    document.title = documentTitle(route, program?.value);
  });
}
