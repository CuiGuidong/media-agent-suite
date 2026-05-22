import { useEffect, useState } from "react";
import type { CreatorWatch, ResolveUrlResponse } from "../lib/api";
import { listCreators, createCreator, resolveCreatorUrl } from "../lib/api";
import { CreatorRail } from "../components/creators/CreatorRail";
import { CreatorSpotlight } from "../components/creators/CreatorSpotlight";
import { AddCreatorModal } from "../components/creators/AddCreatorModal";
import { Loader2, Link2 } from "lucide-react";

export function CreatorsDashboard() {
  const [creators, setCreators] = useState<CreatorWatch[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [inlineUrl, setInlineUrl] = useState("");
  const [inlineResolving, setInlineResolving] = useState(false);

  async function reload() {
    const list = await listCreators();
    setCreators(list);
    if (activeId === null && list.length > 0) setActiveId(list[0].id);
    if (activeId !== null && !list.some((c) => c.id === activeId)) {
      setActiveId(list.length > 0 ? list[0].id : null);
    }
  }

  useEffect(() => {
    setLoading(true);
    reload().catch(() => {}).finally(() => setLoading(false));
  }, []);

  const activeCreator = creators.find((c) => c.id === activeId) ?? null;

  async function handleConfirm(data: ResolveUrlResponse, reason: string, tags: string[]) {
    await createCreator({
      platform_code: data.platform_code,
      nickname: data.nickname ?? "未知",
      profile_url: data.profile_url,
      avatar_url: data.avatar_url ?? undefined,
      bio: data.bio ?? undefined,
      followers: data.followers ?? undefined,
      following: data.following ?? undefined,
      total_likes: data.total_likes ?? undefined,
      reason,
      tags,
    });
    await reload();
  }

  async function handleInlineAdd() {
    if (!inlineUrl.trim()) return;
    setInlineResolving(true);
    try {
      const data = await resolveCreatorUrl(inlineUrl.trim());
      await handleConfirm(data, "", []);
      setInlineUrl("");
    } catch {
      setShowModal(true);
    } finally {
      setInlineResolving(false);
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="flex items-center gap-2 text-sm text-gray-400">
          <Loader2 className="h-4 w-4 animate-spin" />
          加载对标数据...
        </div>
      </div>
    );
  }

  if (creators.length === 0) {
    return (
      <div className="flex min-h-[70vh] flex-col items-center justify-center px-6">
        <div className="max-w-md text-center">
          <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl border border-gray-200 bg-white shadow-sm">
            <Link2 className="h-7 w-7 text-gray-300" />
          </div>
          <h2 className="text-base font-bold text-gray-900">粘贴一个博主链接开始追踪</h2>
          <p className="mt-1.5 text-xs text-gray-500">支持主页链接或作品链接，自动识别平台并采集数据</p>
          <div className="mt-6 flex gap-2">
            <input
              value={inlineUrl}
              onChange={(e) => setInlineUrl(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleInlineAdd()}
              placeholder="https://www.xiaohongshu.com/user/profile/..."
              className="input flex-1"
              disabled={inlineResolving}
            />
            <button onClick={handleInlineAdd} disabled={inlineResolving || !inlineUrl.trim()} className="control-button bg-indigo-600 text-white hover:bg-indigo-700">
              {inlineResolving ? <Loader2 className="h-4 w-4 animate-spin" /> : "开始追踪"}
            </button>
          </div>
          <button onClick={() => setShowModal(true)} className="mt-3 text-xs text-gray-400 transition hover:text-indigo-500">
            或使用高级添加模式
          </button>
        </div>

        <AddCreatorModal open={showModal} onClose={() => setShowModal(false)} onResolve={resolveCreatorUrl} onConfirm={handleConfirm} />
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col">
      <CreatorRail creators={creators} activeId={activeId} onSelect={setActiveId} onAdd={() => setShowModal(true)} />

      {activeCreator ? (
        <CreatorSpotlight creator={activeCreator} />
      ) : (
        <div className="flex flex-1 items-center justify-center text-sm text-gray-400">选择一个博主查看详情</div>
      )}

      <AddCreatorModal open={showModal} onClose={() => setShowModal(false)} onResolve={resolveCreatorUrl} onConfirm={handleConfirm} />
    </div>
  );
}
