# 任务二 验收摘要

## 两份配置与复跑入口
- 比赛: config/competition.yaml（minimum_fill 等全显式）；调试: config/debug.yaml（允许缺省吃默认值）
- 校验: ball_vision/config_guard.py，launch 启动前跑，有问题整条链路不起

## 比赛模式两类错误输出
- wrong_node.yaml：`节点名错配：配置里写的是 [old_detector]，实际节点名是 'detector'，这些参数不会生效` —— 0 节点启动
- wrong_type.yaml：`阈值类型错误：minimum_fill 必须是浮点数，实际是整数 1（要写 1.0）` —— 0 节点启动
- explicit_default.yaml（显式合法 0.58）：正常启动，`Effective minimum_fill=0.58`

## 默认值回退验证
`cases/params/debug_defaults.yaml` 显式写 hsv/半径、唯独省略 minimum_fill。
用它启动（mode:=debug），日志仍打印 `Effective minimum_fill=0.58`，
证明生效值来自代码默认值回退（debug.yaml 里写了 0.58，单看它分不清来源）。

## 调试模式默认值核对 + 运行中改参
- 启动日志 `Effective minimum_fill=0.58`（核对实际生效值）
- 运行中 `ros2 param set /detector minimum_fill 1.0` 成功
- 第 80 帧（改参前 0.58）：detections=1；同一画面第 196 帧（改参后 1.0）：detections=0
- 明细: runs/task02/param_compare.txt

## 显式配置 vs 默认值
比赛模式必须显式写 minimum_fill（防止默默用默认值上场）；调试模式允许默认值，
但启动日志必须打出实际生效值以便核对。
