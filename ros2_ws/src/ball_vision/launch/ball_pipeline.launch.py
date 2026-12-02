"""启动篮球检测链路：视频 / 录包二选一供图，比赛 / 调试两种配置校验。

两种输入模式共用同一个 detector，任何时刻只有一个原图发布者：
  视频模式   video:=xxx.mp4          -> video_source 发原图（时间戳取当前时钟）
  回放模式   bag:=xxx                -> ros2 bag play 只发 /camera/image_raw（保留录包历史时间戳）
回放模式下 use_live_age 自动关掉，否则历史时间戳全会被判成 STALE。
"""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, LogInfo, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from ball_vision.config_guard import validate_config


def arg(name, value_type):
    return ParameterValue(LaunchConfiguration(name), value_type=value_type)


def _truthy(text):
    return text.strip().lower() in ("true", "1", "yes")


def _pipeline(context, *args, **kwargs):
    # ---- 读参数 ----
    mode = LaunchConfiguration("mode").perform(context).strip()  # competition / debug
    config = LaunchConfiguration("config").perform(context).strip()
    bag = LaunchConfiguration("bag").perform(context).strip()
    if mode not in ("competition", "debug"):
        raise RuntimeError(f"mode 只能是 competition 或 debug，收到 {mode!r}")
    share = Path(get_package_share_directory("ball_vision"))
    # 没给 config 就按模式选默认：比赛用全显式的 competition.yaml，调试用 debug.yaml
    if not config:
        config = str(share / "config" / ("competition.yaml" if mode == "competition" else "debug.yaml"))

    # ---- 开跑前校验，比赛模式尤其严格；有问题直接把整个 launch 拦下来 ----
    problems = validate_config(config, mode)
    if problems:
        raise RuntimeError(f"配置校验失败（{mode} 模式，{config}）：" + "；".join(problems))

    trace_dir = arg("trace_dir", str)
    actions = []

    # ---- 供图源：录包与视频互斥，保证每次只有一个原图发布者 ----
    if bag:
        if _truthy(LaunchConfiguration("defer_play").perform(context)):
            # 供图者后起：检测链路先起来，录包才订阅得上 /ball/detection。
            # 订阅就绪后由人工手动 ros2 bag play 开始供图，顺序不会颠倒。
            actions.append(LogInfo(msg=[
                "defer_play:=true：播放器等着不起动。检测链路先跑起来，"
                "等录包日志出现 Subscribed to topic '/ball/detection' 后，"
                "再手动执行：ros2 bag play ", bag,
                " --topics /camera/image_raw --rate 0.25 --delay 2",
                "（rate 0.25 单次、delay 2 留 DDS 匹配余量，缺 delay 会丢开头帧）",
            ]))
        else:
            play = ["ros2", "bag", "play", bag,
                    "--topics", "/camera/image_raw",
                    "--rate", LaunchConfiguration("rate"),
                    "--delay", "2"]  # 先给 detector 2 秒订阅握手，避免开头帧丢检测
            if _truthy(LaunchConfiguration("loop").perform(context)):
                play.append("--loop")
            actions.append(ExecuteProcess(cmd=play, output="screen", name="bag_play"))
    else:
        actions.append(Node(
            package="ball_vision", executable="video_source", output="screen",
            parameters=[{"video": arg("video", str), "fps": arg("fps", float),
                         "paused": arg("paused", bool), "loop": arg("loop", bool),
                         "trace_dir": trace_dir}],
        ))

    # ---- 检测节点：两路共用同一个，输入源换掉它不用动 ----
    actions.append(Node(
        package="ball_vision", executable="detector", output="screen",
        parameters=[config, {
            "subscription_depth": arg("subscription_depth", int),
            "pending_policy": arg("pending_policy", str),
            "simulated_delay_ms": arg("simulated_delay_ms", int),
            "trace_dir": trace_dir,
        }],
    ))

    # ---- 预览节点：回放模式默认关实时年龄判定（历史时间戳本来就不"新鲜"）----
    live_age = LaunchConfiguration("use_live_age").perform(context).strip().lower()
    if live_age == "auto":
        use_live_age = "false" if bag else "true"
    else:
        use_live_age = live_age
    actions.append(Node(
        package="ball_vision", executable="preview", output="screen",
        parameters=[{"valid_age_ms": arg("valid_age_ms", float), "trace_dir": trace_dir,
                     "snapshot_input": arg("snapshot_input", bool),
                     "snapshot_dir": arg("snapshot_dir", str),
                     "use_live_age": _truthy(use_live_age)}],
    ))

    # ---- 复查动作服务端，按需启动 ----
    if _truthy(LaunchConfiguration("review").perform(context)):
        actions.append(Node(package="ball_vision", executable="review", output="screen"))
    return actions


def generate_launch_description():
    args = {
        "video": "", "bag": "", "rate": "1.0", "config": "",
        "mode": "debug",  # competition / debug
        "paused": "false", "loop": "true", "fps": "30.0", "trace_dir": "",
        "subscription_depth": "10", "pending_policy": "inline", "simulated_delay_ms": "0",
        "valid_age_ms": "100.0", "use_live_age": "auto", "snapshot_input": "false",
        "snapshot_dir": "runs/snapshots", "review": "false", "defer_play": "false",
    }
    return LaunchDescription([
        *[DeclareLaunchArgument(key, default_value=value) for key, value in args.items()],
        OpaqueFunction(function=_pipeline),
    ])
