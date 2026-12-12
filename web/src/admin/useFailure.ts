import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { AdminError } from "@/admin/api";

export function useFailure() {
  const { t } = useI18n();
  const failure = ref("");
  async function attempt<T>(action: () => Promise<T>) {
    failure.value = "";
    try {
      return await action();
    } catch (error) {
      failure.value = t(`admin.errors.${error instanceof AdminError ? error.code : "error"}`, t("admin.errors.error"));
    }
  }
  return { failure, attempt };
}
