import { onMounted, ref, shallowRef } from "vue";
import { admin, type Job } from "@/admin/api";
import { useFailure } from "@/admin/useFailure";

export function useStage<T extends { running: Job[] }>(read: () => Promise<T>) {
  const { failure, attempt } = useFailure();
  const status = shallowRef<T>();
  const watching = ref<number>();
  const load = () => attempt(async () => {
    status.value = await read();
    watching.value = status.value.running[0]?.id ?? watching.value;
  });
  const start = (kind: string, mode?: string) => attempt(async () => {
    watching.value = (await admin.startJob(kind, mode)).id;
  });
  onMounted(load);
  return { status, watching, failure, load, start };
}
