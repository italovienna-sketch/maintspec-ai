import { Activity, CheckCircle2, Cpu, ShieldCheck } from "lucide-react";
import type { Copy } from "../i18n";
import type { EvalSummary, ExtractionTelemetry } from "../types";

interface TelemetryStripProps {
  t: Copy;
  telemetry: ExtractionTelemetry | null;
  evalSummary: EvalSummary | null;
  fallbackMode: string;
}

export function TelemetryStrip({ t, telemetry, evalSummary, fallbackMode }: TelemetryStripProps) {
  const activeMode = telemetry?.execution_mode ?? fallbackMode;
  const modeText =
    activeMode === "llm_gemini"
      ? t.modeGemini
      : activeMode === "llm_openai"
        ? t.modeOpenAI
        : t.modeDeterministic;

  const latencyDisplay = telemetry
    ? `${telemetry.total_ms.toFixed(0)} ms`
    : evalSummary
      ? `p50 ${evalSummary.metrics.latency_p50_ms.toFixed(0)} ms`
      : "—";

  const evalDisplay = evalSummary
    ? `${evalSummary.metrics.page_citation_faithfulness.toFixed(0)}% · ${evalSummary.passed ? "PASS" : "FAIL"}`
    : "—";

  const schemaOk = telemetry ? telemetry.schema_valid : true;

  return (
    <div className="grid grid-cols-2 border-b border-steel-300 bg-white dark:border-obsidian-line dark:bg-obsidian-card lg:grid-cols-5">
      <div className="flex items-center gap-2.5 border-b border-r border-steel-200 px-4 py-2.5 dark:border-obsidian-line lg:border-b-0">
        <Cpu className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-500" />
        <div className="min-w-0">
          <div className="font-mono text-[10px] font-semibold uppercase tracking-widest text-steel-500 dark:text-slate-400">
            {t.modeLabel}
          </div>
          <div className="truncate font-mono text-xs font-semibold text-steel-900 dark:text-slate-100">
            {modeText}
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2.5 border-b border-steel-200 px-4 py-2.5 dark:border-obsidian-line lg:border-b-0 lg:border-r">
        <Activity className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-500" />
        <div className="min-w-0">
          <div className="font-mono text-[10px] font-semibold uppercase tracking-widest text-steel-500 dark:text-slate-400">
            {t.latencyLabel}
          </div>
          <div className="truncate font-mono text-xs font-semibold text-steel-900 dark:text-slate-100">
            {latencyDisplay}
            {telemetry ? (
              <span className="ml-1.5 font-normal text-steel-500 dark:text-slate-400">
                (p95 {telemetry.p95_ms.toFixed(0)}ms)
              </span>
            ) : null}
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2.5 border-r border-steel-200 px-4 py-2.5 dark:border-obsidian-line">
        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-500" />
        <div className="min-w-0">
          <div className="font-mono text-[10px] font-semibold uppercase tracking-widest text-steel-500 dark:text-slate-400">
            {t.schemaLabel}
          </div>
          <div className="truncate font-mono text-xs font-semibold text-emerald-600 dark:text-emerald-500">
            {schemaOk ? t.schemaValid : t.schemaInvalid}
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2.5 border-steel-200 px-4 py-2.5 dark:border-obsidian-line lg:border-r">
        <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-500" />
        <div className="min-w-0">
          <div className="font-mono text-[10px] font-semibold uppercase tracking-widest text-steel-500 dark:text-slate-400">
            {t.ciEvalLabel}
          </div>
          <div className="truncate font-mono text-xs font-semibold text-steel-900 dark:text-slate-100">
            {evalDisplay}
          </div>
        </div>
      </div>

      <div className="col-span-2 flex items-center justify-between gap-2 border-t border-steel-200 px-4 py-2.5 dark:border-obsidian-line lg:col-span-1 lg:border-t-0">
        <div className="min-w-0">
          <div className="font-mono text-[10px] font-semibold uppercase tracking-widest text-steel-500 dark:text-slate-400">
            {t.parserLabel}
          </div>
          <div className="truncate font-mono text-xs font-semibold text-steel-900 dark:text-slate-100">
            {telemetry?.parser_backend ?? evalSummary?.parser_backend ?? "docling/pdfplumber"}
          </div>
        </div>
        {telemetry ? (
          <span className="shrink-0 rounded border border-emerald-600/30 bg-emerald-50 px-2 py-0.5 font-mono text-[10px] font-semibold text-emerald-700 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-500">
            {telemetry.citation_count} cites
          </span>
        ) : null}
      </div>
    </div>
  );
}
