const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options?.headers ?? {}) },
    ...options,
  });
  if (!response.ok) throw new Error(`${path} failed: ${response.status}`);
  return response.json();
}

export type DashboardOverview = {
  cards: {
    topics: number;
    approvedTopics: number;
    variants: number;
    publishTasks: number;
    waitingHumanConfirm: number;
    posts: number;
    creators: number;
    creatorPosts: number;
  };
  trend: Array<{ day: string; views: number; followers: number }>;
  platformVariants: Array<{ platform: string; draft: number; ready: number }>;
  topics: Array<{ status: string; title: string; platform: string }>;
  queue: Array<{ platform: string; kind: string; status: string; time: string }>;
  creatorRadar: Array<{ subject: string; value: number }>;
};

export async function getHealth() {
  return request("/health");
}

export async function getDashboardOverview(): Promise<DashboardOverview> {
  return request("/api/metrics/overview");
}

export type Topic = {
  id: number;
  title: string;
  source_type: string;
  source_url?: string | null;
  target_audience?: string | null;
  angle?: string | null;
  status: string;
  notes?: string | null;
  created_at: string;
};

export type Draft = {
  id: number;
  topic_id: number;
  outline?: string | null;
  draft_text?: string | null;
  revision_text?: string | null;
  status: string;
  created_by: string;
  created_at: string;
};

export type Variant = {
  id: number;
  draft_id: number;
  platform_code: string;
  title: string;
  body: string;
  tags: string[];
  status: string;
};

export type Account = {
  id: number;
  platformCode: string;
  platformName: string;
  displayName: string;
  status: string;
  allowPreparePublish: boolean;
  allowAutoPublish: boolean;
};

export type PublishTask = {
  id: number;
  content_variant_id: number;
  account_id: number;
  platform_code: string;
  scheduled_at?: string | null;
  status: string;
  error_message?: string | null;
};

export type PublishedPost = {
  id: number;
  platformCode: string;
  accountId: number;
  postUrl: string;
  title?: string | null;
  status: string;
};

export type MetricSnapshot = {
  id: number;
  published_post_id: number;
  collected_at: string;
  views?: number | null;
  likes?: number | null;
  comments?: number | null;
  shares?: number | null;
  favorites?: number | null;
};

export type CreatorWatch = {
  id: number;
  platform_code: string;
  nickname: string;
  profile_url: string;
  reason?: string | null;
  tags?: string[] | null;
  status: string;
  last_collected_at?: string | null;
};

export type CreatorPost = {
  id: number;
  creator_watch_id: number;
  platform_code: string;
  post_url: string;
  title?: string | null;
  body_excerpt?: string | null;
  metrics?: Record<string, number | null> | null;
};

export const listTopics = () => request<Topic[]>("/api/topics");
export const createTopic = (payload: { title: string; target_audience?: string; source_url?: string; angle?: string }) =>
  request<Topic>("/api/topics", { method: "POST", body: JSON.stringify(payload) });
export const updateTopicStatus = (id: number, status: string) =>
  request<Topic>(`/api/topics/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });

export const listDrafts = (topicId?: number) =>
  request<Draft[]>(`/api/drafts${topicId ? `?topic_id=${topicId}` : ""}`);
export const createDraft = (topicId: number, payload: { outline?: string; draft_text?: string }) =>
  request<Draft>(`/api/topics/${topicId}/drafts`, { method: "POST", body: JSON.stringify(payload) });
export const listVariants = (draftId?: number) =>
  request<Variant[]>(`/api/variants${draftId ? `?draft_id=${draftId}` : ""}`);
export const createVariant = (
  draftId: number,
  payload: { platform_code: string; title: string; body: string; tags: string[]; status?: string },
) => request<Variant>(`/api/drafts/${draftId}/variants`, { method: "POST", body: JSON.stringify(payload) });
export const updateVariantStatus = (id: number, status: string) =>
  request<Variant>(`/api/variants/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });

export const listAccounts = () => request<Account[]>("/api/accounts");
export const listPublishTasks = () => request<PublishTask[]>("/api/publish-tasks");
export const createPublishTask = (payload: { content_variant_id: number; account_id: number }) =>
  request<PublishTask>("/api/publish-tasks", { method: "POST", body: JSON.stringify(payload) });
export const preparePublishTask = (id: number) =>
  request(`/api/publish-tasks/${id}/prepare`, { method: "POST" });

export const listPublishedPosts = () => request<PublishedPost[]>("/api/posts");
export const listPostMetrics = (postId: number) => request<MetricSnapshot[]>(`/api/metrics/posts/${postId}`);
export const collectPostMetrics = (postId: number) =>
  request<MetricSnapshot>(`/api/metrics/posts/${postId}/collect`, { method: "POST" });

export const listCreators = () => request<CreatorWatch[]>("/api/creators");
export const createCreator = (payload: { platform_code: string; nickname: string; profile_url: string; reason?: string; tags: string[] }) =>
  request<CreatorWatch>("/api/creators", { method: "POST", body: JSON.stringify(payload) });
export const collectCreator = (id: number) => request<CreatorPost[]>(`/api/creators/${id}/collect`, { method: "POST" });
export const listCreatorPosts = (id: number) => request<CreatorPost[]>(`/api/creators/${id}/posts`);
