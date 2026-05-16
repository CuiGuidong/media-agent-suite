import { Flame, Globe, Hash, Loader2, Plus, RefreshCw, Search, Star, Tag, X } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import {
  convertTrendingToTopic,
  createTrendingKeyword,
  deleteTrendingKeyword,
  getTrendingStatus,
  listTrending,
  listTrendingCategories,
  listTrendingKeywords,
  triggerTrendingCollect,
  type TrendingCategory,
  type TrendingItem,
  type TrendingItemList,
  type TrendingKeyword,
  type TrendingStatus,
} from "../lib/api";

const PLATFORMS = ["all", "xiaohongshu", "bilibili", "zhihu", "weibo", "x", "douyin", "reddit"];
const PLATFORM_LABELS: Record<string, string> = {
  all: "全部", xiaohongshu: "小红书", bilibili: "B站", zhihu: "知乎",
  weibo: "微博", x: "X", douyin: "抖音", reddit: "Reddit",
};

function Empty({ text }: { text: string }) {
  return <div className="border border-dashed border-stone-300 bg-white px-3 py-8 text-center text-sm text-stone-500">{text}</div>;
}

function ScoreBadge({ score }: { score?: number | null }) {
  if (score === null || score === undefined) return null;
  const color = score >= 80 ? "bg-red-100 text-red-700" : score >= 60 ? "bg-yellow-100 text-yellow-700" : "bg-stone-100 text-stone-600";
  return <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-semibold ${color}`}>{score}分</span>;
}

function PlatformBadge({ platform }: { platform: string }) {
  const colors: Record<string, string> = {
    xiaohongshu: "bg-red-50 text-red-600", bilibili: "bg-blue-50 text-blue-600",
    zhihu: "bg-blue-50 text-blue-700", weibo: "bg-orange-50 text-orange-600",
    x: "bg-gray-100 text-gray-700", douyin: "bg-gray-900 text-white",
    reddit: "bg-orange-50 text-orange-700",
  };
  return <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium ${colors[platform] || "bg-stone-100 text-stone-600"}`}>{PLATFORM_LABELS[platform] || platform}</span>;
}

export function TrendingDiscovery() {
  const [tab, setTab] = useState<"global" | "keyword">("global");
  const [data, setData] = useState<TrendingItemList>({ items: [], total: 0, page: 1, size: 20 });
  const [categories, setCategories] = useState<TrendingCategory[]>([]);
  const [keywords, setKeywords] = useState<TrendingKeyword[]>([]);
  const [status, setStatus] = useState<TrendingStatus>({});
  const [loading, setLoading] = useState(true);
  const [collecting, setCollecting] = useState(false);
  const [actionMsg, setActionMsg] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string>("");
  const [selectedPlatform, setSelectedPlatform] = useState<string>("all");
  const [page, setPage] = useState(1);

  const refresh = async () => {
    setLoading(true);
    try {
      const [itemData, cats, kws, st] = await Promise.all([
        listTrending({
          mode: tab,
          category: selectedCategory || undefined,
          platform: selectedPlatform === "all" ? undefined : selectedPlatform,
          page,
          size: 20,
        }),
        listTrendingCategories(),
        listTrendingKeywords(),
        getTrendingStatus(),
      ]);
      setData(itemData);
      setCategories(cats);
      setKeywords(kws);
      setStatus(st);
    } catch (e) {
      setActionMsg(e instanceof Error ? e.message : "加载失败");
    }
    setLoading(false);
  };

  useEffect(() => { refresh(); }, [tab, selectedCategory, selectedPlatform, page]);

  async function handleCollect() {
    setCollecting(true);
    setActionMsg("正在采集...");
    try {
      const result = await triggerTrendingCollect();
      setActionMsg(`采集完成，获取 ${result.collected} 条`);
      await refresh();
    } catch (e) {
      setActionMsg(e instanceof Error ? e.message : "采集失败");
    }
    setCollecting(false);
  }

  async function handleConvert(id: number) {
    setActionMsg("正在创建选题...");
    try {
      await convertTrendingToTopic(id);
      setActionMsg("已加入选题池");
      await refresh();
    } catch (e) {
      setActionMsg(e instanceof Error ? e.message : "创建失败");
    }
  }

  async function handleAddKeyword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const kw = String(form.get("keyword") || "").trim();
    if (!kw) return;
    await createTrendingKeyword(kw);
    event.currentTarget.reset();
    await refresh();
  }

  async function handleDeleteKeyword(id: number) {
    await deleteTrendingKeyword(id);
    await refresh();
  }

  const totalPages = Math.ceil(data.total / data.size);

  return (
    <div className="min-h-screen px-4 py-4 sm:px-6 lg:px-8">
      <header className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="badge">Trending Discovery</div>
          <h1 className="mt-2 text-2xl font-semibold sm:text-3xl">热点发现</h1>
          <p className="mt-1 text-sm text-stone-600">全网热点采集与关键词监控，AI 评分筛选高价值选题。</p>
        </div>
        <div className="flex gap-2">
          <button className="control-button" onClick={refresh} disabled={loading}>
            <RefreshCw className="h-4 w-4" />刷新
          </button>
          <button className="control-button bg-stone-950 text-white" onClick={handleCollect} disabled={collecting}>
            {collecting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            立即采集
          </button>
        </div>
      </header>

      <div className="mb-4 flex flex-wrap items-center gap-2 text-xs text-stone-500">
        {actionMsg && <span className="badge">{actionMsg}</span>}
        {status.last_collected_at && <span className="badge">上次采集: {new Date(status.last_collected_at).toLocaleString()}</span>}
      </div>

      {/* Tabs */}
      <div className="mb-4 flex gap-2">
        <button
          className={`flex items-center gap-1.5 rounded-md px-4 py-2 text-sm font-medium transition ${tab === "global" ? "bg-stone-900 text-white" : "bg-white text-stone-600 hover:bg-stone-100"}`}
          onClick={() => { setTab("global"); setPage(1); }}
        >
          <Globe className="h-4 w-4" />全网热点
        </button>
        <button
          className={`flex items-center gap-1.5 rounded-md px-4 py-2 text-sm font-medium transition ${tab === "keyword" ? "bg-stone-900 text-white" : "bg-white text-stone-600 hover:bg-stone-100"}`}
          onClick={() => { setTab("keyword"); setPage(1); }}
        >
          <Hash className="h-4 w-4" />关键词监控
        </button>
      </div>

      {/* Filters */}
      <div className="mb-4 flex flex-wrap gap-2">
        {categories.map((cat) => (
          <button
            key={cat.name}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${selectedCategory === cat.name ? "bg-stone-900 text-white" : "bg-white text-stone-600 hover:bg-stone-100"}`}
            onClick={() => { setSelectedCategory(selectedCategory === cat.name ? "" : cat.name); setPage(1); }}
          >
            {cat.name}
          </button>
        ))}
        <select
          className="rounded-md border border-stone-300 bg-white px-3 py-1.5 text-xs"
          value={selectedPlatform}
          onChange={(e) => { setSelectedPlatform(e.target.value); setPage(1); }}
        >
          {PLATFORMS.map((p) => <option key={p} value={p}>{PLATFORM_LABELS[p]}</option>)}
        </select>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1fr_300px]">
        {/* Main content */}
        <div>
          {tab === "global" && (
            <div className="grid gap-2">
              {data.items.map((item) => (
                <TrendingCard key={item.id} item={item} onConvert={handleConvert} />
              ))}
              {data.items.length === 0 && !loading && <Empty text="暂无热点数据，点击「立即采集」获取" />}
            </div>
          )}

          {tab === "keyword" && (
            <div className="grid gap-4">
              {/* Keyword management */}
              <div className="rounded-lg border border-stone-200 bg-white p-4">
                <h3 className="mb-2 text-sm font-semibold">关键词管理</h3>
                <div className="mb-3 flex flex-wrap gap-2">
                  {keywords.map((kw) => (
                    <span key={kw.id} className="flex items-center gap-1 rounded-md bg-stone-100 px-2 py-1 text-xs">
                      {kw.keyword}
                      <button onClick={() => handleDeleteKeyword(kw.id)} className="text-stone-400 hover:text-red-500">
                        <X className="h-3 w-3" />
                      </button>
                    </span>
                  ))}
                </div>
                <form className="flex gap-2" onSubmit={handleAddKeyword}>
                  <input className="input flex-1 text-sm" name="keyword" placeholder="输入关键词" required />
                  <button className="control-button text-sm" type="submit"><Plus className="h-3 w-3" />添加</button>
                </form>
              </div>

              {/* Keyword results */}
              {data.items.map((item) => (
                <TrendingCard key={item.id} item={item} onConvert={handleConvert} />
              ))}
              {data.items.length === 0 && !loading && <Empty text="暂无关键词监控数据" />}
            </div>
          )}

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="mt-4 flex items-center justify-center gap-2">
              <button className="control-button text-xs" disabled={page <= 1} onClick={() => setPage(page - 1)}>上一页</button>
              <span className="text-xs text-stone-500">{page} / {totalPages}</span>
              <button className="control-button text-xs" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>下一页</button>
            </div>
          )}
        </div>

        {/* Sidebar: categories config */}
        <div className="rounded-lg border border-stone-200 bg-white p-4">
          <h3 className="mb-3 flex items-center gap-1.5 text-sm font-semibold"><Tag className="h-4 w-4" />分类配置</h3>
          <div className="grid gap-2">
            {categories.map((cat) => (
              <div key={cat.id} className="flex items-center justify-between border-b border-stone-100 pb-2">
                <span className="text-sm">{cat.name}</span>
                <span className="text-xs text-stone-400">{cat.auto_create_topic ? "自动选题" : "手动"}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function TrendingCard({ item, onConvert }: { item: TrendingItem; onConvert: (id: number) => void }) {
  return (
    <div className="rounded-lg border border-stone-200 bg-white p-4 transition hover:border-stone-300">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <PlatformBadge platform={item.platform_code} />
            {item.ai_category && <span className="rounded bg-stone-100 px-1.5 py-0.5 text-xs text-stone-600">{item.ai_category}</span>}
            <ScoreBadge score={item.ai_score} />
            {item.mode === "keyword" && item.keyword && (
              <span className="flex items-center gap-0.5 rounded bg-blue-50 px-1.5 py-0.5 text-xs text-blue-600">
                <Hash className="h-3 w-3" />{item.keyword}
              </span>
            )}
          </div>
          <h3 className="mt-1.5 text-sm font-semibold leading-snug">
            {item.url ? (
              <a href={item.url} target="_blank" rel="noreferrer" className="hover:text-blue-600">{item.title}</a>
            ) : item.title}
          </h3>
          {item.ai_summary && <p className="mt-1 text-xs leading-relaxed text-stone-500">{item.ai_summary}</p>}
          {item.snippet && !item.ai_summary && <p className="mt-1 text-xs leading-relaxed text-stone-500">{item.snippet}</p>}
          <div className="mt-2 text-xs text-stone-400">{new Date(item.collected_at).toLocaleString()}</div>
        </div>
        <div className="flex flex-col gap-1">
          {item.topic_id ? (
            <span className="flex items-center gap-1 rounded bg-green-50 px-2 py-1 text-xs text-green-600">
              <Star className="h-3 w-3" />已入选题
            </span>
          ) : (
            <button
              className="flex items-center gap-1 rounded bg-stone-900 px-2 py-1 text-xs text-white hover:bg-stone-700"
              onClick={() => onConvert(item.id)}
            >
              <Flame className="h-3 w-3" />加入选题池
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
