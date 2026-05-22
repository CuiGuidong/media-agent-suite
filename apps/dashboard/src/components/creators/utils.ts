export const PLATFORM_CONFIG: Record<
  string,
  { label: string; color: string; bg: string; icon: string; extraMetrics: { key: string; label: string }[] }
> = {
  xiaohongshu: {
    label: "小红书",
    color: "#ff2442",
    bg: "#fff1f2",
    icon: "📕",
    extraMetrics: [{ key: "favorites", label: "收藏" }],
  },
  bilibili: {
    label: "B站",
    color: "#00aeec",
    bg: "#f0f9ff",
    icon: "📺",
    extraMetrics: [
      { key: "coins", label: "投币" },
      { key: "danmaku", label: "弹幕" },
    ],
  },
  douyin: {
    label: "抖音",
    color: "#111",
    bg: "#f3f4f6",
    icon: "🎵",
    extraMetrics: [{ key: "shares", label: "分享" }],
  },
  zhihu: {
    label: "知乎",
    color: "#0066ff",
    bg: "#eff6ff",
    icon: "📘",
    extraMetrics: [],
  },
  weibo: {
    label: "微博",
    color: "#ff8200",
    bg: "#fff7ed",
    icon: "🟠",
    extraMetrics: [{ key: "reposts", label: "转发" }],
  },
  x: {
    label: "X",
    color: "#111",
    bg: "#f3f4f6",
    icon: "𝕏",
    extraMetrics: [{ key: "bookmarks", label: "收藏" }],
  },
  reddit: {
    label: "Reddit",
    color: "#ff4500",
    bg: "#fff7ed",
    icon: "🤖",
    extraMetrics: [],
  },
};

export function formatCount(n: number | null | undefined): string {
  if (n == null) return "—";
  if (n >= 100000000) return `${(n / 100000000).toFixed(1)}亿`;
  if (n >= 10000) return `${(n / 10000).toFixed(1)}万`;
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`;
  return n.toLocaleString();
}

export function changeIndicator(current: number | null | undefined, previous: number | null | undefined) {
  if (current == null || previous == null) return { text: "—", color: "text-gray-400" };
  const diff = current - previous;
  if (diff === 0) return { text: "—", color: "text-gray-400" };
  if (diff > 0) return { text: `▲${formatCount(diff)}`, color: "text-emerald-600" };
  return { text: `▼${formatCount(Math.abs(diff))}`, color: "text-rose-500" };
}

export function timeAgo(dateStr: string | null | undefined): string {
  if (!dateStr) return "未知";
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "刚刚";
  if (mins < 60) return `${mins}分钟前`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}小时前`;
  const days = Math.floor(hours / 24);
  if (days < 30) return `${days}天前`;
  return `${Math.floor(days / 30)}个月前`;
}

export function detectPlatformFromUrl(url: string): string | null {
  if (/xiaohongshu\.com/.test(url)) return "xiaohongshu";
  if (/bilibili\.com/.test(url)) return "bilibili";
  if (/douyin\.com/.test(url)) return "douyin";
  if (/zhihu\.com/.test(url)) return "zhihu";
  if (/weibo\.(com|cn)/.test(url)) return "weibo";
  if (/(x\.com|twitter\.com)/.test(url)) return "x";
  if (/reddit\.com/.test(url)) return "reddit";
  return null;
}
