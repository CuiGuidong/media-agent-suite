import { ExternalLink, ChevronDown, ChevronRight, Loader2 } from "lucide-react";
import { useState } from "react";
import type { CreatorPost } from "../../lib/api";
import { PLATFORM_CONFIG, formatCount, timeAgo } from "./utils";

const CONTENT_TYPE_BADGE: Record<string, { label: string; cls: string }> = {
  text: { label: "文字", cls: "bg-gray-100 text-gray-600" },
  image: { label: "图文", cls: "bg-blue-50 text-blue-600" },
  video: { label: "视频", cls: "bg-violet-50 text-violet-600" },
  mixed: { label: "混合", cls: "bg-amber-50 text-amber-700" },
};

export function CreatorPostsTable({
  posts,
  platformCode,
  loading,
  onRefresh,
  hasMore,
  onLoadMore,
}: {
  posts: CreatorPost[];
  platformCode: string;
  loading: boolean;
  onRefresh: () => void;
  hasMore: boolean;
  onLoadMore: () => void;
}) {
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const cfg = PLATFORM_CONFIG[platformCode];
  const extraCols = cfg?.extraMetrics ?? [];

  function trend(post: CreatorPost): { label: string; cls: string } {
    const likes = post.metrics?.likes;
    if (likes == null) return { label: "—", cls: "text-gray-400" };
    if (likes >= 10000) return { label: "热门", cls: "text-indigo-600 font-semibold" };
    if (likes >= 1000) return { label: "上升", cls: "text-emerald-600" };
    if (likes >= 100) return { label: "平稳", cls: "text-gray-500" };
    return { label: "冷门", cls: "text-gray-400" };
  }

  return (
    <div className="rounded-xl border border-gray-100 bg-white">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-gray-100 px-5 py-3">
        <h3 className="text-xs font-bold uppercase tracking-wider text-gray-400">近期作品</h3>
        <button
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex h-7 items-center gap-1.5 rounded-md border border-gray-200 px-2.5 text-[11px] font-semibold text-gray-600 transition hover:bg-gray-50 disabled:opacity-50"
        >
          {loading ? <Loader2 className="h-3 w-3 animate-spin" /> : null}
          {loading ? "采集中..." : "手动刷新"}
        </button>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-gray-50 text-[10px] font-bold uppercase tracking-wider text-gray-400">
              <th className="px-5 py-2.5">标题</th>
              <th className="px-3 py-2.5">类型</th>
              <th className="px-3 py-2.5">发布时间</th>
              <th className="px-3 py-2.5 text-right">浏览</th>
              <th className="px-3 py-2.5 text-right">点赞</th>
              <th className="px-3 py-2.5 text-right">评论</th>
              {extraCols.map((col) => (
                <th key={col.key} className="px-3 py-2.5 text-right">{col.label}</th>
              ))}
              <th className="px-3 py-2.5 text-center">趋势</th>
            </tr>
          </thead>
          <tbody>
            {posts.map((post) => {
              const isExpanded = expandedId === post.id;
              const badge = CONTENT_TYPE_BADGE[post.content_type] ?? CONTENT_TYPE_BADGE.text;
              const t = trend(post);

              return (
                <tr
                  key={post.id}
                  className="group border-b border-gray-50 transition hover:bg-gray-50/60"
                >
                  <td className="px-5 py-3">
                    <div className="flex items-start gap-1.5">
                      <button
                        onClick={() => setExpandedId(isExpanded ? null : post.id)}
                        className="mt-0.5 shrink-0 text-gray-400 transition hover:text-gray-600"
                      >
                        {isExpanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
                      </button>
                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5">
                          <span className="max-w-[16rem] truncate font-semibold text-gray-800">
                            {post.title ?? "无标题"}
                          </span>
                          <a
                            href={post.post_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="shrink-0 text-gray-300 opacity-0 transition hover:text-indigo-500 group-hover:opacity-100"
                            title="打开原作品"
                          >
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        </div>
                        {isExpanded && post.body_full && (
                          <div className="mt-2 max-h-40 overflow-y-auto whitespace-pre-wrap rounded-lg bg-gray-50 p-3 text-xs leading-relaxed text-gray-600">
                            {post.body_full}
                          </div>
                        )}
                      </div>
                    </div>
                  </td>
                  <td className="px-3 py-3">
                    <span className={`inline-block rounded-md px-1.5 py-0.5 text-[10px] font-semibold ${badge.cls}`}>
                      {badge.label}
                    </span>
                  </td>
                  <td className="px-3 py-3 text-gray-500">{timeAgo(post.published_at)}</td>
                  <td className="px-3 py-3 text-right font-medium tabular-nums text-gray-700">{formatCount(post.metrics?.views)}</td>
                  <td className="px-3 py-3 text-right font-medium tabular-nums text-gray-700">{formatCount(post.metrics?.likes)}</td>
                  <td className="px-3 py-3 text-right font-medium tabular-nums text-gray-700">{formatCount(post.metrics?.comments)}</td>
                  {extraCols.map((col) => (
                    <td key={col.key} className="px-3 py-3 text-right font-medium tabular-nums text-gray-700">
                      {formatCount(post.metrics?.[col.key] as number | undefined)}
                    </td>
                  ))}
                  <td className={`px-3 py-3 text-center text-[11px] font-medium ${t.cls}`}>{t.label}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {posts.length === 0 && !loading && (
        <div className="px-5 py-12 text-center text-xs text-gray-400">暂无作品数据</div>
      )}

      {loading && posts.length === 0 && (
        <div className="grid gap-2 p-5">
          {[1, 2, 3].map((i) => <div key={i} className="h-10 animate-pulse rounded-lg bg-gray-100" />)}
        </div>
      )}

      {hasMore && !loading && (
        <div className="border-t border-gray-50 px-5 py-2.5 text-center">
          <button onClick={onLoadMore} className="text-xs font-medium text-gray-400 transition hover:text-indigo-600">
            加载更多
          </button>
        </div>
      )}
    </div>
  );
}
