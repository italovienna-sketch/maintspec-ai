import type {
  ExtractionResponse,
  Language,
  MaintenanceSpec,
  SampleManualInfo,
  TelemetryEndpointResponse,
} from "./types";

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") return data.detail;
  } catch {
    // ignore JSON error
  }
  return `HTTP ${res.status} ${res.statusText}`;
}

export async function fetchSamples(): Promise<SampleManualInfo[]> {
  const res = await fetch("/api/samples");
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function fetchTelemetry(): Promise<TelemetryEndpointResponse> {
  const res = await fetch("/api/telemetry");
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function extractSample(manualId: string): Promise<ExtractionResponse> {
  const res = await fetch(`/api/extract/sample/${encodeURIComponent(manualId)}`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function extractUploadedPdf(file: File): Promise<ExtractionResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/api/extract", {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function exportWorkOrderPdf(params: {
  spec: MaintenanceSpec;
  lang: Language;
  checkedSteps: number[];
  technicianName: string;
  workOrderRef: string;
}): Promise<{ blob: Blob; filename: string }> {
  const res = await fetch("/api/export-pdf", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      spec: params.spec,
      lang: params.lang,
      checked_steps: params.checkedSteps,
      technician_name: params.technicianName,
      work_order_ref: params.workOrderRef,
    }),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  const disposition = res.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename="([^"]+)"/);
  const filename = match ? match[1] : `WorkOrder_${params.spec.document_id}_${params.lang}.pdf`;
  return { blob: await res.blob(), filename };
}
