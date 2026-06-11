export type ApiResponse<T> = {
  code: number;
  data: T;
  message: string;
};

export type BatchItemResult = {
  item_id: string;
  success: boolean;
  message: string;
};

export type BatchOperationResponse = {
  total: number;
  success_count: number;
  failure_count: number;
  items: BatchItemResult[];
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

export type User = {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: "admin" | "user";
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
};

export type LoginResponse = {
  access_token: string;
  expires_in: number;
  user: User;
};

export type Company = {
  id: number;
  name: string;
  industry: string;
  size: string;
  customer_type: string;
  application_scenario: string;
  target_market: string;
  equipment_interest: string;
  consumables_interest: string;
  website: string;
  address: string;
  research_summary: string;
  research_result: Record<string, unknown> & {
    public_profile?: {
      source_url?: string;
      verified_at?: string;
      social_links?: Record<string, string>;
    };
  };
  created_at: string;
  updated_at: string;
};

export type Contact = {
  id: number;
  name: string;
  email: string;
  phone: string;
  position: string;
  decision_role: string;
  responsibility_area: string;
  preferred_language: string;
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
  customer_type: string;
  application_scenario: string;
  interested_equipment: string;
  interested_consumables: string;
  target_market: string;
  purchase_cycle: string;
  sample_required: boolean;
  follow_stage: string;
  competitor_brand: string;
  expected_close_date: string;
  deal_probability: number;
  expected_order_amount: number;
  next_action: string;
  next_follow_up_at: string;
  follow_up_task_status: string;
  last_follow_up_at: string;
  last_follow_up_note: string;
  task_history: Array<Record<string, unknown>>;
  sample_records: Array<Record<string, unknown>>;
  quote_records: Array<Record<string, unknown>>;
  owner_id?: string | null;
  owner_name: string;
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
  source_url: string;
  verified_at: string;
  social_links: Record<string, string>;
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
  contact_id: number | null;
  contact_name: string;
  lead_id: number;
  lead_name: string;
  created_company: boolean;
  created_contact: boolean;
  created_lead: boolean;
  source: string;
  detail_path: string;
  message: string;
};

export type AISearchVerificationResponse = {
  company: AISearchExternalCompany;
  verification_score: number;
  status: string;
  summary: string;
  evidence: string[];
  risks: string[];
  recommended_action: string;
  can_add_to_crm: boolean;
  used_ai: boolean;
  verifier: string;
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
  const authHeaders: Record<string, string> = {};
  if (typeof window !== "undefined") {
    const raw = window.localStorage.getItem("ai-sales-os-auth-session");
    if (raw) {
      try {
        const parsed = JSON.parse(raw) as { accessToken?: string };
        if (parsed.accessToken) {
          authHeaders.Authorization = `Bearer ${parsed.accessToken}`;
        }
      } catch {
        // Ignore malformed local session cache and continue unauthenticated.
      }
    }
  }
  if (body instanceof FormData) {
    return {
      ...authHeaders,
      ...(headers ?? {})
    };
  }
  return {
    "Content-Type": "application/json",
    ...authHeaders,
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

  login: (payload: { username: string; password: string }) => apiPost<LoginResponse>("/api/v1/auth/login", payload),
  getMe: () => apiGet<User>("/api/v1/auth/me"),

  getUsers: () => apiGet<User[]>("/api/v1/users"),
  createUser: (payload: {
    username: string;
    email: string;
    full_name: string;
    password: string;
    role?: "admin" | "user";
    is_active?: boolean;
  }) => apiPost<User>("/api/v1/users", payload),
  updateUser: (
    id: string,
    payload: Partial<Pick<User, "email" | "full_name" | "role" | "is_active">> & { password?: string }
  ) => apiPut<User>(`/api/v1/users/${id}`, payload),
  deleteUser: (id: string) => apiDelete<Record<string, unknown>>(`/api/v1/users/${id}`),
  batchDeleteUsers: (payload: { user_ids: string[] }) =>
    apiPost<BatchOperationResponse>("/api/v1/users/batch/delete", payload),
  batchSetUsersActive: (payload: { user_ids: string[]; is_active: boolean }) =>
    apiPost<BatchOperationResponse>("/api/v1/users/batch/set-active", payload),

  getCompanies: () => apiGet<Company[]>("/api/v1/companies"),
  createCompany: (payload: Partial<Company>) => apiPost<Company>("/api/v1/companies", payload),
  updateCompany: (id: number, payload: Partial<Company>) => apiPut<Company>(`/api/v1/companies/${id}`, payload),
  deleteCompany: (id: number) => apiDelete<Record<string, unknown>>(`/api/v1/companies/${id}`),
  batchDeleteCompanies: (payload: { company_ids: number[] }) =>
    apiPost<BatchOperationResponse>("/api/v1/companies/batch/delete", payload),

  getContacts: () => apiGet<Contact[]>("/api/v1/contacts"),
  createContact: (payload: Partial<Contact>) => apiPost<Contact>("/api/v1/contacts", payload),
  updateContact: (id: number, payload: Partial<Contact>) => apiPut<Contact>(`/api/v1/contacts/${id}`, payload),
  deleteContact: (id: number) => apiDelete<Record<string, unknown>>(`/api/v1/contacts/${id}`),
  batchDeleteContacts: (payload: { contact_ids: number[] }) =>
    apiPost<BatchOperationResponse>("/api/v1/contacts/batch/delete", payload),
  batchSetContactsCompany: (payload: { contact_ids: number[]; company_id: number | null }) =>
    apiPost<BatchOperationResponse>("/api/v1/contacts/batch/set-company", payload),

  getLeads: () => apiGet<Lead[]>("/api/v1/leads"),
  getLeadById: (id: number | string) => apiGet<Lead>(`/api/v1/leads/${id}`),
  createLead: (payload: Partial<Lead>) => apiPost<Lead>("/api/v1/leads", payload),
  updateLead: (id: number, payload: Partial<Lead>) => apiPut<Lead>(`/api/v1/leads/${id}`, payload),
  assignLeadOwner: (id: number, payload: { owner_id: string }) => apiPost<Lead>(`/api/v1/leads/${id}/assign-owner`, payload),
  deleteLead: (id: number) => apiDelete<Record<string, unknown>>(`/api/v1/leads/${id}`),
  batchDeleteLeads: (payload: { lead_ids: number[] }) =>
    apiPost<BatchOperationResponse>("/api/v1/leads/batch/delete", payload),
  batchAssignLeadOwner: (payload: { lead_ids: number[]; owner_id: string }) =>
    apiPost<BatchOperationResponse>("/api/v1/leads/batch/assign-owner", payload),
  batchUpdateLeadStatus: (payload: { lead_ids: number[]; status: string }) =>
    apiPost<BatchOperationResponse>("/api/v1/leads/batch/status", payload),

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
  batchDeleteKnowledgeDocuments: (payload: { document_ids: string[] }) =>
    apiPost<BatchOperationResponse>("/api/v1/knowledge/documents/batch-delete", payload),

  getAgents: () => apiGet<string[]>("/api/v1/agents"),
  runAgent: (name: string, payload: Record<string, unknown>) => apiPost<AgentResult>(`/api/v1/agents/${name}:run`, payload),

  searchAI: (payload: { query: string; crm_limit?: number; knowledge_limit?: number; external_limit?: number }) =>
    apiPost<AISearchResponse>("/api/v1/ai-search/query", payload),

  verifyAISearchCompany: (payload: { company: AISearchExternalCompany; query?: string }) =>
    apiPost<AISearchVerificationResponse>("/api/v1/ai-search/verify", payload),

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
    source_url?: string;
    verified_at?: string;
    social_links?: Record<string, string>;
    lead_name?: string;
    owner_name?: string;
    contact_name?: string;
    contact_email?: string;
    contact_phone?: string;
    contact_position?: string;
    customer_type_override?: string;
    sample_required_override?: boolean | null;
    follow_stage_override?: string;
    purchase_cycle_override?: string;
  }) => apiPost<AISearchAddToCRMResponse>("/api/v1/ai-search/add-to-crm", payload),
  batchAddAISearchResultsToCRM: (payload: {
    items: Array<{
      name: string;
      website?: string;
      location?: string;
      industry?: string;
      company_size?: string;
      summary?: string;
      why_matched?: string[];
      signals?: string[];
      source_label?: string;
      source_url?: string;
      verified_at?: string;
      social_links?: Record<string, string>;
      lead_name?: string;
      owner_name?: string;
      contact_name?: string;
      contact_email?: string;
      contact_phone?: string;
      contact_position?: string;
      customer_type_override?: string;
      sample_required_override?: boolean | null;
      follow_stage_override?: string;
      purchase_cycle_override?: string;
    }>;
  }) => apiPost<BatchOperationResponse>("/api/v1/ai-search/add-to-crm-batch", payload),

  searchCustomers: (payload: { query: string; limit?: number }) =>
    apiPost<CustomerSearchResponse>("/api/v1/customer-search/query", payload)
};
