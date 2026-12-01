"""启动前配置校验：节点名错配、阈值类型错误在开跑前拦下，不让检测链路白跑。

两种模式的差别就一条——比赛模式要求 minimum_fill 显式写出来（防止默默用默认值上场），
调试模式允许缺省吃默认值，但写出来的值必须类型正确。
"""
from pathlib import Path

import yaml

NODE_NAME = "detector"
# 数值参数合法区间：(下界含, 上界含, 上界允许 None 表示无上限)
RANGES = {
    "minimum_fill": (0.0, 1.0),
    "minimum_radius": (0.0, None),
    "maximum_radius_fraction": (0.0, 1.0),
}
HSV_KEYS = ("hsv_low", "hsv_high")


def _load(path):
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError("配置文件顶层应为 节点名 -> 参数 的映射")
    return data


def validate_config(path, mode):
    """检查配置文件；返回问题清单，空清单代表可以启动。"""
    try:
        data = _load(path)
    except (OSError, ValueError, yaml.YAMLError) as error:
        return [f"配置文件读不了：{error}"]

    # 节点名错配是最坑的：参数根本进不了节点，检测器会静默用默认值跑
    if NODE_NAME not in data:
        found = ", ".join(map(str, data)) or "空文件"
        return [f"节点名错配：配置里写的是 [{found}]，实际节点名是 '{NODE_NAME}'，这些参数不会生效"]

    node_cfg = data[NODE_NAME]
    if not isinstance(node_cfg, dict):
        return [f"'{NODE_NAME}' 的参数段格式不对，应是字典"]
    if "ros__parameters" not in node_cfg:
        return ["缺少 ros__parameters 段，ROS 2 不会把里面的值当参数加载"]
    params = node_cfg["ros__parameters"] or {}
    if not isinstance(params, dict):
        return ["ros__parameters 应是参数名到值的映射"]

    problems = []
    problems += _check_fill(params, mode)
    problems += _check_numbers(params)
    problems += _check_hsv(params)
    return problems


def _check_fill(params, mode):
    """minimum_fill 是这次练习要盯的阈值：类型、区间、比赛模式必须显式。"""
    if "minimum_fill" not in params:
        if mode == "competition":
            return ["比赛模式必须显式写出 minimum_fill，不允许吃默认值"]
        return []
    value = params["minimum_fill"]
    if isinstance(value, bool) or isinstance(value, int):
        return [f"阈值类型错误：minimum_fill 必须是浮点数，实际是整数 {value}（要写 {value}.0）"]
    if not isinstance(value, float):
        return [f"阈值类型错误：minimum_fill 必须是浮点数，实际是 {type(value).__name__}"]
    if not 0.0 <= value <= 1.0:
        return [f"minimum_fill={value} 超出 [0.0, 1.0]"]
    return []


def _check_numbers(params):
    problems = []
    for key, (low, high) in RANGES.items():
        if key == "minimum_fill" or key not in params:
            continue
        value = params[key]
        # bool 是 int 的子类，必须先排掉，不然 True/False 会被当成 1/0 混过去
        if isinstance(value, bool) or isinstance(value, int):
            problems.append(f"类型错误：{key} 必须是浮点数，实际是整数 {value}")
            continue
        if not isinstance(value, float):
            problems.append(f"类型错误：{key} 必须是浮点数，实际是 {type(value).__name__}")
            continue
        if value <= low or (high is not None and value > high):
            span = f"({low}, {high}]" if high is not None else f"大于 {low}"
            problems.append(f"{key}={value} 超出合法区间 {span}")
    return problems


def _check_hsv(params):
    problems = []
    lows = highs = None
    for key in HSV_KEYS:
        if key not in params:
            continue
        value = params[key]
        if not isinstance(value, list) or len(value) != 3:
            problems.append(f"{key} 必须是 3 个元素的列表")
            continue
        if any(isinstance(x, bool) or not isinstance(x, int) for x in value):
            problems.append(f"{key} 的元素必须是整数")
            continue
        if key == "hsv_low":
            lows = value
        else:
            highs = value
        for index, (item, limit) in enumerate(zip(value, (179, 255, 255))):
            if not 0 <= item <= limit:
                problems.append(f"{key}[{index}]={item} 超出 [0, {limit}]")
    # 低限压过高限会让 inRange 永远空，直接报掉
    if lows is not None and highs is not None:
        if any(lo > hi for lo, hi in zip(lows, highs)):
            problems.append(f"hsv_low {lows} 有分量大于 hsv_high {highs}")
    return problems
