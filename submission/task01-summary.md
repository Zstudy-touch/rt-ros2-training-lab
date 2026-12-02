# 任务一 验收摘要

## 两种输入的启动方式
- 视频：`ros2 launch ball_vision ball_pipeline.launch.py video:=$PWD/assets/clip_a.mp4`
- 回放：`ros2 launch ball_vision ball_pipeline.launch.py bag:=$PWD/assets/reference_bag rate:=1.0 use_live_age:=false`

## 链路与换源证据
- 链路图: runs/task01/task01_chain.png（两模式各由谁发布原图）
- 三帧画面: runs/task01/frames/frame_080.png / frame_094.png / frame_104.png
- 对应输出: runs/task01/three_frames.txt

## 输入约定
两路共用话题 `/camera/image_raw`（sensor_msgs/msg/Image）和 `/ball/detection`
（vision_msgs/msg/Detection2DArray）。检测消息照抄源图 header（同一时间戳、同一
frame_id=camera_optical_frame）。回放保留录包历史时间戳，配对仍用它；回放模式
`use_live_age=false` 关闭实时年龄判定。

## 录制时序（重要）
`/ball/detection` 由检测节点发布，顺序必须是：检测链路先起（defer_play:=true 让播放器
等着）-> 起录包并等 `Subscribed to topic '/ball/detection'` -> 手动 ros2 bag play
（0.25 倍速单次，--delay 2 留 DDS 匹配余量）。链路后起录包等不到话题；见 Subscribed
立刻放流则丢开头帧（实测 0~4 帧）。按此顺序干净环境复跑 116/116 全配对。完整命令见 README 任务一。

## 回放核对（compare_replay.py，参考录包 vs 重生成包）
- 按时间戳配对成功：116 帧
- 未配对：0（原图有但重生成缺 0；重生成有但原图缺 0）
- 空/非空不一致：0；最大坐标差：0 px
- 空检测：第 94 帧 detections=[] 且消息存在（带源图时间戳）——符合验收要求
