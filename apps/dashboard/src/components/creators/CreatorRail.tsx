import { Plus, Search } from "lucide-react";
import { useMemo, useState } from "react";
import type { CreatorWatch } from "../../lib/api";
import { formatCount, changeIndicator, PLATFORM_CONFIG } from "./utils";

type SortMode = "recent" | "followers_desc" | "followers_asc" | "added";

export function CreatorRail({
  creators,
  activeId,
  onSelect,
  onAdd,
}: {
  creators: CreatorWatch[];
  activeId: number | null;
  onSelect: (id: number) => void;
  onAdd: () => void;
}) {
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<SortMode>("recent");
  const [platformFilter, setPlatformFilter] = useState<string>("");

  const filtered = useMemo(() => {
    let list = creators.filter((c) => c.status === "active");

    if (search) {
      const q = search.toLowerCase();
      list = list.filter(
        (c) =>
          c.nickname.toLowerCase().includes(q) ||
          c.platform_code.includes(q) ||
          (c.tags ?? []).some((t) => t.toLowerCase().includes(q)),
      );
    }

    if (platformFilter) {
      list = list.filter((c) => c.platform_code === platformFilter);
    }

    switch (sort) {
      case "followers_desc":
        list.sort((a, b) => (b.followers ?? 0) - (a.followers ?? 0));
        break;
      case "followers_asc":
        list.sort((a, b) => (a.followers ?? 0) - (b.followers ?? 0));
        break;
      case "added":
        list.sort((a, b) => (b.id ?? 0) - (a.id ?? 0));
        break;
      case "recent":
      default:
        list.sort((a, b) => {
          const ta = a.last_collected_at ? new Date(a.last_collected_at).getTime() : 0;
          const tb = b.last_collected_at ? new Date(b.last_collected_at).getTime() : 0;
          return tb - ta;
        });
    }

    return list;
  }, [creators, search, sort, platformFilter]);

  const platforms = useMemo(() => [...new Set(creators.map((c) => c.platform_code))], [creators]);

  const selectClass =
    "h-8 rounded-lg border border-gray-200 bg-white px-2.5 text-xs text-gray-600 outline-none transition focus:border-indigo-400 focus:ring-2 focus:ring-indigo-50";

  return (
    <div className="border-b bg-white px-5 py-3" style={{ borderColor: "var(--c-border)" }}>
      {/* Controls */}
      <div className="mb-2.5 flex flex-wrap items-center gap-2">
        <div className="relative flex-1 sm:max-w-[200px]">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-gray-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="搜索博主..."
            className="h-8 w-full rounded-lg border border-gray-200 bg-gray-50/50 pl-8 pr-2.5 text-xs text-gray-700 outline-none transition placeholder:text-gray-400 focus:border-indigo-400 focus:bg-white focus:ring-2 focus:ring-indigo-50"
          />
        </div>
        <select value={sort} onChange={(e) => setSort(e.target.value as SortMode)} className={selectClass}>
          <option value="recent">最新动态</option>
          <option value="followers_desc">粉丝量 高→低</option>
          <option value="followers_asc">粉丝量 低→高</option>
          <option value="added">最近添加</option>
        </select>
        <select value={platformFilter} onChange={(e) => setPlatformFilter(e.target.value)} className={selectClass}>
          <option value="">全部平台</option>
          {platforms.map((p) => (
            <option key={p} value={p}>
              {PLATFORM_CONFIG[p]?.label ?? p}
            </option>
          ))}
        </select>
      </div>

      {/* Creator strip */}
      <div className="flex items-center gap-2 overflow-x-auto pb-0.5 scrollbar-none">
        {filtered.map((creator) => {
          const isActive = creator.id === activeId;
          const cfg = PLATFORM_CONFIG[creator.platform_code];
          const change = changeIndicator(creator.followers, null);

          return (
            <button
              key={creator.id}
              onClick={() => onSelect(creator.id)}
              className={`flex shrink-0 items-center gap-2.5 rounded-lg border px-3 py-2 transition-all ${
                isActive
                  ? "border-indigo-300 bg-indigo-50/80 shadow-sm ring-1 ring-indigo-200"
                  : "border-transparent bg-gray-50 hover:border-gray-200 hover:bg-white hover:shadow-sm"
              }`}
            >
              {creator.avatar_url ? (
                <img
                  src={creator.avatar_url}
                  alt=""
                  className={`h-8 w-8 rounded-full object-cover ${isActive ? "ring-2 ring-indigo-300" : "ring-1 ring-gray-200"}`}
                />
              ) : (
                <div
                  className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-semibold ${
                    isActive ? "bg-indigo-100 text-indigo-600 ring-2 ring-indigo-300" : "bg-gray-100 text-gray-500"
                  }`}
                >
                  {creator.nickname[0]}
                </div>
              )}
              <div className="min-w-0 text-left">
                <div
                  className={`max-w-[7rem] truncate text-xs font-semibold ${
                    isActive ? "text-indigo-900" : "text-gray-800"
                  }`}
                >
                  {creator.nickname}
                </div>
                <div className="mt-0.5 flex items-center gap-1.5 text-[10px] leading-none">
                  <span className="font-medium" style={{ color: cfg?.color ?? "#888" }}>
                    {cfg?.label ?? creator.platform_code}
                  </span>
                  <span className="text-gray-400">{formatCount(creator.followers)}</span>
                  {creator.followers != null && (
                    <span className={`font-medium ${change.color}`}>{change.text}</span>
                  )}
                </div>
              </div>
            </button>
          );
        })}

        <button
          onClick={onAdd}
          className="flex shrink-0 items-center gap-1.5 rounded-lg border border-dashed border-gray-300 px-3 py-2 text-xs font-medium text-gray-400 transition hover:border-indigo-300 hover:text-indigo-500"
        >
          <Plus className="h-3.5 w-3.5" />
          添加
        </button>
      </div>
    </div>
  );
}
