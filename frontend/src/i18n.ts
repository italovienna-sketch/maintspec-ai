import type { Language } from "./types";

export interface Copy {
  brandSubtitle: string;
  modeLabel: string;
  modeDeterministic: string;
  modeGemini: string;
  modeOpenAI: string;
  latencyLabel: string;
  schemaLabel: string;
  schemaValid: string;
  schemaInvalid: string;
  ciEvalLabel: string;
  parserLabel: string;
  darkMode: string;
  lightMode: string;
  mcpButton: string;
  sampleHeading: string;
  sampleSubheading: string;
  uploadHeading: string;
  uploadHint: string;
  uploadButton: string;
  uploadTooLarge: string;
  uploadInvalidType: string;
  extracting: string;
  exportPdf: string;
  exportingPdf: string;
  downloadSource: string;
  tabLoto: string;
  tabTorque: string;
  tabBom: string;
  tabTroubleshooting: string;
  tabJson: string;
  lotoProgress: string;
  lotoAction: string;
  lotoEnergy: string;
  lotoPpe: string;
  lotoVerify: string;
  pageRef: string;
  torqueSectionTitle: string;
  intervalSectionTitle: string;
  searchPlaceholder: string;
  component: string;
  fastener: string;
  torque: string;
  notes: string;
  task: string;
  interval: string;
  priority: string;
  sku: string;
  description: string;
  qty: string;
  criticality: string;
  faultCode: string;
  symptom: string;
  probableCause: string;
  correctiveAction: string;
  copyJson: string;
  copied: string;
  citationsTitle: string;
  noMatches: string;
  emptyState: string;
  mcpModalTitle: string;
  mcpModalDesc: string;
  mcpReadOnlyBadge: string;
  mcpToolsTitle: string;
  close: string;
  techNamePlaceholder: string;
  woRefPlaceholder: string;
  pagesLabel: string;
  standardsLabel: string;
  resetChecklist: string;
  checkAll: string;
  errorBannerPrefix: string;
  footerLine: string;
}

export const COPY: Record<Language, Copy> = {
  en: {
    brandSubtitle: "Industrial Technical Manual & SOP Document AI Engine",
    modeLabel: "MODE",
    modeDeterministic: "Deterministic",
    modeGemini: "LLM · Gemini",
    modeOpenAI: "LLM · OpenAI",
    latencyLabel: "LATENCY",
    schemaLabel: "SCHEMA",
    schemaValid: "Pydantic v2 PASS",
    schemaInvalid: "INVALID",
    ciEvalLabel: "CI EVAL GATE",
    parserLabel: "PARSER",
    darkMode: "Obsidian",
    lightMode: "Drafting",
    mcpButton: "MCP /mcp",
    sampleHeading: "Synthetic Seed Manuals",
    sampleSubheading: "1-click extraction · zero NDA data",
    uploadHeading: "Upload Technical PDF",
    uploadHint: "Drag & drop or browse (.pdf, max 8 MB, magic-byte validated)",
    uploadButton: "Select PDF",
    uploadTooLarge: "File exceeds 8 MB maximum upload limit.",
    uploadInvalidType: "Only valid .pdf technical manuals are accepted.",
    extracting: "Parsing & validating...",
    exportPdf: "Export Work Order PDF",
    exportingPdf: "Generating PDF...",
    downloadSource: "Source PDF",
    tabLoto: "NR-12 / LOTO",
    tabTorque: "Torque & Intervals",
    tabBom: "Spare Parts BOM",
    tabTroubleshooting: "Troubleshooting",
    tabJson: "JSON & Provenance",
    lotoProgress: "Zero-Energy Verification",
    lotoAction: "Mandatory Action",
    lotoEnergy: "Energy Source",
    lotoPpe: "Required PPE",
    lotoVerify: "Verification",
    pageRef: "Pg",
    torqueSectionTitle: "Fastener Torque Specifications",
    intervalSectionTitle: "Preventive Maintenance Intervals",
    searchPlaceholder: "Filter by component, fastener, or task...",
    component: "Component",
    fastener: "Fastener",
    torque: "Torque",
    notes: "Notes",
    task: "Maintenance Task",
    interval: "Interval",
    priority: "Priority",
    sku: "SKU Code",
    description: "Description",
    qty: "Qty",
    criticality: "Criticality",
    faultCode: "Fault Code",
    symptom: "Symptom",
    probableCause: "Probable Cause",
    correctiveAction: "Corrective Action",
    copyJson: "Copy JSON",
    copied: "Copied",
    citationsTitle: "Page-Level Citation Provenance",
    noMatches: "No engineering records match the current filter.",
    emptyState: "Select a sample manual or upload a PDF to inspect structured engineering output.",
    mcpModalTitle: "FastMCP Streamable HTTP Server",
    mcpModalDesc: "Connect Antigravity, Claude Desktop, or Cursor directly to the read-only industrial engineering toolset exposed at /mcp.",
    mcpReadOnlyBadge: "READ-ONLY GUARDRAIL",
    mcpToolsTitle: "Exposed MCP Tools (5)",
    close: "Close",
    techNamePlaceholder: "Technician name (optional)",
    woRefPlaceholder: "WO ref (optional)",
    pagesLabel: "pages",
    standardsLabel: "STANDARDS",
    resetChecklist: "Clear",
    checkAll: "Verify All",
    errorBannerPrefix: "Extraction Error",
    footerLine: "MaintSpec AI · 100% CPU Cloud-Native · Docling Singleton + Instructor Pydantic v2 + FastMCP",
  },
  "pt-BR": {
    brandSubtitle: "Motor de IA Documental para Manuais Técnicos e POPs Industriais",
    modeLabel: "MODO",
    modeDeterministic: "Determinístico",
    modeGemini: "LLM · Gemini",
    modeOpenAI: "LLM · OpenAI",
    latencyLabel: "LATÊNCIA",
    schemaLabel: "ESQUEMA",
    schemaValid: "Pydantic v2 OK",
    schemaInvalid: "INVÁLIDO",
    ciEvalLabel: "EVAL CI GATE",
    parserLabel: "PARSER",
    darkMode: "Obsidiana",
    lightMode: "Prancheta",
    mcpButton: "MCP /mcp",
    sampleHeading: "Manuais Sintéticos de Exemplo",
    sampleSubheading: "Extração em 1 clique · sem dados NDA",
    uploadHeading: "Enviar PDF Técnico",
    uploadHint: "Arraste e solte ou selecione (.pdf, máx. 8 MB, validação de cabeçalho)",
    uploadButton: "Selecionar PDF",
    uploadTooLarge: "O arquivo excede o limite máximo de 8 MB.",
    uploadInvalidType: "Apenas manuais técnicos em formato .pdf são aceitos.",
    extracting: "Analisando e validando...",
    exportPdf: "Exportar Ordem de Serviço PDF",
    exportingPdf: "Gerando PDF...",
    downloadSource: "PDF Fonte",
    tabLoto: "NR-12 / LOTO",
    tabTorque: "Torques & Intervalos",
    tabBom: "Lista de Peças (BOM)",
    tabTroubleshooting: "Diagnóstico de Falhas",
    tabJson: "JSON & Proveniência",
    lotoProgress: "Verificação de Energia Zero",
    lotoAction: "Ação Obrigatória",
    lotoEnergy: "Fonte de Energia",
    lotoPpe: "EPI Exigido",
    lotoVerify: "Verificação",
    pageRef: "Pág",
    torqueSectionTitle: "Especificações de Torque de Fixadores",
    intervalSectionTitle: "Intervalos de Manutenção Preventiva",
    searchPlaceholder: "Filtrar por componente, fixador ou tarefa...",
    component: "Componente",
    fastener: "Fixador",
    torque: "Torque",
    notes: "Notas",
    task: "Tarefa de Manutenção",
    interval: "Intervalo",
    priority: "Prioridade",
    sku: "Código SKU",
    description: "Descrição",
    qty: "Qtd",
    criticality: "Criticidade",
    faultCode: "Código",
    symptom: "Sintoma",
    probableCause: "Causa Provável",
    correctiveAction: "Ação Corretiva",
    copyJson: "Copiar JSON",
    copied: "Copiado",
    citationsTitle: "Proveniência de Citações por Página",
    noMatches: "Nenhum registro de engenharia corresponde ao filtro atual.",
    emptyState: "Selecione um manual de exemplo ou envie um PDF para inspecionar a saída estruturada.",
    mcpModalTitle: "Servidor FastMCP Streamable HTTP",
    mcpModalDesc: "Conecte Antigravity, Claude Desktop ou Cursor diretamente às ferramentas somente leitura de engenharia industrial expostas em /mcp.",
    mcpReadOnlyBadge: "SOMENTE LEITURA",
    mcpToolsTitle: "Ferramentas MCP Expostas (5)",
    close: "Fechar",
    techNamePlaceholder: "Técnico responsável (opcional)",
    woRefPlaceholder: "Ref. OS (opcional)",
    pagesLabel: "págs",
    standardsLabel: "NORMAS",
    resetChecklist: "Limpar",
    checkAll: "Marcar Todos",
    errorBannerPrefix: "Erro na Extração",
    footerLine: "MaintSpec AI · 100% CPU Cloud-Native · Docling Singleton + Instructor Pydantic v2 + FastMCP",
  },
};
