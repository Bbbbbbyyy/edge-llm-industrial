"""仿真核心：任务生成、三种调度策略、指标计算。"""
import numpy as np
import pandas as pd

# 计算时间模型中的抽象计算能力参数。
# 本项目将计算量定义为“计算单位”，能力定义为“计算单位/毫秒”。
EDGE_RATE = 0.08       # 边缘端计算速度
CLOUD_RATE = 0.80      # 云端计算速度
EDGE_CAPACITY = 1.0    # 归一化边缘资源容量，用于资源利用率估算
CLOUD_FIXED_LATENCY_MS = 25.0  # 云端固定往返/服务开销假设
EDGE_FIXED_LATENCY_MS = 3.0    # 边缘端本地调度开销假设

def generate_tasks(n_tasks=1000, seed=42):
    """生成模拟工业任务。所有数值均为仿真假设，不来自真实工厂。"""
    rng = np.random.default_rng(seed)
    task_types = rng.choice(
        ["温度查询", "振动异常识别", "电机故障诊断", "复杂故障分析"],
        size=n_tasks,
        p=[0.20, 0.30, 0.30, 0.20]
    )
    params = {
        "温度查询": (0.8, 0.15, 0.10),
        "振动异常识别": (2.0, 0.45, 0.35),
        "电机故障诊断": (4.0, 0.80, 0.65),
        "复杂故障分析": (8.0, 1.50, 0.95),
    }
    compute, data_mb, complexity = [], [], []
    for t in task_types:
        c, d, k = params[t]
        compute.append(max(0.1, rng.normal(c, c * 0.12)))
        data_mb.append(max(0.02, rng.normal(d, d * 0.15)))
        complexity.append(float(np.clip(rng.normal(k, 0.06), 0, 1)))
    return pd.DataFrame({
        "task_id": np.arange(1, n_tasks + 1),
        "task_type": task_types,
        "compute_units": compute,
        "data_mb": data_mb,
        "complexity": complexity,
        # 任务截止时间为仿真假设，用于计算任务完成率
        "deadline_ms": np.where(np.array(complexity) > 0.75, 450.0, 250.0)
    })

def _simulate(
    tasks,
    strategy,
    bandwidth_mbps=20,
    edge_capacity=1.0,
    complexity_threshold=0.78
):
    """用简单排队近似模拟任务依次进入边缘端/云端的执行过程。"""
    edge_available = 0.0
    cloud_available = 0.0
    latencies, locations, comm_mb, edge_work, success = [], [], [], [], []

    for row in tasks.itertuples(index=False):
        comp = float(row.compute_units)
        size = float(row.data_mb)
        complexity = float(row.complexity)

        # Mbps 转换为 MB/s，再转换为 MB/ms：Mbps / 8 / 1000
        mb_per_ms = max(bandwidth_mbps, 0.1) / 8000.0
        upload_ms = size / mb_per_ms
        download_ms = 0.15  # 小型诊断结果返回量的简化假设

        edge_exec = comp / (EDGE_RATE * max(edge_capacity, 0.1))
        cloud_exec = comp / CLOUD_RATE

        if strategy == "纯边缘":
            location = "边缘"
        elif strategy == "纯云端":
            location = "云端"
        else:
            # 复杂语义任务优先云端；其他任务比较预计完成时间。
            edge_finish = max(edge_available, 0) + EDGE_FIXED_LATENCY_MS + edge_exec
            cloud_finish = max(cloud_available, 0) + CLOUD_FIXED_LATENCY_MS + upload_ms + cloud_exec + download_ms
            if complexity >= complexity_threshold:
                location = "云端"
            else:
                location = "边缘" if edge_finish <= cloud_finish else "云端"

        if location == "边缘":
            start = max(edge_available, 0.0)
            finish = start + EDGE_FIXED_LATENCY_MS + edge_exec
            edge_available = finish
            latency = finish  # 所有任务在仿真开始时到达，统计从到达到完成的排队+执行时间
            sent = 0.02  # 仅记录少量元数据通信量
            used_work = comp
        else:
            start = max(cloud_available, 0.0)
            finish = start + CLOUD_FIXED_LATENCY_MS + upload_ms + cloud_exec + download_ms
            cloud_available = finish
            latency = finish  # 所有任务在仿真开始时到达，统计从到达到完成的排队+传输+执行时间
            sent = size
            used_work = 0.0

        latencies.append(latency)
        locations.append(location)
        comm_mb.append(sent)
        edge_work.append(used_work)
        success.append(latency <= float(row.deadline_ms))

    result = tasks.copy()
    result["execution_location"] = locations
    result["latency_ms"] = latencies
    result["communication_mb"] = comm_mb
    result["edge_compute_units"] = edge_work
    result["success"] = success
    return result

def _metrics(result, strategy, bandwidth_mbps):
    # 资源利用率用边缘实际承担的计算工作量除以总任务计算工作量，
    # 作为“边缘计算工作占比”的代理指标，不解释为硬件CPU利用率。
    total_compute = result["compute_units"].sum()
    edge_share = result["edge_compute_units"].sum() / total_compute if total_compute else 0
    return {
        "strategy": strategy,
        "bandwidth_mbps": bandwidth_mbps,
        "task_count": len(result),
        "avg_latency_ms": result["latency_ms"].mean(),
        "p95_latency_ms": result["latency_ms"].quantile(0.95),
        "communication_mb": result["communication_mb"].sum(),
        "completion_rate_pct": result["success"].mean() * 100,
        "edge_compute_share_pct": edge_share * 100,
        "edge_task_ratio_pct": (result["execution_location"] == "边缘").mean() * 100,
    }

def run_experiment(tasks, bandwidth_mbps=20, edge_capacity=1.0):
    rows = []
    for strategy in ["纯云端", "纯边缘", "动态卸载"]:
        result = _simulate(tasks, strategy, bandwidth_mbps, edge_capacity)
        rows.append(_metrics(result, strategy, bandwidth_mbps))
    return pd.DataFrame(rows)

def run_bandwidth_experiment(tasks, bandwidths):
    rows = []
    for bw in bandwidths:
        for strategy in ["纯云端", "纯边缘", "动态卸载"]:
            result = _simulate(tasks, strategy, bw, 1.0)
            rows.append(_metrics(result, strategy, bw))
    return pd.DataFrame(rows)

def run_load_experiment(seed, task_counts):
    rows = []
    for n in task_counts:
        tasks = generate_tasks(n_tasks=n, seed=seed)
        for strategy in ["纯云端", "纯边缘", "动态卸载"]:
            result = _simulate(tasks, strategy, 20, 1.0)
            rows.append({
                "strategy": strategy,
                "task_count": n,
                "avg_latency_ms": result["latency_ms"].mean(),
                "p95_latency_ms": result["latency_ms"].quantile(0.95),
                "completion_rate_pct": result["success"].mean() * 100,
                "communication_mb": result["communication_mb"].sum(),
            })
    return pd.DataFrame(rows)

def run_threshold_experiment(tasks, thresholds, bandwidth_mbps=20):
    """实验四：不同复杂度阈值下的动态卸载性能。"""
    rows = []

    for threshold in thresholds:
        result = _simulate(
            tasks,
            "动态卸载",
            bandwidth_mbps=bandwidth_mbps,
            edge_capacity=1.0,
            complexity_threshold=threshold
        )

        metrics = _metrics(result, "动态卸载", bandwidth_mbps)
        metrics["complexity_threshold"] = threshold
        rows.append(metrics)

    return pd.DataFrame(rows)


def run_stability_experiment(seeds, n_tasks=1000, bandwidth_mbps=20):
    """实验五：不同随机种子下三种策略的稳定性。"""
    rows = []

    strategies = ["纯云端", "纯边缘", "动态卸载"]

    for seed in seeds:
        tasks = generate_tasks(n_tasks=n_tasks, seed=seed)

        for strategy in strategies:
            result = _simulate(
                tasks,
                strategy,
                bandwidth_mbps=bandwidth_mbps,
                edge_capacity=1.0
            )

            metrics = _metrics(result, strategy, bandwidth_mbps)
            metrics["seed"] = seed
            rows.append(metrics)

    return pd.DataFrame(rows)

