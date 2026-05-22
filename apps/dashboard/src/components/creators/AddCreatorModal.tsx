import { Loader2, X } from "lucide-react";
import { useState } from "react";
import type { ResolveUrlResponse } from "../../lib/api";
import { PLATFORM_CONFIG, formatCount } from "./utils";

export function AddCreatorModal({
  open,
  onClose,
  onResolve,
  onConfirm,
}: {
  open: boolean;
  onClose: () => void;
  onResolve: (url: string) => Promise<ResolveUrlResponse>;
  onConfirm: (data: ResolveUrlResponse, reason: string, tags: string[]) => Promise<void>;
}) {
  const [url, setUrl] = useState("");
  const [resolving, setResolving] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<ResolveUrlResponse | null>(null);
  const [reason, setReason] = useState("");
  const [tags, setTags] = useState("");

  if (!open) return null;

  async function handleResolve() {
    if (!url.trim()) return;
    setError("");
    setResult(null);
    setResolving(true);
    try {
      const data = await onResolve(url.trim());
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "解析失败，请检查链接");
    } finally {
      setResolving(false);
    }
  }

  async function handleConfirm() {
    if (!result) return;
    setSaving(true);
    try {
      await onConfirm(
        result,
        reason,
        tags.split(",").map((t) => t.trim()).filter(Boolean),
      );
      handleClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "创建失败");
    } finally {
      setSaving(false);
    }
  }

  function handleClose() {
    setUrl("");
    setResult(null);
    setError("");
    setReason("");
    setTags("");
    onClose();
  }

  const cfg = result ? PLATFORM_CONFIG[result.platform_code] : null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-xl border border-gray-200 bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-gray-100 px-6 py-4">
          <h2 className="text-sm font-bold text-gray-900">添加对标博主</h2>
          <button onClick={handleClose} className="rounded-md p-1 text-gray-400 transition hover:bg-gray-100 hover:text-gray-600">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid gap-4 px-6 py-5">
          {/* URL input */}
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-gray-500">
              粘贴链接（主页或作品链接均可）
            </label>
            <div className="flex gap-2">
              <input
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleResolve()}
                placeholder="https://www.xiaohongshu.com/user/profile/..."
                className="input flex-1"
                disabled={resolving}
              />
              <button onClick={handleResolve} disabled={resolving || !url.trim()} className="control-button bg-indigo-600 text-white hover:bg-indigo-700">
                {resolving ? <Loader2 className="h-4 w-4 animate-spin" /> : "解析"}
              </button>
            </div>
          </div>

          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-600">
              {error}
            </div>
          )}

          {/* Result preview */}
          {result && (
            <div className="rounded-lg border border-gray-200 bg-gray-50/50 p-4">
              <div className="mb-2.5 flex items-center gap-2">
                <span
                  className="inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[10px] font-bold uppercase"
                  style={{ backgroundColor: cfg?.bg ?? "#f3f4f6", color: cfg?.color ?? "#666" }}
                >
                  {cfg?.icon} {cfg?.label ?? result.platform_code}
                </span>
                <span className="text-[10px] font-semibold text-emerald-600">已识别</span>
              </div>

              <div className="flex items-start gap-3">
                {result.avatar_url ? (
                  <img src={result.avatar_url} alt="" className="h-11 w-11 rounded-full object-cover ring-1 ring-gray-200" />
                ) : (
                  <div className="flex h-11 w-11 items-center justify-center rounded-full bg-gray-200 text-sm font-bold text-gray-400">
                    {(result.nickname ?? "?")[0]}
                  </div>
                )}
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-bold text-gray-900">{result.nickname ?? "未知昵称"}</div>
                  {result.bio && <div className="mt-0.5 line-clamp-2 text-xs text-gray-500">{result.bio}</div>}
                  <div className="mt-2 flex flex-wrap gap-3 text-[11px] font-medium text-gray-600">
                    <span>粉丝 {formatCount(result.followers)}</span>
                    <span>关注 {formatCount(result.following)}</span>
                    <span>获赞 {formatCount(result.total_likes)}</span>
                    {result.posts_count != null && <span>笔记 {formatCount(result.posts_count)}</span>}
                  </div>
                </div>
              </div>
            </div>
          )}

          {result && (
            <>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-gray-500">备注（可选）</label>
                <textarea value={reason} onChange={(e) => setReason(e.target.value)} placeholder="竞品账号，主要看选题和标题结构..." className="textarea" rows={2} />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-gray-500">标签（逗号分隔，可选）</label>
                <input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="穿搭, 竞品" className="input" />
              </div>
            </>
          )}
        </div>

        {result && (
          <div className="flex items-center justify-end gap-2 border-t border-gray-100 px-6 py-4">
            <button onClick={handleClose} className="control-button border border-gray-200 bg-white text-gray-700 hover:bg-gray-50">取消</button>
            <button onClick={handleConfirm} disabled={saving} className="control-button bg-indigo-600 text-white hover:bg-indigo-700">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : "确认添加"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
