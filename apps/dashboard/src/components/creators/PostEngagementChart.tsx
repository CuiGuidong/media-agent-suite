import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from "recharts";
import type { CreatorPost } from "../../lib/api";

export function PostEngagementChart({ posts }: { posts: CreatorPost[] }) {
  const recentPosts = posts.filter((p) => p.metrics).slice(0, 10);

  if (recentPosts.length === 0) {
    return (
      <div className="flex h-52 items-center justify-center rounded-xl border border-gray-100 bg-white text-xs text-gray-400">
        暂无作品互动数据
      </div>
    );
  }

  const data = recentPosts.map((p) => ({
    name: (p.title ?? `#${p.id}`).slice(0, 10),
    likes: p.metrics?.likes ?? 0,
    comments: p.metrics?.comments ?? 0,
    favorites: p.metrics?.favorites ?? 0,
  }));

  return (
    <div className="rounded-xl border border-gray-100 bg-white p-5">
      <h3 className="mb-4 text-xs font-bold uppercase tracking-wider text-gray-400">近期作品互动</h3>
      <div className="h-52">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
            <XAxis
              dataKey="name"
              tick={{ fontSize: 10, fill: "#9ca3af", fontFamily: "var(--font-display)" }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tick={{ fontSize: 10, fill: "#9ca3af", fontFamily: "var(--font-display)" }}
              axisLine={false}
              tickLine={false}
              width={40}
            />
            <Tooltip
              contentStyle={{
                background: "#111827",
                border: "none",
                borderRadius: 8,
                fontSize: 11,
                color: "#f9fafb",
                boxShadow: "0 4px 12px rgba(0,0,0,0.15)",
              }}
            />
            <Legend wrapperStyle={{ fontSize: 10, fontFamily: "var(--font-display)" }} iconSize={8} />
            <Bar dataKey="likes" name="点赞" fill="#6366f1" stackId="a" radius={[0, 0, 0, 0]} />
            <Bar dataKey="comments" name="评论" fill="#a5b4fc" stackId="a" radius={[0, 0, 0, 0]} />
            <Bar dataKey="favorites" name="收藏" fill="#c7d2fe" stackId="a" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
