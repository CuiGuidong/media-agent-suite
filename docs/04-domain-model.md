# 04 领域模型

## Platform

平台：id、code、name、base_url、enabled。

## Account

自己的账号：platform_id、display_name、profile_url、status、content_positioning、allow_prepare_publish、allow_auto_publish。

不保存平台密码。

## Topic

选题：title、source_type、source_url、target_audience、angle、platform_fit、heat_score、value_score、status、notes。

## ContentDraft

内容草稿：topic_id、outline、draft_text、revision_text、status、created_by。

## ContentVariant

平台版本：draft_id、platform_code、title、body、tags、cover_suggestion、image_suggestions、status。

## PublishTask

发布任务：content_variant_id、account_id、platform_code、scheduled_at、status、bridge_request、bridge_response、error_message。

状态：created、preparing、waiting_human_confirm、published、failed、cancelled。

## PublishedPost

已发布作品：publish_task_id、platform_code、account_id、post_url、external_post_id、published_at、title、status。

## MetricSnapshot

指标快照：published_post_id、collected_at、views、likes、comments、shares、favorites、followers、raw_payload。

原则：只能新增，不覆盖历史。

## CreatorWatch

对标博主：platform_code、nickname、profile_url、reason、tags、status、last_collected_at。

## CreatorPost

对标博主作品：creator_watch_id、platform_code、post_url、title、body_excerpt、published_at、metrics、raw_payload。

## OperationLog

操作日志：actor、action、target_type、target_id、result、detail、created_at。
