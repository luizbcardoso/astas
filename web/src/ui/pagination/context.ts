import {
  computed,
  inject,
  provide,
  type ComputedRef,
  type InjectionKey,
} from "vue";
import type { PaginationItemVariants } from ".";

export type PaginationSize = NonNullable<PaginationItemVariants["size"]>;

interface PaginationContext {
  size: ComputedRef<PaginationSize>;
}

const PAGINATION_KEY: InjectionKey<PaginationContext> = Symbol("pagination");

export function providePaginationContext(context: PaginationContext) {
  provide(PAGINATION_KEY, context);
}

export function usePaginationContext(): PaginationContext {
  return inject(PAGINATION_KEY, { size: computed<PaginationSize>(() => "md") });
}
