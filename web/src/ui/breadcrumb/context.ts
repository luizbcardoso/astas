import {
  computed,
  inject,
  provide,
  type ComputedRef,
  type InjectionKey,
} from "vue";
import type { BreadcrumbItemVariants } from ".";

export type BreadcrumbSize = NonNullable<BreadcrumbItemVariants["size"]>;

interface BreadcrumbContext {
  size: ComputedRef<BreadcrumbSize>;
}

const BREADCRUMB_KEY: InjectionKey<BreadcrumbContext> = Symbol("breadcrumb");

export function provideBreadcrumbContext(context: BreadcrumbContext) {
  provide(BREADCRUMB_KEY, context);
}

export function useBreadcrumbContext(): BreadcrumbContext {
  return inject(BREADCRUMB_KEY, {
    size: computed<BreadcrumbSize>(() => "md"),
  });
}
