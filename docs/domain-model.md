# 领域模型

共 16 张表。

## Platform

平台：id、code、name、base_url、enabled。

## Account

自己的账号：platform_id、display_name、profile_url、status、content_positioning、allow_prepare_publish、allow_auto_publish。

不保存平台密码。

## Topic

选题：title、source_type、source_url、target_audience、angle、platform_fit、heat_score、value_score、status、notes。

状态：idea → evaluating → approved → drafting → ready_to_publish → published → archived。

## ContentDraft

内容草稿：topic_id、outline、draft_text、revision_text、status、created_by。

## ContentVariant

平台版本：draft_id、platform_code、title、body、tags、cover_suggestion、image_suggestions、status。

状态：draft → reviewing → approved → queued → published → abandoned。

## PublishTask

发布任务：content_variant_id、account_id、platform_code、scheduled_at、status、bridge_request、bridge_response、error_message。

状态：created → preparing → waiting_human_confirm → published → failed → cancelled。

## PublishedPost

已发布作品：publish_task_id、platform_code、account_id、post_url、external_post_id、published_at、title、status。

## MetricSnapshot

指标快照：published_post_id、collected_at、views、likes、comments、shares、favorites、followers、raw_payload。

原则：只能新增，不覆盖历史。

## CreatorWatch

对标博主：platform_code、nickname、avatar_url、bio、profile_url、followers、following、total_likes、reason、tags、status、last_collected_at、created_at。

followers/following/total_likes 是反范式字段，每次采集时从最新快照同步。

## CreatorProfileSnapshot

对标博主主页指标快照：creator_watch_id、collected_at、followers、following、total_likes、posts_count、raw_payload。

原则：只能新增，不覆盖历史。用于绘制粉丝增长曲线。

## CreatorPost

对标博主作品：creator_watch_id、platform_code、post_url、title、body_excerpt、content_type、body_full、published_at、metrics、raw_payload、collected_at。

content_type 取值：text、image、video、mixed。body_full 存完整正文。按 post_url + creator_watch_id 去重。

## CreatorPostSnapshot

对标博主作品互动快照：creator_post_id、collected_at、views、likes、comments、shares、favorites、raw_payload。

原则：只能新增，不覆盖历史。用于分析单篇作品互动趋势。

## OperationLog

操作日志：actor、action、target_type、target_id、result、detail、created_at。

## TrendingItem

热点条目：platform_code、external_id、title、url、snippet、raw_data、mode、keyword、ai_category、ai_score、ai_summary、topic_id、collected_at、created_at。

mode 取值：global（平台热榜）、keyword（关键词搜索）。按 (platform_code, external_id) 去重。

## TrendingCategory

热点分类：name、keywords、is_active、auto_create_topic、top_n、score_threshold。

控制哪些分类在自动采集后自动创建选题。

## TrendingKeyword

热点搜索关键词：keyword、is_active。

用于热点发现的关键词搜索模式。
