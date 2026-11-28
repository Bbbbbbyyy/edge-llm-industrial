# 面向智能制造的边缘-云协同任务卸载仿真

本项目用于课程论文中的**参数化算法仿真**，比较纯云端、纯边缘和动态任务卸载三种策略。

## 重要说明

- 任务数据由程序随机生成，是模拟数据，不是真实工厂采集数据。
- 计算能力、网络延迟、任务截止时间等均为实验假设。
- 本项目没有实际部署或调用大语言模型，也没有进行真实硬件测试。
- 实验结论只适用于当前仿真模型和参数设定，不能直接外推为真实工业系统性能。

## 目录

- `main.py`：运行入口
- `simulator.py`：任务生成、仿真和指标计算
- `requirements.txt`：依赖库
- `results/`：运行后自动生成 CSV 表格和 PNG 图表

## 环境要求

Python 3.9 或更高版本。

## 运行步骤

### 1. 创建并进入虚拟环境（可选但推荐）

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows：

```powershell
py -m venv .venv
.venv\Scripts\activate
```

### 2. 安装依赖

macOS / Linux：

```bash
python3 -m pip install -r requirements.txt
```

Windows：

```powershell
py -m pip install -r requirements.txt
```

### 3. 运行仿真

macOS / Linux：

```bash
python3 main.py
```

Windows：

```powershell
py main.py
```

### 4. 查看结果

程序运行结束后，打开 `results` 文件夹：

- `experiment1_overall.csv`
- `experiment2_bandwidth.csv`
- `experiment3_load.csv`
- `fig1_latency_comparison.png`
- `fig2_bandwidth_latency.png`
- `fig3_load_latency.png`

## 仿真模型简述

程序为每个任务生成计算量、输入数据量和复杂度。纯云端策略将所有任务发送云端；纯边缘策略在边缘端执行；动态卸载策略对高复杂度任务优先选择云端，其余任务比较边缘与云端的预计完成时间。

指标包括平均时延、95分位时延、通信量、按截止时间统计的任务完成率，以及边缘计算工作量占比。
