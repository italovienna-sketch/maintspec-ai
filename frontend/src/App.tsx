import {
  AlertTriangle,
  Check,
  CheckSquare,
  ClipboardCheck,
  Code2,
  Copy as CopyIcon,
  Download,
  FileDown,
  FileText,
  Moon,
  Package,
  Search,
  ShieldAlert,
  Square,
  Sun,
  Terminal,
  Upload,
  Wrench,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  exportWorkOrderPdf,
  extractSample,
  extractUploadedPdf,
  fetchSamples,
  fetchTelemetry,
} from "./api";
import { McpModal } from "./components/McpModal";
import { TelemetryStrip } from "./components/TelemetryStrip";
import { COPY } from "./i18n";
import type {
  CriticalityLevel,
  EvalSummary,
  ExtractionTelemetry,
  Language,
  MaintenanceSpec,
  SampleManualInfo,
} from "./types";

type TabKey = "loto" | "torque" | "bom" | "troubleshooting" | "json";

const MAX_CLIENT_BYTES = 8 * 1024 * 1024;

function formatNumber(n: number): string {
  return Number.isInteger(n) ? String(n) : n.toFixed(1);
}

function criticalityClasses(level: CriticalityLevel): string {
  switch (level) {
    case "CRITICAL":
      return "border-steel-900 bg-steel-900 text-white dark:border-emerald-500 dark:bg-emerald-500 dark:text-obsidian";
    case "HIGH":
      return "border-emerald-600/40 bg-emerald-50 text-emerald-700 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-500";
    case "MEDIUM":
      return "border-steel-300 bg-steel-100 text-steel-700 dark:border-obsidian-line dark:bg-obsidian dark:text-slate-200";
    default:
      return "border-steel-200 bg-white text-steel-600 dark:border-obsidian-line dark:bg-obsidian-card dark:text-slate-400";
  }
}

export default function App() {
  const [lang, setLang] = useState<Language>("en");
  const [dark, setDark] = useState(false);
  const [samples, setSamples] = useState<SampleManualInfo[]>([]);
  const [activeManualId, setActiveManualId] = useState<string | null>(null);
  const [spec, setSpec] = useState<MaintenanceSpec | null>(null);
  const [telemetry, setTelemetry] = useState<ExtractionTelemetry | null>(null);
  const [evalSummary, setEvalSummary] = useState<EvalSummary | null>(null);
  const [fallbackMode, setFallbackMode] = useState<string>("deterministic");
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("loto");
  const [checkedSteps, setCheckedSteps] = useState<number[]>([]);
  const [activeQuote, setActiveQuote] = useState<{ label: string; page: number; quote: string } | null>(null);
  const [query, setQuery] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const [jsonCopied, setJsonCopied] = useState(false);
  const [mcpOpen, setMcpOpen] = useState(false);
  const [technicianName, setTechnicianName] = useState("");
  const [workOrderRef, setWorkOrderRef] = useState("");
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const t = COPY[lang];

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  const loadSample = useCallback(async (manualId: string) => {
    setLoading(true);
    setError(null);
    setActiveQuote(null);
    try {
      const res = await extractSample(manualId);
      setActiveManualId(manualId);
      setSpec(res.spec);
      setTelemetry(res.telemetry);
      setCheckedSteps([]);
      setQuery("");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function bootstrap() {
      try {
        const [sampleList, tel] = await Promise.all([fetchSamples(), fetchTelemetry()]);
        if (cancelled) return;
        setSamples(sampleList);
        setFallbackMode(tel.execution_mode);
        setEvalSummary(tel.eval_summary);
        if (sampleList.length > 0) {
          await loadSample(sampleList[0].manual_id);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      }
    }
    bootstrap();
    return () => {
      cancelled = true;
    };
  }, [loadSample]);

  const handleFileUpload = async (file: File | undefined) => {
    if (!file) return;
    setError(null);
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError(t.uploadInvalidType);
      return;
    }
    if (file.size > MAX_CLIENT_BYTES) {
      setError(t.uploadTooLarge);
      return;
    }
    setLoading(true);
    setActiveManualId(null);
    setActiveQuote(null);
    try {
      const res = await extractUploadedPdf(file);
      setSpec(res.spec);
      setTelemetry(res.telemetry);
      setCheckedSteps([]);
      setQuery("");
      const tel = await fetchTelemetry();
      setEvalSummary(tel.eval_summary);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleExportPdf = async () => {
    if (!spec) return;
    setExporting(true);
    setError(null);
    try {
      const { blob, filename } = await exportWorkOrderPdf({
        spec,
        lang,
        checkedSteps,
        technicianName,
        workOrderRef,
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setExporting(false);
    }
  };

  const toggleStep = (stepNumber: number) => {
    setCheckedSteps((prev) =>
      prev.includes(stepNumber) ? prev.filter((n) => n !== stepNumber) : [...prev, stepNumber],
    );
  };

  const handleCopyJson = async () => {
    if (!spec) return;
    await navigator.clipboard.writeText(JSON.stringify(spec, null, 2));
    setJsonCopied(true);
    setTimeout(() => setJsonCopied(false), 1800);
  };

  const filteredTorque = useMemo(() => {
    if (!spec) return [];
    const q = query.trim().toLowerCase();
    if (!q) return spec.torque_specs;
    return spec.torque_specs.filter(
      (item) =>
        item.component.toLowerCase().includes(q) ||
        item.fastener.toLowerCase().includes(q) ||
        item.notes.toLowerCase().includes(q),
    );
  }, [spec, query]);

  const filteredIntervals = useMemo(() => {
    if (!spec) return [];
    const q = query.trim().toLowerCase();
    if (!q) return spec.maintenance_intervals;
    return spec.maintenance_intervals.filter(
      (item) =>
        item.component.toLowerCase().includes(q) ||
        item.task.toLowerCase().includes(q) ||
        item.priority.toLowerCase().includes(q),
    );
  }, [spec, query]);

  const lotoPct =
    spec && spec.loto_steps.length > 0
      ? Math.round((checkedSteps.length / spec.loto_steps.length) * 100)
      : 0;

  const tabs: { key: TabKey; label: string; count?: number; icon: typeof ShieldAlert }[] = [
    { key: "loto", label: t.tabLoto, count: spec?.loto_steps.length, icon: ShieldAlert },
    {
      key: "torque",
      label: t.tabTorque,
      count: spec ? spec.torque_specs.length + spec.maintenance_intervals.length : undefined,
      icon: Wrench,
    },
    { key: "bom", label: t.tabBom, count: spec?.spare_parts_bom.length, icon: Package },
    {
      key: "troubleshooting",
      label: t.tabTroubleshooting,
      count: spec?.troubleshooting_rules.length,
      icon: AlertTriangle,
    },
    { key: "json", label: t.tabJson, count: spec?.citations.length, icon: Code2 },
  ];

  return (
    <div className="min-h-screen bg-paper text-steel-900 drafting-grid transition-colors dark:bg-obsidian dark:text-slate-100">
      {/* Top Architectural Header */}
      <header className="sticky top-0 z-30 border-b-2 border-emerald-600 bg-white/95 backdrop-blur dark:border-emerald-500 dark:bg-obsidian-card/95">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center border border-emerald-600 bg-emerald-50 font-mono text-xs font-bold tracking-tighter text-emerald-700 dark:border-emerald-500 dark:bg-emerald-950/80 dark:text-emerald-500">
              MS
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h1 className="truncate font-mono text-base font-bold tracking-tight text-steel-900 dark:text-white sm:text-lg">
                  MaintSpec <span className="text-emerald-600 dark:text-emerald-500">AI</span>
                </h1>
                <span className="hidden rounded border border-steel-300 px-1.5 py-0.5 font-mono text-[10px] font-medium text-steel-600 dark:border-obsidian-line dark:text-slate-400 sm:inline">
                  v1.0
                </span>
              </div>
              <p className="truncate text-[11px] text-steel-600 dark:text-slate-400">
                {t.brandSubtitle}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setMcpOpen(true)}
              className="inline-flex items-center gap-1.5 border border-steel-300 bg-white px-2.5 py-1.5 font-mono text-xs font-medium text-steel-700 hover:border-emerald-600 hover:text-emerald-700 dark:border-obsidian-line dark:bg-obsidian dark:text-slate-200 dark:hover:border-emerald-500 dark:hover:text-emerald-500"
            >
              <Terminal className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-500" />
              {t.mcpButton}
            </button>

            <div className="inline-flex border border-steel-300 dark:border-obsidian-line" role="group" aria-label="Language switcher">
              <button
                type="button"
                onClick={() => setLang("en")}
                className={`px-2.5 py-1.5 font-mono text-xs font-semibold transition-colors ${
                  lang === "en"
                    ? "bg-emerald-600 text-white dark:bg-emerald-500 dark:text-obsidian"
                    : "bg-white text-steel-600 hover:text-steel-900 dark:bg-obsidian dark:text-slate-400 dark:hover:text-white"
                }`}
              >
                EN
              </button>
              <button
                type="button"
                onClick={() => setLang("pt-BR")}
                className={`border-l border-steel-300 px-2.5 py-1.5 font-mono text-xs font-semibold transition-colors dark:border-obsidian-line ${
                  lang === "pt-BR"
                    ? "bg-emerald-600 text-white dark:bg-emerald-500 dark:text-obsidian"
                    : "bg-white text-steel-600 hover:text-steel-900 dark:bg-obsidian dark:text-slate-400 dark:hover:text-white"
                }`}
              >
                PT-BR
              </button>
            </div>

            <button
              type="button"
              onClick={() => setDark((prev) => !prev)}
              className="inline-flex items-center gap-1.5 border border-steel-300 bg-white px-2.5 py-1.5 font-mono text-xs font-medium text-steel-700 hover:border-emerald-600 dark:border-obsidian-line dark:bg-obsidian dark:text-slate-200 dark:hover:border-emerald-500"
              aria-label="Toggle color theme"
            >
              {dark ? <Sun className="h-3.5 w-3.5 text-emerald-500" /> : <Moon className="h-3.5 w-3.5 text-steel-600" />}
              <span className="hidden sm:inline">{dark ? t.lightMode : t.darkMode}</span>
            </button>
          </div>
        </div>
      </header>

      {/* Live Telemetry Strip */}
      <div className="mx-auto max-w-[1440px]">
        <TelemetryStrip
          t={t}
          telemetry={telemetry}
          evalSummary={evalSummary}
          fallbackMode={fallbackMode}
        />
      </div>

      {/* Main Content Layout */}
      <main className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6">
        {error ? (
          <div
            role="alert"
            className="mb-5 flex items-start gap-2.5 border border-steel-900 border-l-4 border-l-steel-900 bg-white px-4 py-3 text-xs text-steel-900 dark:border-slate-500 dark:border-l-emerald-500 dark:bg-obsidian-card dark:text-slate-100"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <div className="min-w-0">
              <span className="font-mono font-semibold uppercase">{t.errorBannerPrefix}: </span>
              <span>{error}</span>
            </div>
          </div>
        ) : null}

        {telemetry?.warning ? (
          <div className="mb-5 border border-steel-300 border-l-4 border-l-emerald-600 bg-white px-4 py-2 font-mono text-[11px] text-steel-600 dark:border-obsidian-line dark:border-l-emerald-500 dark:bg-obsidian-card dark:text-slate-400">
            {telemetry.warning}
          </div>
        ) : null}

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left Rail: Sample Manuals + PDF Dropzone */}
          <aside className="space-y-5 lg:col-span-4 xl:col-span-3">
            <section className="border border-steel-300 bg-white dark:border-obsidian-line dark:bg-obsidian-card">
              <div className="border-b border-steel-200 px-4 py-3 dark:border-obsidian-line">
                <h2 className="font-mono text-xs font-bold uppercase tracking-wider text-steel-900 dark:text-white">
                  {t.sampleHeading}
                </h2>
                <p className="mt-0.5 text-[11px] text-steel-500 dark:text-slate-400">
                  {t.sampleSubheading}
                </p>
              </div>
              <div className="divide-y divide-steel-200 dark:divide-obsidian-line">
                {samples.map((sample) => {
                  const selected = activeManualId === sample.manual_id;
                  return (
                    <button
                      key={sample.manual_id}
                      type="button"
                      disabled={loading}
                      onClick={() => loadSample(sample.manual_id)}
                      className={`w-full border-l-4 px-4 py-3 text-left transition-colors ${
                        selected
                          ? "border-l-emerald-600 bg-emerald-50/70 dark:border-l-emerald-500 dark:bg-emerald-950/30"
                          : "border-l-transparent hover:bg-paper dark:hover:bg-obsidian/60"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[11px] font-bold text-emerald-700 dark:text-emerald-500">
                          {sample.document_id}
                        </span>
                        <span className="font-mono text-[10px] text-steel-500 dark:text-slate-400">
                          {sample.page_count} {t.pagesLabel}
                        </span>
                      </div>
                      <div className="mt-1 text-xs font-semibold leading-snug text-steel-900 dark:text-slate-100">
                        {sample.equipment_model}
                      </div>
                      <div className="mt-1 line-clamp-2 text-[11px] leading-snug text-steel-600 dark:text-slate-400">
                        {sample.title}
                      </div>
                    </button>
                  );
                })}
              </div>
            </section>

            {/* Drag and Drop Upload */}
            <section
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                handleFileUpload(e.dataTransfer.files?.[0]);
              }}
              className={`border border-dashed bg-white p-4 text-center transition-colors dark:bg-obsidian-card ${
                dragActive
                  ? "border-emerald-600 bg-emerald-50/60 dark:border-emerald-500 dark:bg-emerald-950/30"
                  : "border-steel-300 dark:border-obsidian-line"
              }`}
            >
              <Upload className="mx-auto h-5 w-5 text-emerald-600 dark:text-emerald-500" />
              <h3 className="mt-2 font-mono text-xs font-bold uppercase tracking-wider text-steel-900 dark:text-white">
                {t.uploadHeading}
              </h3>
              <p className="mt-1 text-[11px] leading-relaxed text-steel-600 dark:text-slate-400">
                {t.uploadHint}
              </p>
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                onChange={(e) => handleFileUpload(e.target.files?.[0])}
              />
              <button
                type="button"
                disabled={loading}
                onClick={() => fileInputRef.current?.click()}
                className="mt-3 w-full border border-steel-900 bg-steel-900 px-3 py-2 font-mono text-xs font-semibold text-white hover:border-emerald-600 hover:bg-emerald-600 disabled:opacity-60 dark:border-emerald-500 dark:bg-emerald-500 dark:text-obsidian dark:hover:bg-emerald-400"
              >
                {loading ? t.extracting : t.uploadButton}
              </button>
            </section>
          </aside>

          {/* Main Engineering Workbench */}
          <section className="min-w-0 space-y-5 lg:col-span-8 xl:col-span-9">
            {!spec ? (
              <div className="border border-steel-300 bg-white px-6 py-16 text-center dark:border-obsidian-line dark:bg-obsidian-card">
                <FileText className="mx-auto h-8 w-8 text-steel-400" />
                <p className="mt-3 text-sm text-steel-600 dark:text-slate-400">
                  {loading ? t.extracting : t.emptyState}
                </p>
              </div>
            ) : (
              <>
                {/* Spec Header & Export Controls */}
                <div className="border border-steel-300 bg-white dark:border-obsidian-line dark:bg-obsidian-card">
                  <div className="flex flex-col justify-between gap-4 border-b border-steel-200 p-4 dark:border-obsidian-line sm:flex-row sm:items-start sm:p-5">
                    <div className="min-w-0 space-y-2">
                      <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
                        <span className="border border-emerald-600/40 bg-emerald-50 px-2 py-0.5 font-bold text-emerald-700 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-500">
                          {spec.document_id}
                        </span>
                        <span className="text-steel-600 dark:text-slate-400">{spec.revision}</span>
                        <span className="text-steel-400">·</span>
                        <span className="text-steel-600 dark:text-slate-400">
                          {spec.page_count} {t.pagesLabel}
                        </span>
                      </div>
                      <h2 className="text-lg font-bold leading-tight text-steel-900 dark:text-white sm:text-xl">
                        {spec.title}
                      </h2>
                      <p className="max-w-3xl text-xs leading-relaxed text-steel-600 dark:text-slate-300">
                        {spec.summary}
                      </p>
                      {spec.applicable_standards.length > 0 ? (
                        <div className="flex flex-wrap items-center gap-1.5 pt-1">
                          <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-steel-500 dark:text-slate-400">
                            {t.standardsLabel}:
                          </span>
                          {spec.applicable_standards.map((std) => (
                            <span
                              key={std}
                              className="border border-steel-200 bg-paper px-1.5 py-0.5 font-mono text-[10px] font-medium text-steel-700 dark:border-obsidian-line dark:bg-obsidian dark:text-slate-300"
                            >
                              {std}
                            </span>
                          ))}
                        </div>
                      ) : null}
                    </div>

                    {activeManualId ? (
                      <a
                        href={`/api/samples/${encodeURIComponent(activeManualId)}/pdf`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex shrink-0 items-center justify-center gap-1.5 border border-steel-300 bg-white px-3 py-1.5 font-mono text-xs font-medium text-steel-700 hover:border-emerald-600 hover:text-emerald-700 dark:border-obsidian-line dark:bg-obsidian dark:text-slate-200 dark:hover:border-emerald-500 dark:hover:text-emerald-500"
                      >
                        <Download className="h-3.5 w-3.5" />
                        {t.downloadSource}
                      </a>
                    ) : null}
                  </div>

                  {/* Work Order Export Bar */}
                  <div className="flex flex-col gap-2.5 bg-paper px-4 py-3 dark:bg-obsidian/70 sm:flex-row sm:items-center sm:px-5">
                    <input
                      type="text"
                      value={technicianName}
                      onChange={(e) => setTechnicianName(e.target.value)}
                      placeholder={t.techNamePlaceholder}
                      className="min-w-0 flex-1 border border-steel-300 bg-white px-3 py-1.5 font-mono text-xs text-steel-900 placeholder:text-steel-400 focus:border-emerald-600 focus:outline-none dark:border-obsidian-line dark:bg-obsidian-card dark:text-slate-100 dark:focus:border-emerald-500"
                    />
                    <input
                      type="text"
                      value={workOrderRef}
                      onChange={(e) => setWorkOrderRef(e.target.value)}
                      placeholder={t.woRefPlaceholder}
                      className="min-w-0 border border-steel-300 bg-white px-3 py-1.5 font-mono text-xs text-steel-900 placeholder:text-steel-400 focus:border-emerald-600 focus:outline-none dark:border-obsidian-line dark:bg-obsidian-card dark:text-slate-100 dark:focus:border-emerald-500 sm:w-44"
                    />
                    <button
                      type="button"
                      disabled={exporting}
                      onClick={handleExportPdf}
                      className="inline-flex shrink-0 items-center justify-center gap-2 border border-emerald-600 bg-emerald-600 px-4 py-1.5 font-mono text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60 dark:border-emerald-500 dark:bg-emerald-500 dark:text-obsidian dark:hover:bg-emerald-400"
                    >
                      <FileDown className="h-3.5 w-3.5" />
                      {exporting ? t.exportingPdf : t.exportPdf}
                    </button>
                  </div>
                </div>

                {/* Active Citation Popover Bar */}
                {activeQuote ? (
                  <div className="flex items-start justify-between gap-3 border border-emerald-600/40 bg-emerald-50/80 px-4 py-2.5 text-xs dark:border-emerald-500/40 dark:bg-emerald-950/40">
                    <div className="min-w-0">
                      <span className="font-mono font-bold text-emerald-700 dark:text-emerald-500">
                        {t.pageRef} {activeQuote.page} · {activeQuote.label}:
                      </span>{" "}
                      <span className="font-mono text-[11px] text-steel-800 dark:text-slate-200">
                        “{activeQuote.quote}”
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setActiveQuote(null)}
                      className="shrink-0 font-mono text-[11px] font-semibold text-emerald-700 hover:underline dark:text-emerald-500"
                    >
                      ×
                    </button>
                  </div>
                ) : null}

                {/* Tabs + Panel */}
                <div className="border border-steel-300 bg-white dark:border-obsidian-line dark:bg-obsidian-card">
                  <div
                    className="flex overflow-x-auto border-b border-steel-200 bg-paper dark:border-obsidian-line dark:bg-obsidian/60 sm:flex-wrap sm:overflow-x-visible"
                    role="tablist"
                  >
                    {tabs.map((tab) => {
                      const Icon = tab.icon;
                      const isActive = activeTab === tab.key;
                      return (
                        <button
                          key={tab.key}
                          type="button"
                          role="tab"
                          aria-selected={isActive}
                          onClick={() => setActiveTab(tab.key)}
                          className={`inline-flex shrink-0 items-center gap-1.5 border-b-2 px-3 py-2.5 font-mono text-[11px] font-semibold transition-colors ${
                            isActive
                              ? "border-emerald-600 bg-white text-emerald-700 dark:border-emerald-500 dark:bg-obsidian-card dark:text-emerald-500"
                              : "border-transparent text-steel-600 hover:text-steel-900 dark:text-slate-400 dark:hover:text-slate-100"
                          }`}
                        >
                          <Icon className="h-3.5 w-3.5 shrink-0" />
                          <span>{tab.label}</span>
                          {tab.count !== undefined ? (
                            <span className="rounded bg-steel-200 px-1.5 py-0.5 text-[10px] text-steel-700 dark:bg-obsidian dark:text-slate-300">
                              {tab.count}
                            </span>
                          ) : null}
                        </button>
                      );
                    })}
                  </div>

                  {/* TAB: NR-12 / LOTO */}
                  <div role="tabpanel">
                  {activeTab === "loto" ? (
                    <div className="p-4 sm:p-5">
                      <div className="mb-4 flex flex-col gap-3 border border-steel-200 bg-paper p-3 dark:border-obsidian-line dark:bg-obsidian sm:flex-row sm:items-center sm:justify-between">
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between font-mono text-[11px]">
                            <span className="font-semibold uppercase tracking-wider text-steel-700 dark:text-slate-200">
                              {t.lotoProgress}
                            </span>
                            <span className="font-bold text-emerald-700 dark:text-emerald-500">
                              {checkedSteps.length}/{spec.loto_steps.length} ({lotoPct}%)
                            </span>
                          </div>
                          <div className="mt-1.5 h-2 w-full bg-steel-200 dark:bg-obsidian-line">
                            <div
                              className="h-full bg-emerald-600 transition-all dark:bg-emerald-500"
                              style={{ width: `${lotoPct}%` }}
                            />
                          </div>
                        </div>
                        <div className="flex shrink-0 items-center gap-2">
                          <button
                            type="button"
                            onClick={() => setCheckedSteps(spec.loto_steps.map((s) => s.step_number))}
                            className="inline-flex items-center gap-1 border border-emerald-600/40 bg-emerald-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-500"
                          >
                            <ClipboardCheck className="h-3 w-3" />
                            {t.checkAll}
                          </button>
                          <button
                            type="button"
                            onClick={() => setCheckedSteps([])}
                            className="border border-steel-300 bg-white px-2.5 py-1 font-mono text-[11px] text-steel-600 hover:text-steel-900 dark:border-obsidian-line dark:bg-obsidian-card dark:text-slate-400 dark:hover:text-white"
                          >
                            {t.resetChecklist}
                          </button>
                        </div>
                      </div>

                      <div className="divide-y divide-steel-200 border border-steel-200 dark:divide-obsidian-line dark:border-obsidian-line">
                        {spec.loto_steps.map((step) => {
                          const isChecked = checkedSteps.includes(step.step_number);
                          return (
                            <div
                              key={step.step_number}
                              className={`flex flex-col gap-2 p-3.5 transition-colors sm:flex-row sm:items-start sm:justify-between ${
                                isChecked ? "bg-emerald-50/40 dark:bg-emerald-950/20" : "bg-white dark:bg-obsidian-card"
                              }`}
                            >
                              <button
                                type="button"
                                onClick={() => toggleStep(step.step_number)}
                                className="flex min-w-0 flex-1 items-start gap-3 text-left"
                              >
                                {isChecked ? (
                                  <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-500" />
                                ) : (
                                  <Square className="mt-0.5 h-4 w-4 shrink-0 text-steel-400" />
                                )}
                                <div className="min-w-0 space-y-1">
                                  <div className="flex flex-wrap items-center gap-2">
                                    <span className="font-mono text-[11px] font-bold text-steel-900 dark:text-white">
                                      STEP {step.step_number}
                                    </span>
                                    <span className="border border-steel-200 bg-paper px-1.5 py-0.5 font-mono text-[10px] text-steel-600 dark:border-obsidian-line dark:bg-obsidian dark:text-slate-300">
                                      {step.energy_source}
                                    </span>
                                  </div>
                                  <p
                                    className={`text-xs leading-relaxed ${
                                      isChecked
                                        ? "text-steel-500 line-through dark:text-slate-500"
                                        : "text-steel-900 dark:text-slate-100"
                                    }`}
                                  >
                                    {step.action}
                                  </p>
                                  <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-steel-600 dark:text-slate-400">
                                    <span>
                                      <strong className="font-mono text-[10px] uppercase">{t.lotoPpe}:</strong>{" "}
                                      {step.required_ppe}
                                    </span>
                                    <span>
                                      <strong className="font-mono text-[10px] uppercase">{t.lotoVerify}:</strong>{" "}
                                      {step.verification_method}
                                    </span>
                                  </div>
                                </div>
                              </button>
                              <button
                                type="button"
                                onClick={() =>
                                  setActiveQuote({
                                    label: `LOTO Step ${step.step_number}`,
                                    page: step.source_page,
                                    quote: step.source_quote,
                                  })
                                }
                                className="shrink-0 self-start border border-steel-300 bg-paper px-2 py-0.5 font-mono text-[10px] font-semibold text-steel-700 hover:border-emerald-600 hover:text-emerald-700 dark:border-obsidian-line dark:bg-obsidian dark:text-slate-300 dark:hover:border-emerald-500 dark:hover:text-emerald-500"
                              >
                                {t.pageRef}.{step.source_page}
                              </button>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  ) : null}

                  {/* TAB: Torque & Intervals */}
                  {activeTab === "torque" ? (
                    <div className="space-y-6 p-4 sm:p-5">
                      <div className="relative">
                        <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-steel-400" />
                        <input
                          type="text"
                          value={query}
                          onChange={(e) => setQuery(e.target.value)}
                          placeholder={t.searchPlaceholder}
                          className="w-full border border-steel-300 bg-paper py-2 pl-9 pr-3 font-mono text-xs text-steel-900 placeholder:text-steel-400 focus:border-emerald-600 focus:outline-none dark:border-obsidian-line dark:bg-obsidian dark:text-slate-100 dark:focus:border-emerald-500"
                        />
                      </div>

                      <div>
                        <h3 className="mb-2 font-mono text-xs font-bold uppercase tracking-wider text-steel-900 dark:text-white">
                          {t.torqueSectionTitle}
                        </h3>
                        <div className="overflow-x-auto border border-steel-200 dark:border-obsidian-line">
                          <table className="w-full min-w-[560px] border-collapse text-left text-xs">
                            <thead className="border-b border-emerald-600 bg-steel-900 font-mono text-[11px] text-white dark:border-emerald-500 dark:bg-obsidian">
                              <tr>
                                <th className="px-3 py-2">{t.component}</th>
                                <th className="px-3 py-2">{t.fastener}</th>
                                <th className="px-3 py-2">{t.torque}</th>
                                <th className="px-3 py-2">{t.notes}</th>
                                <th className="px-3 py-2 text-right">{t.pageRef}</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-steel-200 dark:divide-obsidian-line">
                              {filteredTorque.length === 0 ? (
                                <tr>
                                  <td colSpan={5} className="px-3 py-6 text-center text-steel-500 dark:text-slate-400">
                                    {t.noMatches}
                                  </td>
                                </tr>
                              ) : (
                                filteredTorque.map((item, idx) => (
                                  <tr key={`${item.component}-${idx}`} className="hover:bg-paper dark:hover:bg-obsidian/50">
                                    <td className="px-3 py-2.5 font-semibold">{item.component}</td>
                                    <td className="px-3 py-2.5 font-mono text-[11px] text-steel-600 dark:text-slate-300">
                                      {item.fastener}
                                    </td>
                                    <td className="px-3 py-2.5 font-mono font-bold text-emerald-700 dark:text-emerald-500">
                                      {formatNumber(item.torque_value)} {item.unit}
                                    </td>
                                    <td className="px-3 py-2.5 text-steel-600 dark:text-slate-400">{item.notes || "—"}</td>
                                    <td className="px-3 py-2.5 text-right">
                                      <button
                                        type="button"
                                        onClick={() =>
                                          setActiveQuote({
                                            label: item.component,
                                            page: item.source_page,
                                            quote: item.source_quote,
                                          })
                                        }
                                        className="border border-steel-300 bg-paper px-1.5 py-0.5 font-mono text-[10px] font-semibold hover:border-emerald-600 dark:border-obsidian-line dark:bg-obsidian"
                                      >
                                        p.{item.source_page}
                                      </button>
                                    </td>
                                  </tr>
                                ))
                              )}
                            </tbody>
                          </table>
                        </div>
                      </div>

                      <div>
                        <h3 className="mb-2 font-mono text-xs font-bold uppercase tracking-wider text-steel-900 dark:text-white">
                          {t.intervalSectionTitle}
                        </h3>
                        <div className="overflow-x-auto border border-steel-200 dark:border-obsidian-line">
                          <table className="w-full min-w-[560px] border-collapse text-left text-xs">
                            <thead className="border-b border-emerald-600 bg-steel-900 font-mono text-[11px] text-white dark:border-emerald-500 dark:bg-obsidian">
                              <tr>
                                <th className="px-3 py-2">{t.task}</th>
                                <th className="px-3 py-2">{t.component}</th>
                                <th className="px-3 py-2">{t.interval}</th>
                                <th className="px-3 py-2">{t.priority}</th>
                                <th className="px-3 py-2 text-right">{t.pageRef}</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-steel-200 dark:divide-obsidian-line">
                              {filteredIntervals.length === 0 ? (
                                <tr>
                                  <td colSpan={5} className="px-3 py-6 text-center text-steel-500 dark:text-slate-400">
                                    {t.noMatches}
                                  </td>
                                </tr>
                              ) : (
                                filteredIntervals.map((item, idx) => (
                                  <tr key={`${item.component}-${idx}`} className="hover:bg-paper dark:hover:bg-obsidian/50">
                                    <td className="px-3 py-2.5">{item.task}</td>
                                    <td className="px-3 py-2.5 font-semibold">{item.component}</td>
                                    <td className="px-3 py-2.5 font-mono font-bold text-emerald-700 dark:text-emerald-500">
                                      {formatNumber(item.interval_value)} {item.interval_unit}
                                    </td>
                                    <td className="px-3 py-2.5">
                                      <span className={`inline-block border px-1.5 py-0.5 font-mono text-[10px] font-bold ${criticalityClasses(item.priority)}`}>
                                        {item.priority}
                                      </span>
                                    </td>
                                    <td className="px-3 py-2.5 text-right">
                                      <button
                                        type="button"
                                        onClick={() =>
                                          setActiveQuote({
                                            label: item.component,
                                            page: item.source_page,
                                            quote: item.source_quote,
                                          })
                                        }
                                        className="border border-steel-300 bg-paper px-1.5 py-0.5 font-mono text-[10px] font-semibold hover:border-emerald-600 dark:border-obsidian-line dark:bg-obsidian"
                                      >
                                        p.{item.source_page}
                                      </button>
                                    </td>
                                  </tr>
                                ))
                              )}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    </div>
                  ) : null}

                  {/* TAB: Spare Parts BOM */}
                  {activeTab === "bom" ? (
                    <div className="p-4 sm:p-5">
                      <div className="overflow-x-auto border border-steel-200 dark:border-obsidian-line">
                        <table className="w-full min-w-[540px] border-collapse text-left text-xs">
                          <thead className="border-b border-emerald-600 bg-steel-900 font-mono text-[11px] text-white dark:border-emerald-500 dark:bg-obsidian">
                            <tr>
                              <th className="px-3 py-2">{t.sku}</th>
                              <th className="px-3 py-2">{t.description}</th>
                              <th className="px-3 py-2">{t.qty}</th>
                              <th className="px-3 py-2">{t.criticality}</th>
                              <th className="px-3 py-2 text-right">{t.pageRef}</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-steel-200 dark:divide-obsidian-line">
                            {spec.spare_parts_bom.map((part) => (
                              <tr key={part.part_code} className="hover:bg-paper dark:hover:bg-obsidian/50">
                                <td className="px-3 py-2.5 font-mono font-bold text-steel-900 dark:text-white">
                                  {part.part_code}
                                </td>
                                <td className="px-3 py-2.5 text-steel-700 dark:text-slate-200">
                                  {part.description}
                                </td>
                                <td className="px-3 py-2.5 font-mono font-semibold">
                                  {part.quantity} {part.unit}
                                </td>
                                <td className="px-3 py-2.5">
                                  <span className={`inline-block border px-1.5 py-0.5 font-mono text-[10px] font-bold ${criticalityClasses(part.criticality)}`}>
                                    {part.criticality}
                                  </span>
                                </td>
                                <td className="px-3 py-2.5 text-right">
                                  <button
                                    type="button"
                                    onClick={() =>
                                      setActiveQuote({
                                        label: part.part_code,
                                        page: part.source_page,
                                        quote: part.source_quote,
                                      })
                                    }
                                    className="border border-steel-300 bg-paper px-1.5 py-0.5 font-mono text-[10px] font-semibold hover:border-emerald-600 dark:border-obsidian-line dark:bg-obsidian"
                                  >
                                    p.{part.source_page}
                                  </button>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  ) : null}

                  {/* TAB: Troubleshooting */}
                  {activeTab === "troubleshooting" ? (
                    <div className="p-4 sm:p-5">
                      <div className="overflow-x-auto border border-steel-200 dark:border-obsidian-line">
                        <table className="w-full min-w-[600px] border-collapse text-left text-xs">
                          <thead className="border-b border-emerald-600 bg-steel-900 font-mono text-[11px] text-white dark:border-emerald-500 dark:bg-obsidian">
                            <tr>
                              <th className="px-3 py-2">{t.faultCode}</th>
                              <th className="px-3 py-2">{t.symptom}</th>
                              <th className="px-3 py-2">{t.probableCause}</th>
                              <th className="px-3 py-2">{t.correctiveAction}</th>
                              <th className="px-3 py-2 text-right">{t.pageRef}</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-steel-200 dark:divide-obsidian-line">
                            {spec.troubleshooting_rules.map((rule) => (
                              <tr key={rule.fault_code} className="hover:bg-paper dark:hover:bg-obsidian/50">
                                <td className="px-3 py-2.5 font-mono font-bold text-emerald-700 dark:text-emerald-500">
                                  {rule.fault_code}
                                </td>
                                <td className="px-3 py-2.5">{rule.symptom}</td>
                                <td className="px-3 py-2.5 text-steel-600 dark:text-slate-300">{rule.probable_cause}</td>
                                <td className="px-3 py-2.5 text-steel-800 dark:text-slate-200">{rule.corrective_action}</td>
                                <td className="px-3 py-2.5 text-right">
                                  <button
                                    type="button"
                                    onClick={() =>
                                      setActiveQuote({
                                        label: rule.fault_code,
                                        page: rule.source_page,
                                        quote: rule.source_quote,
                                      })
                                    }
                                    className="border border-steel-300 bg-paper px-1.5 py-0.5 font-mono text-[10px] font-semibold hover:border-emerald-600 dark:border-obsidian-line dark:bg-obsidian"
                                  >
                                    p.{rule.source_page}
                                  </button>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  ) : null}

                  {/* TAB: JSON & Citation Provenance */}
                  {activeTab === "json" ? (
                    <div className="space-y-5 p-4 sm:p-5">
                      <div>
                        <div className="mb-2 flex items-center justify-between">
                          <span className="font-mono text-xs font-bold uppercase tracking-wider text-steel-900 dark:text-white">
                            Validated MaintenanceSpec (Pydantic v2)
                          </span>
                          <button
                            type="button"
                            onClick={handleCopyJson}
                            className="inline-flex items-center gap-1.5 border border-steel-300 bg-white px-2.5 py-1 font-mono text-[11px] font-semibold text-steel-700 hover:border-emerald-600 hover:text-emerald-700 dark:border-obsidian-line dark:bg-obsidian dark:text-slate-200 dark:hover:border-emerald-500 dark:hover:text-emerald-500"
                          >
                            {jsonCopied ? <Check className="h-3 w-3" /> : <CopyIcon className="h-3 w-3" />}
                            {jsonCopied ? t.copied : t.copyJson}
                          </button>
                        </div>
                        <pre className="max-h-80 overflow-auto border border-steel-200 bg-paper p-3 font-mono text-[11px] leading-relaxed text-steel-900 dark:border-obsidian-line dark:bg-obsidian dark:text-emerald-500">
                          {JSON.stringify(spec, null, 2)}
                        </pre>
                      </div>

                      <div>
                        <h3 className="mb-2 font-mono text-xs font-bold uppercase tracking-wider text-steel-900 dark:text-white">
                          {t.citationsTitle} ({spec.citations.length})
                        </h3>
                        <div className="max-h-72 overflow-auto border border-steel-200 dark:border-obsidian-line">
                          <table className="w-full min-w-[500px] border-collapse text-left text-[11px]">
                            <thead className="sticky top-0 border-b border-emerald-600 bg-steel-900 font-mono text-white dark:border-emerald-500 dark:bg-obsidian">
                              <tr>
                                <th className="px-3 py-1.5">Group</th>
                                <th className="px-3 py-1.5">Item</th>
                                <th className="px-3 py-1.5">{t.pageRef}</th>
                                <th className="px-3 py-1.5">Verbatim Quote</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-steel-200 dark:divide-obsidian-line">
                              {spec.citations.map((cit, idx) => (
                                <tr key={`${cit.field_group}-${cit.item_label}-${idx}`}>
                                  <td className="px-3 py-1.5 font-mono text-steel-500 dark:text-slate-400">
                                    {cit.field_group}
                                  </td>
                                  <td className="px-3 py-1.5 font-mono font-semibold">{cit.item_label}</td>
                                  <td className="px-3 py-1.5 font-mono font-bold text-emerald-700 dark:text-emerald-500">
                                    p.{cit.source_page}
                                  </td>
                                  <td className="px-3 py-1.5 font-mono text-steel-700 dark:text-slate-300">
                                    “{cit.source_quote}”
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    </div>
                  ) : null}
                  </div>
                </div>
              </>
            )}
          </section>
        </div>
      </main>

      <footer className="mt-10 border-t border-steel-200 bg-white/80 py-4 dark:border-obsidian-line dark:bg-obsidian-card/80">
        <div className="mx-auto max-w-[1440px] px-4 text-center font-mono text-[11px] text-steel-500 dark:text-slate-400 sm:px-6">
          {t.footerLine}
        </div>
      </footer>

      <McpModal open={mcpOpen} onClose={() => setMcpOpen(false)} t={t} />
    </div>
  );
}
