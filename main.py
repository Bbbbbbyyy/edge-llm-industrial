
"""
边缘-云协同工业任务卸载仿真
运行：python3 main.py
说明：这是基于明确假设的离散任务参数化仿真，
不是真实硬件或真实大模型推理测试。
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# 解决 Matplotlib 中文乱码问题（macOS）
plt.rcParams["font.sans-serif"] = [
    "Arial Unicode MS",
    "PingFang SC",
    "Heiti SC"
]
plt.rcParams["axes.unicode_minus"] = False

# 导入仿真实验函数
from simulator import (
    generate_tasks,
    run_experiment,
    run_bandwidth_experiment,
    run_load_experiment,
    run_threshold_experiment,
    run_stability_experiment
)

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)


def main():
    print("=" * 58)
    print("边缘-云协同工业任务卸载仿真")
    print("说明：仿真结果反映本项目设定的模型与参数，不代表真实设备实测。")
    print("=" * 58)

    # 生成基础任务数据
    tasks = generate_tasks(n_tasks=1000, seed=42)
    tasks.to_csv(
        RESULTS / "tasks.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # 实验一：三种策略总体性能对比
    print("\n[实验1] 三种策略总体性能对比...")
    overall = run_experiment(
        tasks,
        bandwidth_mbps=20,
        edge_capacity=1.0
    )
    overall.to_csv(
        RESULTS / "experiment1_overall.csv",
        index=False,
        encoding="utf-8-sig"
    )
    print(overall.round(3).to_string(index=False))

    # 实验二：不同网络带宽下的性能变化
    print("\n[实验2] 不同网络带宽下的性能变化...")
    bandwidth = run_bandwidth_experiment(
        tasks,
        bandwidths=[5, 10, 20, 50, 100]
    )
    bandwidth.to_csv(
        RESULTS / "experiment2_bandwidth.csv",
        index=False,
        encoding="utf-8-sig"
    )
    print(bandwidth.round(3).to_string(index=False))

    # 实验三：不同任务负载下的性能变化
    print("\n[实验3] 不同任务负载下的性能变化...")
    load = run_load_experiment(
        seed=42,
        task_counts=[200, 500, 1000, 1500, 2000]
    )
    load.to_csv(
        RESULTS / "experiment3_load.csv",
        index=False,
        encoding="utf-8-sig"
    )
    print(load.round(3).to_string(index=False))

    # 实验四：复杂度阈值敏感性实验
    print("\n[实验4] 不同任务复杂度阈值下的性能变化...")
    thresholds = [0.60, 0.70, 0.78, 0.85, 0.90]

    threshold_result = run_threshold_experiment(
        tasks,
        thresholds=thresholds,
        bandwidth_mbps=20
    )
    threshold_result.to_csv(
        RESULTS / "experiment4_threshold.csv",
        index=False,
        encoding="utf-8-sig"
    )
    print(threshold_result.round(3).to_string(index=False))

    # 实验五：不同随机种子下的算法稳定性
    print("\n[实验5] 不同随机任务集下的算法稳定性...")
    seeds = [10, 20, 30, 40, 50]

    stability = run_stability_experiment(
        seeds=seeds,
        n_tasks=1000,
        bandwidth_mbps=20
    )
    stability.to_csv(
        RESULTS / "experiment5_stability.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # 计算各策略五次实验的平均值和标准差
    stability_summary = stability.groupby("strategy").agg(
        avg_latency_mean=("avg_latency_ms", "mean"),
        avg_latency_std=("avg_latency_ms", "std"),
        p95_latency_mean=("p95_latency_ms", "mean"),
        completion_rate_mean=("completion_rate_pct", "mean"),
        communication_mean=("communication_mb", "mean")
    ).reset_index()

    stability_summary.to_csv(
        RESULTS / "experiment5_stability_summary.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n五次实验的平均值和标准差：")
    print(stability_summary.round(3).to_string(index=False))

    # 图1：三种策略总体平均时延
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(overall["strategy"], overall["avg_latency_ms"])
    ax.set_title("Average Task Latency under Three Strategies")
    ax.set_ylabel("Average latency (ms)")
    ax.set_xlabel("Strategy")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig1_latency_comparison.png", dpi=200)
    plt.close(fig)

    # 图2：不同带宽下的平均时延
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, group in bandwidth.groupby("strategy"):
        ax.plot(
            group["bandwidth_mbps"],
            group["avg_latency_ms"],
            marker="o",
            label=name
        )
    ax.set_title("Average Latency under Different Network Bandwidths")
    ax.set_xlabel("Network bandwidth (Mbps)")
    ax.set_ylabel("Average latency (ms)")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig2_bandwidth_latency.png", dpi=200)
    plt.close(fig)

    # 图3：不同任务负载下的平均时延
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, group in load.groupby("strategy"):
        ax.plot(
            group["task_count"],
            group["avg_latency_ms"],
            marker="o",
            label=name
        )
    ax.set_title("Average Latency under Different Task Loads")
    ax.set_xlabel("Number of tasks")
    ax.set_ylabel("Average latency (ms)")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig3_load_latency.png", dpi=200)
    plt.close(fig)

    # 图4：不同复杂度阈值下的平均时延
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(
        threshold_result["complexity_threshold"],
        threshold_result["avg_latency_ms"],
        marker="o"
    )
    ax.set_title("Average Latency under Different Complexity Thresholds")
    ax.set_xlabel("Complexity Threshold")
    ax.set_ylabel("Average Latency (ms)")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig4_threshold_latency.png", dpi=200)
    plt.close(fig)

    # 图5：不同随机种子下的平均时延及标准差
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(
        stability_summary["strategy"],
        stability_summary["avg_latency_mean"],
        yerr=stability_summary["avg_latency_std"],
        capsize=5
    )
    ax.set_title("Latency Stability under Different Random Seeds")
    ax.set_xlabel("Strategy")
    ax.set_ylabel("Average Latency (ms)")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(RESULTS / "fig5_stability.png", dpi=200)
    plt.close(fig)

    print("\n仿真完成！结果文件已保存到 results 文件夹。")
    print("已生成5组实验数据及5张实验图表。")
    print("注意：以上结果均为参数化仿真结果，不是真实硬件实测数据。")


if __name__ == "__main__":
    main()

