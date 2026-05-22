import { Loader2, ExternalLink } from "lucide-react";
import { useEffect, useState, useCallback } from "react";
import type { CreatorWatch, CreatorPost, CreatorProfileSnapshot } from "../../lib/api";
import { listCreatorPosts, listCreatorSnapshots, collectCreator } from "../../lib/api";
import { MetricsSummaryCards } from "./MetricsSummaryCards";
import { FollowerGrowthChart } from "./FollowerGrowthChart";
import { PostEngagementChart } from "./PostEngagementChart";
import { CreatorPostsTable } from "./CreatorPostsTable";
import { PLATFORM_CONFIG, timeAgo } from "./utils";

export function CreatorSpotlight({ creator }: { creator: CreatorWatch }) {
  const [snapshots, setSnapshots] = useState<CreatorProfileSnapshot[]>([]);
  const [posts, setPosts] = useState<CreatorPost[]>([]);
  const [postsTotal, setPostsTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [transitioning, setTransitioning] = useState(false);

  const cfg = PLATFORM_CONFIG[creator.platform_code];

  const loadData = useCallback(
    async (pageNum = 1, append = false) => {
      if (pageNum === 1) setLoading(true);
      try {
        const [snaps, postData] = await Promise.all([
          listCreatorSnapshots(creator.id),
          listCreatorPosts(creator.id, pageNum, 20),
        ]);
        setSnapshots(snaps);
        setPosts((prev) => (append ? [...prev, ...postData.items] : postData.items));
        setPostsTotal(postData.total);
        setPage(pageNum);
      } catch {
        // show empty state
      } finally {
        setLoading(false);
      }
    },
    [creator.id],
  );

  useEffect(() => {
    setTransitioning(true);
    const timer = setTimeout(() => {
      loadData(1, false).then(() => setTransitioning(false));
    }, 120);
    return () => clearTimeout(timer);
  }, [creator.id, loadData]);

  async function handleRefresh() {
    setRefreshing(true);
    try {
      await collectCreator(creator.id);
      await loadData(1, false);
    } catch {
      // ignore
    } finally {
      setRefreshing(false);
    }
  }

  const prevSnapshot = snapshots.length >= 2 ? snapshots[snapshots.length - 2] : undefined;

  return (
    <div className={`px-5 py-5 transition-opacity duration-200 lg:px-8 ${transitioning ? "opacity-0" : "opacity-100"}`}>
      {/* Creator header */}
      <div className="mb-5 flex items-start gap-4">
        {creator.avatar_url ? (
          <img src={creator.avatar_url} alt="" className="h-14 w-14 rounded-full object-cover ring-2 ring-gray-100" />
        ) : (
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-gray-100 text-xl font-bold text-gray-400 ring-2 ring-gray-100">
            {creator.nickname[0]}
          </div>
        )}
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2.5">
            <h2 className="text-lg font-extrabold text-gray-900">{creator.nickname}</h2>
            <span
              className="rounded-md px-2 py-0.5 text-[10px] font-bold uppercase"
              style={{ backgroundColor: cfg?.bg ?? "#f3f4f6", color: cfg?.color ?? "#666" }}
            >
              {cfg?.label ?? creator.platform_code}
            </span>
          </div>
          {creator.bio && <p className="mt-1 max-w-xl text-xs text-gray-500">{creator.bio}</p>}
          <div className="mt-1.5 flex items-center gap-4 text-[11px]">
            <a
              href={creator.profile_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 font-medium text-indigo-600 transition hover:text-indigo-800"
            >
              查看主页 <ExternalLink className="h-3 w-3" />
            </a>
            <span className="text-gray-400">上次采集: {timeAgo(creator.last_collected_at)}</span>
          </div>
        </div>
      </div>

      {(loading || refreshing) && (
        <div className="mb-4 flex items-center gap-2 text-xs text-gray-400">
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
          {refreshing ? "正在采集最新数据..." : "加载中..."}
        </div>
      )}

      <div className="mb-5">
        <MetricsSummaryCards creator={creator} prevSnapshot={prevSnapshot} />
      </div>

      <div className="mb-5 grid gap-5 lg:grid-cols-2">
        <FollowerGrowthChart snapshots={snapshots} />
        <PostEngagementChart posts={posts} />
      </div>

      <CreatorPostsTable
        posts={posts}
        platformCode={creator.platform_code}
        loading={loading || refreshing}
        onRefresh={handleRefresh}
        hasMore={posts.length < postsTotal}
        onLoadMore={() => loadData(page + 1, true)}
      />
    </div>
  );
}
