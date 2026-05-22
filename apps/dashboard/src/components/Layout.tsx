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
    <div className="min-h-screen bg-[#fafbfc] text-gray-900">
      <aside className="fixed inset-y-0 left-0 hidden w-60 border-r border-gray-200/60 bg-white p-4 text-gray-800 shadow-sm lg:block">
        <div className="mb-7 border-b border-gray-100 pb-5">
          <div className="text-[11px] font-bold uppercase tracking-wider text-indigo-600">Media Agent</div>
          <div className="mt-2 text-lg font-extrabold leading-tight text-gray-900">自媒体运营工作台</div>
        </div>
        <nav className="space-y-0.5">
          {navItems.map((item) => (
            <button
              key={item.label}
              className={`flex h-9 w-full items-center gap-3 rounded-lg px-3 text-left text-sm font-medium transition ${
                activeView === item.id
                  ? "bg-indigo-50 text-indigo-700"
                  : "text-gray-500 hover:bg-gray-50 hover:text-gray-800"
              }`}
              onClick={() => onViewChange(item.id)}
              title={item.label}
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </button>
          ))}
        </nav>
        <div className="absolute bottom-4 left-4 right-4 rounded-lg border border-gray-100 bg-gray-50 p-3">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-gray-400">人工确认策略</div>
          <div className="mt-1 text-sm font-bold text-indigo-600">发布前停留</div>
        </div>
      </aside>
      <div className="sticky top-0 z-20 flex gap-1.5 overflow-x-auto border-b border-gray-200 bg-white px-3 py-2 shadow-sm lg:hidden">
        {navItems.map((item) => (
          <button
            className={`inline-flex h-8 shrink-0 items-center gap-1.5 rounded-lg px-2.5 text-xs font-medium transition ${
              activeView === item.id ? "bg-indigo-50 text-indigo-700" : "text-gray-500 hover:bg-gray-50"
            }`}
            key={item.id}
            onClick={() => onViewChange(item.id)}
          >
            <item.icon className="h-3.5 w-3.5" />
            {item.label}
          </button>
        ))}
      </div>
      <main className="lg:ml-60">{children}</main>
    </div>
  );
}
