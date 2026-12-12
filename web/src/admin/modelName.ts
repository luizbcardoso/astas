import type { ReportRun } from "@/admin/api";

const METHODS: Record<string, string> = { bertopic: "BERTopic", nmf: "NMF", lda: "LDA" };
export const modelParts = (run: ReportRun) => ({ id: run.id, method: METHODS[run.params.method] ?? run.params.method ?? "—", n: run.params.setting ?? run.topics });
