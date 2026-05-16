import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowUpRight, Clock3, Flame, Send, ShieldCheck, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { getDashboardOverview, type DashboardOverview } from "../lib/api";

const emptyOverview: DashboardOverview = {
  cards: {
    topics: 0,
    approvedTopics: 0,
    variants: 0,
    publishTasks: 0,
    waitingHumanConfirm: 0,
    posts: 0,
    creators: 0,
    creatorPosts: 0,
  },
  trend: [],
  platformVariants: [],
  topics: [],
  queue: [],
  creatorRadar: [],
};

export function Dashboard() {
  const [overview, setOverview] = useState<DashboardOverview>(emptyOverview);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");

  useEffect(() => {
    getDashboardOverview()
      .then((data) => {
        setOverview(data);
        setState("ready");
      })
      .catch(() => setState("error"));
  }, []);

  const cards = overview.cards;
  const trend = overview.trend.length > 0 ? overview.trend : [{ day: "暂无", views: 0, followers: 0 }];
  const platformBars =
    overview.platformVariants.length > 0 ? overview.platformVariants : [{ platform: "暂无", ready: 0, draft: 0 }];
  const radar =
    overview.creatorRadar.length > 0 ? overview.creatorRadar : [{ subject: "暂无", value: 0 }];

  return (
    <div className="min-h-screen px-4 py-4 sm:px-6 lg:px-8">
      <header className="mb-4 grid gap-4 lg:grid-cols-[1.4fr_0.6fr]">
        <section className="panel p-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="badge">Operation Loop</div>
              <h1 className="mt-3 text-2xl font-semibold tracking-normal sm:text-3xl">自媒体运营驾驶舱</h1>
              <p className="mt-2 max-w-3xl text-sm leading-6 text-stone-600">
                连接真实业务数据库，持续跟踪选题、文案、发布准备、指标快照与对标追踪。
              </p>
              <div className="mt-3 text-xs text-stone-500">
                {state === "loading" && "正在读取真实运营数据"}
                {state === "ready" && "已读取真实运营数据"}
                {state === "error" && "API 暂不可用，当前仅显示空状态"}
              </div>
            </div>
            <button className="inline-flex h-10 items-center gap-2 border border-stone-900 bg-stone-950 px-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#b83b2f]">
              <Sparkles className="h-4 w-4" />
              新建选题
            </button>
          </div>
        </section>
        <section className="panel grid grid-cols-2 divide-x divide-stone-300">
          <div className="p-4">
            <div className="text-xs text-stone-500">今日待办</div>
            <div className="metric-number mt-2 text-4xl">{cards.publishTasks}</div>
          </div>
          <div className="p-4">
            <div className="text-xs text-stone-500">等待确认</div>
            <div className="metric-number mt-2 text-4xl text-[#b83b2f]">{cards.waitingHumanConfirm}</div>
          </div>
        </section>
      </header>

      <section className="mb-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {[
          ["选题池", String(cards.topics), `${cards.approvedTopics} 个已批准`, Flame, "text-[#b83b2f]"],
          ["文案版本", String(cards.variants), "平台版本总量", Sparkles, "text-[#1f8f84]"],
          ["监控作品", String(cards.posts), "持续追加快照", ArrowUpRight, "text-[#3569a8]"],
          ["对标博主", String(cards.creators), `${cards.creatorPosts} 条作品`, ShieldCheck, "text-[#956b00]"],
        ].map(([label, value, detail, Icon, color]) => (
          <div className="panel flex min-h-28 items-center justify-between p-4" key={label as string}>
            <div>
              <div className="text-xs font-semibold uppercase tracking-normal text-stone-500">{label as string}</div>
              <div className="metric-number mt-2 text-4xl">{value as string}</div>
              <div className="mt-1 text-xs text-stone-500">{detail as string}</div>
            </div>
            <Icon className={`h-6 w-6 ${color as string}`} />
          </div>
        ))}
      </section>

      <main className="grid gap-4 xl:grid-cols-[1.25fr_0.75fr]">
        <section className="panel p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold">近 7 天增长曲线</h2>
              <p className="text-xs text-stone-500">作品浏览与粉丝增量</p>
            </div>
            <span className="badge">MetricSnapshot</span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trend} margin={{ left: -18, right: 8, top: 12, bottom: 0 }}>
                <defs>
                  <linearGradient id="viewsFill" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0%" stopColor="#1f8f84" stopOpacity={0.26} />
                    <stop offset="100%" stopColor="#1f8f84" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#d6d0c5" strokeDasharray="2 4" />
                <XAxis dataKey="day" tickLine={false} axisLine={false} />
                <YAxis tickLine={false} axisLine={false} />
                <Tooltip />
                <Area type="monotone" dataKey="views" stroke="#1f8f84" strokeWidth={2} fill="url(#viewsFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="panel p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold">发布队列</h2>
            <Send className="h-4 w-4 text-[#b83b2f]" />
          </div>
          <div className="divide-y divide-stone-200">
              {overview.queue.map((item) => (
              <div className="grid grid-cols-[72px_1fr_52px] items-center gap-3 py-3 text-sm" key={`${item.platform}-${item.time}`}>
                <div className="font-semibold">{item.platform}</div>
                <div>
                  <div>{item.kind}</div>
                  <div className="text-xs text-stone-500">{item.status}</div>
                </div>
                <div className="flex items-center gap-1 text-xs text-stone-500">
                  <Clock3 className="h-3.5 w-3.5" />
                  {item.time}
                </div>
              </div>
            ))}
            {overview.queue.length === 0 && <div className="py-8 text-sm text-stone-500">暂无发布任务</div>}
          </div>
        </section>

        <section className="grid gap-4 md:grid-cols-2 xl:col-span-2">
          <div className="panel p-4">
            <h2 className="mb-3 text-base font-semibold">选题池</h2>
            <div className="grid gap-2">
              {overview.topics.map((topic) => (
                <div className="grid grid-cols-[92px_1fr_64px] items-center gap-3 border border-stone-200 bg-white px-3 py-2 text-sm" key={topic.title}>
                  <span className="text-xs font-semibold uppercase tracking-normal text-[#b83b2f]">{topic.status}</span>
                  <span className="truncate">{topic.title}</span>
                  <span className="text-right text-xs text-stone-500">{topic.platform}</span>
                </div>
              ))}
              {overview.topics.length === 0 && <div className="border border-stone-200 bg-white px-3 py-6 text-sm text-stone-500">暂无选题</div>}
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="panel p-4">
              <h2 className="mb-3 text-base font-semibold">平台版本</h2>
              <div className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={platformBars} margin={{ left: -22, right: 0, top: 8, bottom: 0 }}>
                    <CartesianGrid stroke="#ded8ce" vertical={false} />
                    <XAxis dataKey="platform" tickLine={false} axisLine={false} />
                    <YAxis tickLine={false} axisLine={false} />
                    <Tooltip />
                    <Bar dataKey="draft" stackId="a" fill="#3569a8" />
                    <Bar dataKey="ready" stackId="a" fill="#e0a832" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="panel p-4">
              <h2 className="mb-3 text-base font-semibold">对标博主雷达</h2>
              <div className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={radar}>
                    <PolarGrid stroke="#d6d0c5" />
                    <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
                    <Radar dataKey="value" stroke="#b83b2f" fill="#b83b2f" fillOpacity={0.2} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
