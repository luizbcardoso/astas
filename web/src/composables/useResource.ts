import { ref, watch, type Ref, type WatchSource } from "vue";
import { NotFound } from "@/api";

export type LoadState = "loading" | "ready" | "missing" | "error";

/** Loads `fetcher()` now and whenever `source` changes; a newer request always wins over an older one. */
export function useResource<T>(source: WatchSource, fetcher: () => Promise<T>) {
  const data = ref<T>() as Ref<T | undefined>;
  const state = ref<LoadState>("loading");
  let request = 0;

  async function load() {
    const mine = ++request;
    state.value = "loading";
    try {
      const value = await fetcher();
      if (mine !== request) return;
      data.value = value;
      state.value = "ready";
    } catch (error) {
      if (mine !== request) return;
      state.value = error instanceof NotFound ? "missing" : "error";
    }
  }

  watch(source, load, { immediate: true });
  return { data, state, reload: load };
}
