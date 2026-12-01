# 任务三 验收摘要

## 服务应答
- 尚未收到图像：`success=False, message='no annotated image received yet'`
- 已收到带检测圈的图：`success=True, message=<绝对路径>`，文件可直接打开看到检测圈
- 标注图: runs/snapshots/snapshot_001_stamp*.png / snapshot_002_stamp*.png

## 动作结果
- 完整跑完（75 起 30 帧）：SUCCEEDED，frames=30, detections=6
- 中途取消（15 起 90 帧，0.5s 后取消）：CANCELED，frames=24, detections=0（统计只覆盖已处理帧）
- 明细: runs/task03/review_full.txt / review_cancel.txt

## 接口选择
保存快照用服务：单次请求-应答立刻拿结果（保存路径），适合按一下存一张。
复查录像用动作：长任务、有进度反馈、可中途取消，适合跑一段录像并统计。
