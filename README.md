# ROS 2 基础练习 — 个人作业

工作分支：`feat/ros2-training-lab`（从 Fork 的 main 建出）。
四题共用一个工作空间。下面按题号写清复跑入口、使用的配置和结果文件位置。

## 通用：干净工作空间起手

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src --ignore-src -r -y   # 缺 vision_msgs 时: sudo apt install ros-jazzy-vision-msgs
cd ros2_ws && colcon build --symlink-install && cd ..
source ros2_ws/install/setup.bash
```

所有实验终端使用独立 `ROS_DOMAIN_ID`（本人用 41~47），每题跑完停节点再开下一题。
实验产物在 `runs/`，配置与验收摘要按题号整理在 `submission/`。

## 任务一　替换视觉链路的输入源

**复跑入口（两种模式，任一时刻只有一个原图发布者）**

```bash
# 视频模式：video_source 发原图，时间戳取当前时钟
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4"

# 回放模式：ros2 bag play 只放 /camera/image_raw，保留录包历史时间戳
ros2 launch ball_vision ball_pipeline.launch.py bag:="$PWD/assets/reference_bag" rate:=1.0 use_live_age:=false
```

**配置**：两路共用 `config/debug.yaml`（或 `competition.yaml`），共用同一个 detector 节点。
回放模式 `use_live_age=false`（历史时间戳不参与实时年龄判定）；launch 内置 `--delay 2` 等订阅握手。

**结果文件**
- 链路图：`runs/task01/task01_chain.png`
- 三帧证据：`runs/task01/frames/frame_080.png / frame_094.png / frame_104.png`
- 回放核对：`runs/task01/compare_replay2.txt`（另录包 `runs/task01/replay_results`）
- 抽帧明细：`runs/task01/three_frames.txt`

**结论**：116 帧全部按时间戳配对成功，空/非空不一致 0，最大坐标差 0 px。
第 80 帧 1 个检测（球可见）、第 94 帧检测消息存在但 `detections` 为空（完全出画）、第 104 帧 1 个检测（重新入画）。

## 任务二　参数配置错误的检测与诊断

**复跑入口**

```bash
# 两份错误样例（比赛模式，应拦下并给出原因）
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" mode:=competition config:="$PWD/cases/params/wrong_node.yaml"
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" mode:=competition config:="$PWD/cases/params/wrong_type.yaml"

# 显式合法值（比赛模式，应正常启动）
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" mode:=competition config:="$PWD/cases/params/explicit_default.yaml"

# 调试模式（允许默认值，启动日志打印实际生效值）
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" mode:=debug loop:=true fps:=5 trace_dir:="$PWD/runs/task02/trace_param"
# 运行中改参：ros2 param set /detector minimum_fill 1.0
```

**配置**：比赛 `config/competition.yaml`（全显式）/ 调试 `config/debug.yaml`（允许缺省吃默认值）。
校验逻辑在 `ball_vision/config_guard.py`，launch 启动前执行，有问题整条链路不起。

**结果文件**：`runs/task02/wrong_node.log`、`wrong_type.log`、`explicit_ok.log`、`debug_default.log`、`param_compare.txt`。

**结论**：节点名错配（old_detector→detector）和阈值类型错误（整数 1→应写 1.0）都被拦下且 0 节点启动；显式 0.58 正常启动。
运行中改参后同一画面（循环第 80 帧 / 第 196 帧）检测行为从 `detections=1` 变为 `detections=0`。
显式配置要求：比赛模式必须显式写出 `minimum_fill`（防默默用默认值上场）；调试模式允许缺省，但启动日志必须核对 `Effective minimum_fill=...`。

## 任务三　保存训练快照与复查录像

**复跑入口**

```bash
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" paused:=true snapshot_input:=true review:=true
# 生成画面：ros2 param set /video_source paused false
# 快照：ros2 service call /preview/save_snapshot std_srvs/srv/Trigger {}
ros2 run ball_vision review_client "$PWD/assets/reference_bag" --start-frame 75 --frame-count 30
ros2 run ball_vision review_client "$PWD/assets/reference_bag" --start-frame 15 --frame-count 90 --cancel-after 0.5
```

**配置**：`snapshot_input:=true` 开启标注图缓存；快照目录 `runs/snapshots/`。

**结果文件**：`runs/task03/snapshot_noimage.txt`、`snapshot_withimage.txt`、`review_full.txt`、`review_cancel.txt`，标注图 `runs/snapshots/*.png`。

**结论**：没收到图时服务明确返回 `success=False`；有带检测圈的图时返回 `success=True` + 绝对路径，可直接打开看到检测圈。
复查动作完整跑完 `SUCCEEDED`（30 帧 6 检测），中途取消 `CANCELED`（24 帧，统计只覆盖已处理帧）。
保存快照用服务：单次请求-应答、立刻拿结果（路径），适合"按一下存一张"。
复查录像用动作：长任务、有进度反馈、可中途取消，适合"跑一段录像并统计"。

## 任务四　预览实时性与复盘完整性

**复跑入口（同一工具同一条件，只换策略）**

```bash
python3 ros2_ws/scripts/benchmark.py assets/clip_a.mp4 runs/task04/a_fifo --policy fifo --valid-age-ms 100
python3 ros2_ws/scripts/benchmark.py assets/clip_a.mp4 runs/task04/a_latest --policy latest --valid-age-ms 100
python3 ros2_ws/scripts/benchmark.py assets/clip_b.mp4 runs/task04/b_latest --policy latest --valid-age-ms 100
# 暂停恢复：循环播放后 ros2 param set /video_source paused true/false（停 2 秒）
```

**配置**：30 FPS 输入、`simulated_delay_ms:=50`、订阅深度 1、Best Effort、`valid_age_ms=100`。
基线 fifo（`pending_policy=fifo`，队列 10 个待处理帧）；新方案 latest（队列 1 个，只保留最新待处理帧）。

**结果文件**：`submission/task04-metrics.csv`（三组数据）、`runs/task04/summary_a_fifo.csv` 等、暂停恢复状态 `runs/task04/pause_resume_states.txt`。

**结论**：结果有效期定为 100 ms（从发布原图到预览收到检测结果）。
A 组对比：fifo 有效结果 3/85、P95=448 ms（不达标）；latest 有效结果 76/77、P95=85 ms（达标）。
B 组复验（沿用 latest）：有效结果 68/68、P95=84 ms，支持该选择。
丢旧帧发生在**节点内部待处理队列**（应用层），不在 QoS 层。
暂停 2 秒状态序列为 `NO_DETECTION → STALE → STREAM_LOST`，恢复供片后回到 `DETECTED/NO_DETECTION`（结果流恢复）。
原图录制完整性：三组 `raw_missing=0`，录制保全全部发布的原图。
