export type ApiResponse<T> = {
  code: number;
  data: T;
  message: string;
};

export class ApiError extends Error {
  status: number;
  payload: unknown;

  constructor(message: string, status: number, payload: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

type QueryValue = string | number | boolean | null | undefined;
type RequestOptions = RequestInit & { query?: Record<string, QueryValue> };

export type HealthData = { status: string; app: string; env: string };

export type Company = {
  id: number;
  name: string;
  industry: string;
  size: string;
  website: string;
  address: string;
  created_at: string;
  updated_at: string;
};

export type Contact = {
  id: number;
  name: string;
  email: string;
  phone: string;
  position: string;
  company_id: number | null;
  created_at: string;
  updated_at: string;
};

export type Lead = {
  id: number;
  name: string;
  email: string;
  phone: string;
  source: string;
  status: string;
  score: number;
  need_analysis_summary: string;
  need_analysis_result: {
    summary?: string;
    confidence?: number;
    turn_count?: number;
    customer_turn_count?: number;
    structured_report?: {
      customer_needs?: Array<{ category?: string; detail?: string; evidence?: string }>;
      pain_points?: Array<{ category?: string; detail?: string; evidence?: string }>;
      budget?: Record<string, unknown>;
      decision_cycle?: Record<string, unknown>;
    };
  };
  company_id: number | null;
  contact_id: number | null;
  created_at: string;
  updated_at: string;
};

export type Opportunity = {
  id: number;
  name: string;
  amount: number | string;
  stage: string;
  probability: number;
  close_date: string | null;
  lead_id: number | null;
  company_id: number | null;
  created_at: string;
  updated_at: string;
};

export type Activity = {
  id: number;
  type: string;
  description: string;
  date: string;
  lead_id: number | null;
  opportunity_id: number | null;
  created_at: string;
  updated_at: string;
};

export type KnowledgeDocument = {
  document_id: string;
  file_name: string;
  file_type: string;
  chunk_count: number;
  metadata: Record<string, unknown>;
};

export type KnowledgeDocumentList = {
  total: number;
  items: KnowledgeDocument[];
};

export type KnowledgeSearchResult = {
  id: string;
  text: string;
  metadata: Record<string, unknown>;
  score: number;
  semantic_score: number;
  keyword_score: number;
};

export type KnowledgeSearchResponse = {
  query: string;
  total: number;
  items: KnowledgeSearchResult[];
};

export type KnowledgeUploadResponse = {
  document_id: string;
  file_name: string;
  file_type: string;
  chunk_count: number;
  chunk_ids: string[];
  metadata: Record<string, unknown>;
};

export type AgentResult = {
  success: boolean;
  data: Record<string, unknown>;
  message: string;
};

export type CustomerSearchCriteria = {
  keywords: string[];
  industries: string[];
  company_sizes: string[];
  positions: string[];
  sources: string[];
  statuses: string[];
  min_score: number | null;
  max_score: number | null;
  require_need_analysis: boolean;
  intent_summary: string;
};

export type CustomerSearchItem = {
  lead_id: number;
  lead_name: string;
  lead_email: string;
  lead_phone: string;
  lead_status: string;
  lead_source: string;
  lead_score: number;
  need_analysis_summary: string;
  company_id: number | null;
  company_name: string;
  company_industry: string;
  company_size: string;
  contact_id: number | null;
  contact_name: string;
  contact_position: string;
  contact_email: string;
  opportunity_count: number;
  total_opportunity_amount: number;
  match_score: number;
  match_reasons: string[];
  matched_fields: string[];
};

export type CustomerSearchResponse = {
  query: string;
  interpreted_query: string;
  used_ai: boolean;
  total: number;
  applied_criteria: CustomerSearchCriteria;
  summary: string;
  items: CustomerSearchItem[];
};

export type AISearchExternalCompany = {
  name: string;
  website: string;
  location: string;
  industry: string;
  company_size: string;
  summary: string;
  confidence: number;
  why_matched: string[];
  signals: string[];
  source_label: string;
};

export type AISearchKnowledgeHit = {
  id: string;
  document_id: string;
  file_name: string;
  text: string;
  score: number;
  semantic_score: number;
  keyword_score: number;
};

export type AISearchRecommendedAction = {
  title: string;
  description: string;
  action_type: string;
  target_path: string;
};

export type AISearchResponse = {
  query: string;
  mode: string;
  summary: string;
  crm_summary: string;
  knowledge_summary: string;
  external_summary: string;
  provider_status: Record<string, string>;
  crm_results: CustomerSearchItem[];
  knowledge_results: AISearchKnowledgeHit[];
  external_companies: AISearchExternalCompany[];
  recommended_actions: AISearchRecommendedAction[];
};

export type AISearchAddToCRMResponse = {
  company_id: number;
  company_name: string;
  lead_id: number;
  lead_name: string;
  created_company: boolean;
  created_lead: boolean;
  source: string;
  detail_path: string;
  message: string;
};

function buildQuery(query?: Record<string, QueryValue>): string {
  if (!query) return "";
  const params = new URLSearchParams();
  for (const [k, v] of Object.entries(query)) {
    if (v === undefined || v === null) continue;
    params.set(k, String(v));
  }
  const s = params.toString();
  return s ? `?${s}` : "";
}

function isAbsoluteUrl(value: string): boolean {
  return /^https?:\/\//i.test(value);
}

function getBaseUrl(): string {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (!base || !isAbsoluteUrl(base)) return "";
  return base.replace(/\/+$/, "");
}

function buildHeaders(body: RequestInit["body"], headers?: HeadersInit) {
  if (body instanceof FormData) {
    return headers;
  }
  return {
    "Content-Type": "application/json",
    ...(headers ?? {})
  };
}

export async function apiRequest<T>(path: string, options?: RequestOptions): Promise<ApiResponse<T>> {
  const base = getBaseUrl();
  const url = base ? `${base}${path}${buildQuery(options?.query)}` : `${path}${buildQuery(options?.query)}`;
  const res = await fetch(url, {
    ...options,
    headers: buildHeaders(options?.body, options?.headers),
    cache: options?.cache ?? "no-store"
  });

  const text = await res.text();
  const contentType = res.headers.get("content-type") || "";
  if (text && !contentType.includes("application/json")) {
    throw new ApiError("non-json response", res.status, { contentType, textPreview: text.slice(0, 200) });
  }
  let payload: unknown = null;
  if (text) {
    try {
      payload = JSON.parse(text) as unknown;
    } catch {
      throw new ApiError("invalid json response", res.status, { contentType, textPreview: text.slice(0, 200) });
    }
  }

  if (!res.ok) {
    throw new ApiError("request failed", res.status, payload);
  }

  return payload as ApiResponse<T>;
}

export async function apiGet<T>(path: string, query?: Record<string, QueryValue>) {
  return apiRequest<T>(path, { method: "GET", query, cache: "no-store" });
}

export async function apiPost<T>(path: string, body?: unknown, query?: Record<string, QueryValue>) {
  return apiRequest<T>(path, {
    method: "POST",
    body: body instanceof FormData ? body : JSON.stringify(body ?? {}),
    query
  });
}

export async function apiPut<T>(path: string, body?: unknown) {
  return apiRequest<T>(path, {
    method: "PUT",
    body: JSON.stringify(body ?? {})
  });
}

export async function apiDelete<T>(path: string) {
  return apiRequest<T>(path, { method: "DELETE" });
}

export const api = {
  getHealth: () => apiGet<HealthData>("/api/v1/health"),

  getCompanies: () => apiGet<Company[]>("/api/v1/companies"),
  createCompany: (payload: Partial<Company>) => apiPost<Company>("/api/v1/companies", payload),
  updateCompany: (id: number, payload: Partial<Company>) => apiPut<Company>(`/api/v1/companies/${id}`, payload),
  deleteCompany: (id: number) => apiDelete<Record<string, unknown>>(`/api/v1/companies/${id}`),

  getContacts: () => apiGet<Contact[]>("/api/v1/contacts"),
  createContact: (payload: Partial<Contact>) => apiPost<Contact>("/api/v1/contacts", payload),
  updateContact: (id: number, payload: Partial<Contact>) => apiPut<Contact>(`/api/v1/contacts/${id}`, payload),
  deleteContact: (id: number) => apiDelete<Record<string, unknown>>(`/api/v1/contacts/${id}`),

  getLeads: () => apiGet<Lead[]>("/api/v1/leads"),
  getLeadById: (id: number | string) => apiGet<Lead>(`/api/v1/leads/${id}`),
  createLead: (payload: Partial<Lead>) => apiPost<Lead>("/api/v1/leads", payload),
  updateLead: (id: number, payload: Partial<Lead>) => apiPut<Lead>(`/api/v1/leads/${id}`, payload),
  deleteLead: (id: number) => apiDelete<Record<string, unknown>>(`/api/v1/leads/${id}`),

  getOpportunities: () => apiGet<Opportunity[]>("/api/v1/opportunities"),
  createOpportunity: (payload: Partial<Opportunity>) => apiPost<Opportunity>("/api/v1/opportunities", payload),
  updateOpportunity: (id: number, payload: Partial<Opportunity>) =>
    apiPut<Opportunity>(`/api/v1/opportunities/${id}`, payload),
  deleteOpportunity: (id: number) => apiDelete<Record<string, unknown>>(`/api/v1/opportunities/${id}`),

  getActivities: () => apiGet<Activity[]>("/api/v1/activities"),

  getKnowledgeDocuments: () => apiGet<KnowledgeDocumentList>("/api/v1/knowledge/documents"),
  searchKnowledge: (payload: { query: string; top_k?: number }) =>
    apiPost<KnowledgeSearchResponse>("/api/v1/knowledge/search", payload),
  uploadKnowledge: (file: File, source?: string) => {
    const formData = new FormData();
    formData.append("file", file);
    if (source) formData.append("source", source);
    return apiPost<KnowledgeUploadResponse>("/api/v1/knowledge/upload", formData);
  },
  deleteKnowledgeDocument: (documentId: string) =>
    apiDelete<Record<string, unknown>>(`/api/v1/knowledge/documents/${documentId}`),

  getAgents: () => apiGet<string[]>("/api/v1/agents"),
  runAgent: (name: string, payload: Record<string, unknown>) => apiPost<AgentResult>(`/api/v1/agents/${name}:run`, payload),

  searchAI: (payload: { query: string; crm_limit?: number; knowledge_limit?: number; external_limit?: number }) =>
    apiPost<AISearchResponse>("/api/v1/ai-search/query", payload),

  addAISearchResultToCRM: (payload: {
    name: string;
    website?: string;
    location?: string;
    industry?: string;
    company_size?: string;
    summary?: string;
    why_matched?: string[];
    signals?: string[];
    source_label?: string;
    lead_name?: string;
  }) => apiPost<AISearchAddToCRMResponse>("/api/v1/ai-search/add-to-crm", payload),

  searchCustomers: (payload: { query: string; limit?: number }) =>
    apiPost<CustomerSearchResponse>("/api/v1/customer-search/query", payload)
};
