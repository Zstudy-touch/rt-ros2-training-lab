# 任务四 验收摘要

## 预览对象与有效期
预览给场边教练/队友看检测状态（实时性优先）。结果有效期定为 100 ms
（从发布原图到预览收到检测结果）。丢旧帧发生在节点内部待处理队列（应用层），
不在 QoS 层。

## 数据（详见 submission/task04-metrics.csv）
| 片段 | 策略 | 有效结果 | 年龄P95 | 满足预览 |
| --- | --- | --- | --- | --- |
| A | fifo | 3/85 | 447.71 ms | 否 |
| A | latest | 76/77 | 84.95 ms | 是 |
| B | latest | 68/68 | 83.89 ms | 是 |

三组原图均 0 缺录（录制保全全部发布原图）。

## 判断依据与复验
选 latest：fifo 在 50ms 处理 + 30FPS 下积压，绝大多数结果过期（有效 3/85）；
latest 只留最新帧，有效结果 76/77，P95=85ms 达标。片段 B 复验（68/68，P95=84ms）
支持这一选择，未推翻。

## 暂停恢复（runs/task04/pause_resume_states.txt）
暂停 2 秒：NO_DETECTION → STALE（超 100ms）→ STREAM_LOST（超 0.5s）；
恢复供片后回到 DETECTED/NO_DETECTION，结果流恢复。
