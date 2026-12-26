import { Check, Copy as CopyIcon, Lock, Terminal, X } from "lucide-react";
import { useState } from "react";
import type { Copy } from "../i18n";

interface McpModalProps {
  open: boolean;
  onClose: () => void;
  t: Copy;
}

const MCP_TOOLS = [
  { name: "list_sample_manuals()", desc: "Enumerate seeded synthetic industrial PDF manuals." },
  { name: "parse_and_extract_manual(manual_id_or_path)", desc: "Extract full validated MaintenanceSpec JSON + telemetry." },
  { name: "get_loto_safety_checklist(manual_id)", desc: "Retrieve mandatory NR-12 / LOTO steps with page citations." },
  { name: "get_spare_parts_bom(manual_id)", desc: "Return SKU codes, quantities, and criticality classifications." },
  { name: "query_torque_and_intervals(manual_id, component_query)", desc: "Filter torque specs and PM intervals by component." },
];

export function McpModal({ open, onClose, t }: McpModalProps) {
  const [copied, setCopied] = useState(false);
  if (!open) return null;

  const mcpUrl = `${window.location.origin}/mcp`;
  const configSnippet = JSON.stringify(
    {
      mcpServers: {
        "maintspec-ai": {
          url: mcpUrl,
          transport: "streamable-http",
        },
      },
    },
    null,
    2,
  );

  const handleCopy = async () => {
    await navigator.clipboard.writeText(configSnippet);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-obsidian/70 p-4 backdrop-blur-[2px]"
      role="dialog"
      aria-modal="true"
      aria-labelledby="mcp-modal-title"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl border border-steel-300 bg-white shadow-xl dark:border-obsidian-line dark:bg-obsidian-card"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between border-b border-steel-200 px-5 py-4 dark:border-obsidian-line">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Terminal className="h-4 w-4 text-emerald-600 dark:text-emerald-500" />
              <h2 id="mcp-modal-title" className="font-mono text-sm font-semibold text-steel-900 dark:text-slate-100">
                {t.mcpModalTitle}
              </h2>
              <span className="inline-flex items-center gap-1 rounded border border-emerald-600/30 bg-emerald-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-700 dark:border-emerald-500/40 dark:bg-emerald-950/60 dark:text-emerald-500">
                <Lock className="h-2.5 w-2.5" />
                {t.mcpReadOnlyBadge}
              </span>
            </div>
            <p className="text-xs text-steel-600 dark:text-slate-400">{t.mcpModalDesc}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded border border-steel-200 p-1 text-steel-600 hover:border-steel-400 hover:text-steel-900 dark:border-obsidian-line dark:text-slate-400 dark:hover:text-white"
            aria-label={t.close}
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-4 p-5">
          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-steel-500 dark:text-slate-400">
                mcp_config.json
              </span>
              <button
                type="button"
                onClick={handleCopy}
                className="inline-flex items-center gap-1.5 rounded border border-steel-300 px-2.5 py-1 font-mono text-[11px] font-medium text-steel-700 hover:border-emerald-600 hover:text-emerald-700 dark:border-obsidian-line dark:text-slate-200 dark:hover:border-emerald-500 dark:hover:text-emerald-500"
              >
                {copied ? <Check className="h-3 w-3" /> : <CopyIcon className="h-3 w-3" />}
                {copied ? t.copied : t.copyJson}
              </button>
            </div>
            <pre className="overflow-x-auto border border-steel-200 bg-paper p-3 font-mono text-xs text-steel-900 dark:border-obsidian-line dark:bg-obsidian dark:text-emerald-500">
              {configSnippet}
            </pre>
          </div>

          <div>
            <h3 className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-wider text-steel-500 dark:text-slate-400">
              {t.mcpToolsTitle}
            </h3>
            <ul className="divide-y divide-steel-200 border border-steel-200 dark:divide-obsidian-line dark:border-obsidian-line">
              {MCP_TOOLS.map((tool) => (
                <li key={tool.name} className="px-3 py-2">
                  <div className="font-mono text-xs font-semibold text-steel-900 dark:text-slate-100">
                    {tool.name}
                  </div>
                  <div className="text-[11px] text-steel-600 dark:text-slate-400">{tool.desc}</div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
