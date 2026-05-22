import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import type { CreatorProfileSnapshot } from "../../lib/api";

export function FollowerGrowthChart({ snapshots }: { snapshots: CreatorProfileSnapshot[] }) {
  if (snapshots.length < 2) {
    return (
      <div className="flex h-52 items-center justify-center rounded-xl border border-gray-100 bg-white text-xs text-gray-400">
        数据积累中，至少需要两次采集...
      </div>
    );
  }

  const data = snapshots.map((s) => ({
    date: new Date(s.collected_at).toLocaleDateString("zh-CN", { month: "2-digit", day: "2-digit" }),
    followers: s.followers ?? 0,
  }));

  return (
    <div className="rounded-xl border border-gray-100 bg-white p-5">
      <h3 className="mb-4 text-xs font-bold uppercase tracking-wider text-gray-400">粉丝增长趋势</h3>
      <div className="h-52">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
            <defs>
              <linearGradient id="followerGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#6366f1" stopOpacity={0.15} />
                <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
              </linearGradient>
            </defs>
            <XAxis
              dataKey="date"
              tick={{ fontSize: 10, fill: "#9ca3af", fontFamily: "var(--font-display)" }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tick={{ fontSize: 10, fill: "#9ca3af", fontFamily: "var(--font-display)" }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v: number) => (v >= 10000 ? `${(v / 10000).toFixed(0)}万` : String(v))}
              width={45}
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
              formatter={(value: number) => [value.toLocaleString(), "粉丝"]}
              labelStyle={{ color: "#9ca3af" }}
            />
            <Area
              type="monotone"
              dataKey="followers"
              stroke="#6366f1"
              strokeWidth={2}
              fill="url(#followerGrad)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
