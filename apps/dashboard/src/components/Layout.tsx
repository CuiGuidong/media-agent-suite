import { BarChart3, FileText, Gauge, Lightbulb, Radar, Send, TrendingUp } from "lucide-react";
import type { ReactNode } from "react";

const navItems = [
  { id: "overview", label: "今日总览", icon: Gauge },
  { id: "topics", label: "选题池", icon: Lightbulb },
  { id: "content", label: "文案工作台", icon: FileText },
  { id: "publishing", label: "发布队列", icon: Send },
  { id: "metrics", label: "数据复盘", icon: BarChart3 },
  { id: "creators", label: "对标博主", icon: Radar },
  { id: "trending", label: "热点发现", icon: TrendingUp },
] as const;

export type WorkspaceView = (typeof navItems)[number]["id"];

export function Layout({
  activeView,
  onViewChange,
  children,
}: {
  activeView: WorkspaceView;
  onViewChange: (view: WorkspaceView) => void;
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen bg-[#f4f1eb] text-stone-950">
      <aside className="fixed inset-y-0 left-0 hidden w-60 border-r border-stone-300 bg-[#171412] p-4 text-stone-100 lg:block">
        <div className="mb-7 border-b border-stone-700 pb-5">
          <div className="text-[11px] font-semibold uppercase tracking-normal text-[#e0a832]">Media Agent</div>
          <div className="mt-2 text-xl font-semibold leading-tight">自媒体运营工作台</div>
        </div>
        <nav className="space-y-1">
          {navItems.map((item) => (
            <button
              key={item.label}
              className={`flex h-10 w-full items-center gap-3 border px-3 text-left text-sm transition ${
                activeView === item.id
                  ? "border-[#e0a832] bg-stone-900 text-white"
                  : "border-transparent text-stone-300 hover:border-stone-600 hover:bg-stone-900 hover:text-white"
              }`}
              onClick={() => onViewChange(item.id)}
              title={item.label}
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </button>
          ))}
        </nav>
        <div className="absolute bottom-4 left-4 right-4 border border-stone-700 p-3">
          <div className="text-xs text-stone-400">人工确认策略</div>
          <div className="mt-1 text-sm font-medium text-[#e0a832]">发布前停留</div>
        </div>
      </aside>
      <div className="sticky top-0 z-20 flex gap-2 overflow-x-auto border-b border-stone-300 bg-[#171412] px-3 py-2 text-stone-100 lg:hidden">
        {navItems.map((item) => (
          <button
            className={`inline-flex h-9 shrink-0 items-center gap-2 border px-3 text-sm ${
              activeView === item.id ? "border-[#e0a832] bg-stone-900" : "border-stone-700"
            }`}
            key={item.id}
            onClick={() => onViewChange(item.id)}
          >
            <item.icon className="h-4 w-4" />
            {item.label}
          </button>
        ))}
      </div>
      <main className="lg:ml-60">{children}</main>
    </div>
  );
}
