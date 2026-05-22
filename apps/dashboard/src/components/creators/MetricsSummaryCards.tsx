import type { CreatorWatch } from "../../lib/api";
import { PLATFORM_CONFIG, formatCount, changeIndicator } from "./utils";

export function MetricsSummaryCards({
  creator,
  prevSnapshot,
}: {
  creator: CreatorWatch;
  prevSnapshot?: { followers?: number | null; following?: number | null; total_likes?: number | null };
}) {
  const cfg = PLATFORM_CONFIG[creator.platform_code];

  const engagementRate =
    creator.followers && creator.total_likes && creator.followers > 0
      ? ((creator.total_likes / creator.followers) * 100).toFixed(1) + "%"
      : null;

  const cards = [
    { label: "粉丝", value: creator.followers, change: changeIndicator(creator.followers, prevSnapshot?.followers), accent: false },
    { label: "关注", value: creator.following, change: changeIndicator(creator.following, prevSnapshot?.following), accent: false },
    { label: "获赞", value: creator.total_likes, change: changeIndicator(creator.total_likes, prevSnapshot?.total_likes), accent: false },
    { label: "互动率", value: engagementRate, change: null, accent: true },
  ];

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-xl border border-gray-100 bg-white px-4 py-3.5 transition hover:border-gray-200 hover:shadow-sm"
        >
          <div className="text-[10px] font-semibold uppercase tracking-wider text-gray-400">
            {card.label}
          </div>
          <div className={`metric-number mt-1 text-[22px] font-bold ${card.accent ? "text-indigo-600" : "text-gray-900"}`}>
            {typeof card.value === "string" ? card.value : formatCount(card.value)}
          </div>
          {card.change && card.change.text !== "—" && (
            <div className={`mt-0.5 text-[11px] font-medium ${card.change.color}`}>
              {card.change.text}
            </div>
          )}
        </div>
      ))}

      {/* Platform badge */}
      <div className="col-span-2 flex items-center justify-center rounded-xl border border-gray-100 bg-white sm:col-span-1">
        <div className="flex items-center gap-2 px-4 py-3">
          <span className="text-lg">{cfg?.icon}</span>
          <div>
            <div className="text-[10px] font-semibold uppercase tracking-wider text-gray-400">平台</div>
            <div className="text-sm font-bold" style={{ color: cfg?.color }}>{cfg?.label ?? creator.platform_code}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
