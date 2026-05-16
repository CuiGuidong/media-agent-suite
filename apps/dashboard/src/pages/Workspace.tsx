import { Activity, CheckCircle2, Database, FilePlus2, Play, Plus, RefreshCw } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import type { WorkspaceView } from "../components/Layout";
import {
  collectCreator,
  collectPostMetrics,
  createCreator,
  createDraft,
  createPublishTask,
  createTopic,
  createVariant,
  listAccounts,
  listCreatorPosts,
  listCreators,
  listDrafts,
  listPostMetrics,
  listPublishedPosts,
  listPublishTasks,
  listTopics,
  listVariants,
  preparePublishTask,
  updateTopicStatus,
  updateVariantStatus,
  type Account,
  type CreatorPost,
  type CreatorWatch,
  type Draft,
  type MetricSnapshot,
  type PublishedPost,
  type PublishTask,
  type Topic,
  type Variant,
} from "../lib/api";

const platforms = ["xiaohongshu", "bilibili", "douyin", "zhihu", "reddit", "weibo", "x"];

function useWorkspaceData() {
  const [topics, setTopics] = useState<Topic[]>([]);
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [variants, setVariants] = useState<Variant[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [tasks, setTasks] = useState<PublishTask[]>([]);
  const [posts, setPosts] = useState<PublishedPost[]>([]);
  const [creators, setCreators] = useState<CreatorWatch[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("正在读取运营数据");

  const refresh = async () => {
    setLoading(true);
    const [topicRows, draftRows, variantRows, accountRows, taskRows, postRows, creatorRows] = await Promise.all([
      listTopics(),
      listDrafts(),
      listVariants(),
      listAccounts(),
      listPublishTasks(),
      listPublishedPosts(),
      listCreators(),
    ]);
    setTopics(topicRows);
    setDrafts(draftRows);
    setVariants(variantRows);
    setAccounts(accountRows);
    setTasks(taskRows);
    setPosts(postRows);
    setCreators(creatorRows);
    setLoading(false);
    setMessage("已同步真实运营数据");
  };

  useEffect(() => {
    refresh().catch((error) => {
      setLoading(false);
      setMessage(error instanceof Error ? error.message : "API 暂不可用");
    });
  }, []);

  return {
    topics,
    drafts,
    variants,
    accounts,
    tasks,
    posts,
    creators,
    loading,
    message,
    refresh,
  };
}

function Header({ title, detail, onRefresh, loading }: { title: string; detail: string; onRefresh: () => void; loading: boolean }) {
  return (
    <header className="mb-4 flex flex-wrap items-center justify-between gap-3">
      <div>
        <div className="badge">Operator Console</div>
        <h1 className="mt-2 text-2xl font-semibold sm:text-3xl">{title}</h1>
        <p className="mt-1 text-sm text-stone-600">{detail}</p>
      </div>
      <button className="control-button bg-stone-950 text-white" onClick={onRefresh} disabled={loading}>
        <RefreshCw className="h-4 w-4" />
        刷新
      </button>
    </header>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="grid gap-1 text-sm">
      <span className="text-xs font-semibold text-stone-500">{label}</span>
      {children}
    </label>
  );
}

function Empty({ text }: { text: string }) {
  return <div className="border border-dashed border-stone-300 bg-white px-3 py-8 text-center text-sm text-stone-500">{text}</div>;
}

type OperationalView = Exclude<WorkspaceView, "overview">;

export function Workspace({ view }: { view: OperationalView }) {
  const data = useWorkspaceData();
  const [selectedTopic, setSelectedTopic] = useState<number | "">("");
  const [selectedDraft, setSelectedDraft] = useState<number | "">("");
  const [selectedPost, setSelectedPost] = useState<number | "">("");
  const [selectedCreator, setSelectedCreator] = useState<number | "">("");
  const [selectedPublishVariant, setSelectedPublishVariant] = useState<number | "">("");
  const [snapshots, setSnapshots] = useState<MetricSnapshot[]>([]);
  const [creatorPosts, setCreatorPosts] = useState<CreatorPost[]>([]);
  const [actionMessage, setActionMessage] = useState("");

  const approvedVariants = data.variants.filter((item) => item.status === "approved");
  const selectedVariant = data.variants.find((item) => item.id === selectedPublishVariant);
  const publishAccounts = selectedVariant
    ? data.accounts.filter((account) => account.platformCode === selectedVariant.platform_code)
    : data.accounts;
  const draftOptions = useMemo(
    () => data.drafts.filter((draft) => !selectedTopic || draft.topic_id === selectedTopic),
    [data.drafts, selectedTopic],
  );

  async function runAction(action: () => Promise<unknown>, done = "操作已完成") {
    setActionMessage("正在执行...");
    await action();
    await data.refresh();
    setActionMessage(done);
  }

  async function submitTopic(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await runAction(
      () =>
        createTopic({
          title: String(form.get("title") || ""),
          target_audience: String(form.get("audience") || ""),
          source_url: String(form.get("sourceUrl") || ""),
          angle: String(form.get("angle") || ""),
        }),
      "选题已进入池子",
    );
    event.currentTarget.reset();
  }

  async function submitDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedTopic) return;
    const form = new FormData(event.currentTarget);
    await runAction(
      () => createDraft(Number(selectedTopic), { outline: String(form.get("outline") || ""), draft_text: String(form.get("draft") || "") }),
      "草稿已创建",
    );
    event.currentTarget.reset();
  }

  async function submitVariant(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedDraft) return;
    const form = new FormData(event.currentTarget);
    await runAction(
      () =>
        createVariant(Number(selectedDraft), {
          platform_code: String(form.get("platform") || "xiaohongshu"),
          title: String(form.get("title") || ""),
          body: String(form.get("body") || ""),
          tags: String(form.get("tags") || "")
            .split(",")
            .map((item) => item.trim())
            .filter(Boolean),
        }),
      "平台版本已生成",
    );
    event.currentTarget.reset();
  }

  async function submitTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await runAction(
      () => createPublishTask({ content_variant_id: Number(form.get("variantId")), account_id: Number(form.get("accountId")) }),
      "发布任务已创建",
    );
  }

  async function loadSnapshots(postId: number) {
    setSelectedPost(postId);
    setSnapshots(await listPostMetrics(postId));
  }

  async function loadCreatorPosts(creatorId: number) {
    setSelectedCreator(creatorId);
    setCreatorPosts(await listCreatorPosts(creatorId));
  }

  const titles = {
    topics: ["选题池", "把热点、对标素材和人工灵感沉淀为可评估选题。"],
    content: ["文案工作台", "围绕选题生成草稿，并拆成不同平台版本。"],
    publishing: ["发布队列", "创建发布准备任务，最终发布动作仍由人工确认。"],
    metrics: ["数据复盘", "按作品追加指标快照，观察内容表现变化。"],
    creators: ["对标博主", "维护竞品账号，拉取主页与近期作品信号。"],
    trending: ["热点发现", "全网热点采集与关键词监控。"],
  }[view] ?? ["工作台", "完整运营闭环"];

  return (
    <div className="min-h-screen px-4 py-4 sm:px-6 lg:px-8">
      <Header title={titles[0]} detail={titles[1]} onRefresh={data.refresh} loading={data.loading} />
      <div className="mb-4 flex flex-wrap items-center gap-2 text-xs text-stone-500">
        <span className="badge">{data.message}</span>
        {actionMessage && <span className="badge">{actionMessage}</span>}
      </div>

      {view === "topics" && (
        <section className="grid gap-4 xl:grid-cols-[0.45fr_0.55fr]">
          <form className="panel grid gap-3 p-4" onSubmit={submitTopic}>
            <h2 className="text-base font-semibold">新建选题</h2>
            <Field label="标题"><input className="input" name="title" required /></Field>
            <Field label="目标受众"><input className="input" name="audience" /></Field>
            <Field label="来源 URL"><input className="input" name="sourceUrl" /></Field>
            <Field label="切入角度"><textarea className="textarea" name="angle" rows={5} /></Field>
            <button className="control-button bg-stone-950 text-white"><Plus className="h-4 w-4" />入池</button>
          </form>
          <div className="panel p-4">
            <h2 className="mb-3 text-base font-semibold">选题列表</h2>
            <div className="grid gap-2">
              {data.topics.map((topic) => (
                <div className="row-card" key={topic.id}>
                  <div className="min-w-0">
                    <div className="truncate font-semibold">{topic.title}</div>
                    <div className="mt-1 text-xs text-stone-500">{topic.status} · {topic.target_audience || "未设受众"}</div>
                  </div>
                  <div className="flex gap-2">
                    <button className="icon-button" onClick={() => runAction(() => updateTopicStatus(topic.id, "approved"), "选题已批准")} title="批准">
                      <CheckCircle2 className="h-4 w-4" />
                    </button>
                    <button className="icon-button" onClick={() => runAction(() => updateTopicStatus(topic.id, "archived"), "选题已归档")} title="归档">
                      <Database className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
              {data.topics.length === 0 && <Empty text="暂无选题" />}
            </div>
          </div>
        </section>
      )}

      {view === "content" && (
        <section className="grid gap-4 xl:grid-cols-2">
          <form className="panel grid gap-3 p-4" onSubmit={submitDraft}>
            <h2 className="text-base font-semibold">创建草稿</h2>
            <Field label="关联选题">
              <select className="input" value={selectedTopic} onChange={(event) => setSelectedTopic(Number(event.target.value) || "")} required>
                <option value="">选择选题</option>
                {data.topics.map((topic) => <option value={topic.id} key={topic.id}>{topic.title}</option>)}
              </select>
            </Field>
            <Field label="大纲"><input className="input" name="outline" /></Field>
            <Field label="草稿正文"><textarea className="textarea" name="draft" rows={8} /></Field>
            <button className="control-button bg-stone-950 text-white"><FilePlus2 className="h-4 w-4" />创建草稿</button>
          </form>

          <form className="panel grid gap-3 p-4" onSubmit={submitVariant}>
            <h2 className="text-base font-semibold">生成平台版本</h2>
            <Field label="草稿">
              <select className="input" value={selectedDraft} onChange={(event) => setSelectedDraft(Number(event.target.value) || "")} required>
                <option value="">选择草稿</option>
                {draftOptions.map((draft) => <option value={draft.id} key={draft.id}>{draft.outline || `草稿 #${draft.id}`}</option>)}
              </select>
            </Field>
            <Field label="平台">
              <select className="input" name="platform">{platforms.map((item) => <option key={item}>{item}</option>)}</select>
            </Field>
            <Field label="标题"><input className="input" name="title" required /></Field>
            <Field label="正文"><textarea className="textarea" name="body" rows={6} required /></Field>
            <Field label="标签，逗号分隔"><input className="input" name="tags" /></Field>
            <button className="control-button bg-stone-950 text-white"><Plus className="h-4 w-4" />生成版本</button>
          </form>

          <div className="panel p-4 xl:col-span-2">
            <h2 className="mb-3 text-base font-semibold">平台版本</h2>
            <div className="grid gap-2 lg:grid-cols-2">
              {data.variants.map((variant) => (
                <div className="row-card" key={variant.id}>
                  <div className="min-w-0">
                    <div className="truncate font-semibold">{variant.title}</div>
                    <div className="text-xs text-stone-500">{variant.platform_code} · {variant.status}</div>
                  </div>
                  <button className="control-button" onClick={() => runAction(() => updateVariantStatus(variant.id, "approved"), "版本已批准")}>批准</button>
                </div>
              ))}
              {data.variants.length === 0 && <Empty text="暂无平台版本" />}
            </div>
          </div>
        </section>
      )}

      {view === "publishing" && (
        <section className="grid gap-4 xl:grid-cols-[0.42fr_0.58fr]">
          <form className="panel grid gap-3 p-4" onSubmit={submitTask}>
            <h2 className="text-base font-semibold">创建发布准备任务</h2>
            <Field label="已批准版本">
              <select
                className="input"
                name="variantId"
                required
                value={selectedPublishVariant}
                onChange={(event) => setSelectedPublishVariant(Number(event.target.value) || "")}
              >
                <option value="">选择版本</option>
                {approvedVariants.map((variant) => <option value={variant.id} key={variant.id}>{variant.platform_code} · {variant.title}</option>)}
              </select>
            </Field>
            <Field label="账号">
              <select className="input" name="accountId" required>
                {publishAccounts.map((account) => <option value={account.id} key={account.id}>{account.platformCode} · {account.displayName}</option>)}
              </select>
            </Field>
            <div className="text-xs leading-5 text-stone-500">准备发布会调用 browser-bridge，但最终发布仍停在人确认前。</div>
            <button className="control-button bg-stone-950 text-white"><Plus className="h-4 w-4" />创建任务</button>
          </form>
          <div className="panel p-4">
            <h2 className="mb-3 text-base font-semibold">任务队列</h2>
            <div className="grid gap-2">
              {data.tasks.map((task) => (
                <div className="row-card" key={task.id}>
                  <div>
                    <div className="font-semibold">#{task.id} · {task.platform_code}</div>
                    <div className="text-xs text-stone-500">variant {task.content_variant_id} · {task.status}</div>
                  </div>
                  <button
                    className="icon-button"
                    disabled={task.platform_code !== "xiaohongshu"}
                    onClick={() => runAction(() => preparePublishTask(task.id), "已准备，等待人工确认")}
                    title={task.platform_code === "xiaohongshu" ? "准备发布" : "该平台暂未开放准备发布"}
                  >
                    <Play className="h-4 w-4" />
                  </button>
                </div>
              ))}
              {data.tasks.length === 0 && <Empty text="暂无发布任务" />}
            </div>
          </div>
        </section>
      )}

      {view === "metrics" && (
        <section className="grid gap-4 xl:grid-cols-[0.42fr_0.58fr]">
          <div className="panel p-4">
            <h2 className="mb-3 text-base font-semibold">监控作品</h2>
            <div className="grid gap-2">
              {data.posts.map((post) => (
                <button className={`row-card text-left ${selectedPost === post.id ? "border-[#b83b2f]" : ""}`} key={post.id} onClick={() => loadSnapshots(post.id)}>
                  <div className="min-w-0">
                    <div className="truncate font-semibold">{post.title || post.postUrl}</div>
                    <div className="text-xs text-stone-500">{post.platformCode} · {post.status}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>
          <div className="panel p-4">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-base font-semibold">指标快照</h2>
              <button className="control-button" disabled={!selectedPost} onClick={() => selectedPost && runAction(() => collectPostMetrics(Number(selectedPost)), "指标已追加")}>
                <Activity className="h-4 w-4" />采集
              </button>
            </div>
            <div className="grid gap-2">
              {snapshots.map((snapshot) => (
                <div className="grid grid-cols-5 gap-2 border border-stone-200 bg-white px-3 py-2 text-sm" key={snapshot.id}>
                  <span>{new Date(snapshot.collected_at).toLocaleDateString()}</span>
                  <span>浏览 {snapshot.views ?? "-"}</span>
                  <span>赞 {snapshot.likes ?? "-"}</span>
                  <span>评 {snapshot.comments ?? "-"}</span>
                  <span>藏 {snapshot.favorites ?? "-"}</span>
                </div>
              ))}
              {snapshots.length === 0 && <Empty text="选择作品查看快照" />}
            </div>
          </div>
        </section>
      )}

      {view === "creators" && (
        <section className="grid gap-4 xl:grid-cols-[0.38fr_0.62fr]">
          <form className="panel grid gap-3 p-4" onSubmit={async (event) => {
            event.preventDefault();
            const form = new FormData(event.currentTarget);
            await runAction(() => createCreator({
              platform_code: String(form.get("platform") || "bilibili"),
              nickname: String(form.get("nickname") || ""),
              profile_url: String(form.get("profileUrl") || ""),
              reason: String(form.get("reason") || ""),
              tags: String(form.get("tags") || "").split(",").map((item) => item.trim()).filter(Boolean),
            }), "对标账号已创建");
            event.currentTarget.reset();
          }}>
            <h2 className="text-base font-semibold">新增对标账号</h2>
            <Field label="平台"><select className="input" name="platform">{platforms.map((item) => <option key={item}>{item}</option>)}</select></Field>
            <Field label="昵称"><input className="input" name="nickname" required /></Field>
            <Field label="主页 URL"><input className="input" name="profileUrl" required /></Field>
            <Field label="关注原因"><textarea className="textarea" name="reason" rows={3} /></Field>
            <Field label="标签，逗号分隔"><input className="input" name="tags" /></Field>
            <button className="control-button bg-stone-950 text-white"><Plus className="h-4 w-4" />加入追踪</button>
          </form>
          <div className="panel p-4">
            <h2 className="mb-3 text-base font-semibold">对标列表</h2>
            <div className="grid gap-2">
              {data.creators.map((creator) => (
                <div className="row-card" key={creator.id}>
                  <button className="min-w-0 text-left" onClick={() => loadCreatorPosts(creator.id)}>
                    <div className="truncate font-semibold">{creator.nickname}</div>
                    <div className="text-xs text-stone-500">{creator.platform_code} · {creator.status}</div>
                  </button>
                  <button className="control-button" onClick={() => runAction(() => collectCreator(creator.id), "已采集对标数据")}>采集</button>
                </div>
              ))}
            </div>
            <h3 className="mb-2 mt-5 text-sm font-semibold">近期作品</h3>
            <div className="grid gap-2">
              {creatorPosts.map((post) => (
                <a className="row-card" href={post.post_url} target="_blank" rel="noreferrer" key={post.id}>
                  <div className="min-w-0">
                    <div className="truncate font-semibold">{post.title || post.post_url}</div>
                    <div className="truncate text-xs text-stone-500">{post.body_excerpt || "暂无摘要"}</div>
                  </div>
                </a>
              ))}
              {creatorPosts.length === 0 && <Empty text="选择对标账号查看作品" />}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
