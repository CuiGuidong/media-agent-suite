const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, options?: RequestInit, retries = 2): Promise<T> {
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const response = await fetch(`${API_BASE_URL}${path}`, {
        headers: { "Content-Type": "application/json", ...(options?.headers ?? {}) },
        ...options,
      });
      if (!response.ok) throw new Error(`${path} failed: ${response.status}`);
      return response.json();
    } catch (err) {
      if (attempt === retries) throw err;
      await new Promise((r) => setTimeout(r, 500 * (attempt + 1)));
    }
  }
  throw new Error("unreachable");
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
  avatar_url?: string | null;
  bio?: string | null;
  profile_url: string;
  followers?: number | null;
  following?: number | null;
  total_likes?: number | null;
  reason?: string | null;
  tags?: string[] | null;
  status: string;
  last_collected_at?: string | null;
  created_at?: string | null;
};

export type CreatorPost = {
  id: number;
  creator_watch_id: number;
  platform_code: string;
  post_url: string;
  title?: string | null;
  body_excerpt?: string | null;
  content_type: string;
  body_full?: string | null;
  published_at?: string | null;
  metrics?: Record<string, number | null> | null;
  raw_payload?: Record<string, unknown> | null;
  collected_at?: string | null;
};

export type ResolveUrlResponse = {
  platform_code: string;
  profile_url: string;
  nickname?: string | null;
  avatar_url?: string | null;
  bio?: string | null;
  followers?: number | null;
  following?: number | null;
  total_likes?: number | null;
  posts_count?: number | null;
};

export type CreatorProfileSnapshot = {
  id: number;
  creator_watch_id: number;
  collected_at: string;
  followers?: number | null;
  following?: number | null;
  total_likes?: number | null;
  posts_count?: number | null;
};

export type PaginatedPosts = {
  items: CreatorPost[];
  total: number;
  page: number;
  size: number;
};

export const resolveCreatorUrl = (url: string) =>
  request<ResolveUrlResponse>("/api/creators/resolve-url", { method: "POST", body: JSON.stringify({ url }) });

export const listCreators = () => request<CreatorWatch[]>("/api/creators");

export const createCreator = (payload: {
  platform_code: string;
  nickname: string;
  profile_url: string;
  avatar_url?: string;
  bio?: string;
  followers?: number;
  following?: number;
  total_likes?: number;
  reason?: string;
  tags: string[];
}) => request<CreatorWatch>("/api/creators", { method: "POST", body: JSON.stringify(payload) });

export const updateCreator = (id: number, payload: { nickname?: string; reason?: string; tags?: string[]; status?: string }) =>
  request<CreatorWatch>(`/api/creators/${id}`, { method: "PATCH", body: JSON.stringify(payload) });

export const deleteCreator = (id: number) =>
  request<{ ok: boolean }>(`/api/creators/${id}`, { method: "DELETE" });

export const collectCreator = (id: number) =>
  request<CreatorPost[]>(`/api/creators/${id}/collect`, { method: "POST" });

export const listCreatorPosts = (id: number, page = 1, size = 20) =>
  request<PaginatedPosts>(`/api/creators/${id}/posts?page=${page}&size=${size}`);

export const listCreatorSnapshots = (id: number) =>
  request<CreatorProfileSnapshot[]>(`/api/creators/${id}/snapshots`);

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

export type TrendingItem = {
  id: number;
  platform_code: string;
  external_id?: string | null;
  title: string;
  url?: string | null;
  snippet?: string | null;
  mode: string;
  keyword?: string | null;
  ai_category?: string | null;
  ai_score?: number | null;
  ai_summary?: string | null;
  topic_id?: number | null;
  collected_at: string;
  created_at: string;
};

export type TrendingItemList = {
  items: TrendingItem[];
  total: number;
  page: number;
  size: number;
};

export type TrendingCategory = {
  id: number;
  name: string;
  keywords: string[];
  is_active: boolean;
  auto_create_topic: boolean;
  top_n: number;
  score_threshold: number;
};

export type TrendingKeyword = {
  id: number;
  keyword: string;
  is_active: boolean;
  created_at: string;
};

export type TrendingStatus = {
  last_collected_at?: string | null;
};

export const listTrending = (params?: {
  mode?: string;
  category?: string;
  platform?: string;
  page?: number;
  size?: number;
  sort?: string;
  order?: string;
}) => {
  const query = new URLSearchParams();
  if (params?.mode) query.set("mode", params.mode);
  if (params?.category) query.set("category", params.category);
  if (params?.platform) query.set("platform", params.platform);
  if (params?.page) query.set("page", String(params.page));
  if (params?.size) query.set("size", String(params.size));
  if (params?.sort) query.set("sort", params.sort);
  if (params?.order) query.set("order", params.order);
  const qs = query.toString();
  return request<TrendingItemList>(`/api/trending${qs ? `?${qs}` : ""}`);
};

export const getTrendingItem = (id: number) => request<TrendingItem>(`/api/trending/${id}`);
export const convertTrendingToTopic = (id: number) => request<Topic>(`/api/trending/${id}/to-topic`, { method: "POST" });
export const triggerTrendingCollect = () => request<{ ok: boolean; collected: number }>("/api/trending/collect", { method: "POST" });
export const getTrendingStatus = () => request<TrendingStatus>("/api/trending/status");

export const listTrendingCategories = () => request<TrendingCategory[]>("/api/trending/categories");
export const updateTrendingCategory = (id: number, payload: { is_active?: boolean; auto_create_topic?: boolean; top_n?: number; score_threshold?: number }) =>
  request<TrendingCategory>(`/api/trending/categories/${id}`, { method: "PUT", body: JSON.stringify(payload) });

export const listTrendingKeywords = () => request<TrendingKeyword[]>("/api/trending/keywords");
export const createTrendingKeyword = (keyword: string) =>
  request<TrendingKeyword>("/api/trending/keywords", { method: "POST", body: JSON.stringify({ keyword }) });
export const deleteTrendingKeyword = (id: number) =>
  request<{ ok: boolean }>(`/api/trending/keywords/${id}`, { method: "DELETE" });
