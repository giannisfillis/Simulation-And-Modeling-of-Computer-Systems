# Konstantinos Zois 5226
# Ioannis Fillis 5380


import os
import re
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

OUT_DIR = Path(".").resolve()

SUMMARY_PREFIX = "summary_"

def load_results(folder="."):
    rows = []
    folder = Path(folder)
    for p in folder.iterdir():
        if not p.is_file() or not p.name.startswith(SUMMARY_PREFIX) or not p.name.endswith(".json"):
            continue

        
        m = re.match(r"summary_(\w+)_workload([a-zA-Z])_(\d+)\.json$", p.name)
        if not m:
            m = re.match(r"summary_(\w+)_workload([a-zA-Z])_(\d+)", p.name)
            if not m:
                continue

        storage = m.group(1)
        workload = m.group(2).lower()
        threads = int(m.group(3))

        try:
            data = json.load(open(p, "r"))
        except Exception as e:
            print(f"Failed to load {p}: {e}")
            continue
            
        def get(d, *keys):
            cur = d
            for k in keys:
                if cur is None or k not in cur:
                    return np.nan
                cur = cur[k]
            return cur if cur is not None else np.nan

        row = {
            "storage": storage,
            "workload": workload,
            "threads": threads,
            # throughput stats
            "throughput": get(data, "mean_throughput"),
            "throughput_sd": get(data, "sd_throughput"),
            "throughput_ci95": get(data, "ci95_throughput"),
            # ycsb_core_metrics
            "read_avg_us": get(data, "ycsb_core_metrics", "read_avg_latency_us"),
            "read_95_us": get(data, "ycsb_core_metrics", "read_95th_us"),
            "read_99_us": get(data, "ycsb_core_metrics", "read_99th_us"),
            "update_avg_us": get(data, "ycsb_core_metrics", "update_avg_latency_us"),
            "update_95_us": get(data, "ycsb_core_metrics", "update_95th_us"),
            "update_99_us": get(data, "ycsb_core_metrics", "update_99th_us"),
            "runtime_ms": get(data, "ycsb_core_metrics", "runtime_ms"),
            # system monitors
            "cpu_user": get(data, "monitor_overall_avg", "mpstat", "%user"),
            "cpu_system": get(data, "monitor_overall_avg", "mpstat", "%system"),
            "disk_rs": get(data, "monitor_overall_avg", "iostat", "r/s"),
            "disk_ws": get(data, "monitor_overall_avg", "iostat", "w/s"),
            "disk_util": get(data, "monitor_overall_avg", "iostat", "%util"),
            "ctx_switches": get(data, "monitor_overall_avg", "vmstat", "cs"),
        }
        rows.append(row)

    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    numeric_cols = [c for c in df.columns if c not in ("storage", "workload")]
    df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")
    return df

# used for the plots
def ensure_outdir():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

def savefig(fname):
    ensure_outdir()
    path = (OUT_DIR / fname).resolve()
    plt.savefig(path, dpi=200)
    plt.close()
    print("saved:", path)

def plot_lines(df, metric, title, ylabel, workloads=None, ylim=None):
    
    if df.empty:
        print("empty dataframe, skipping", metric)
        return
    workloads = workloads or sorted(df["workload"].unique())
    storages = sorted(df["storage"].unique())

    for wl in workloads:
        plt.figure(figsize=(8,5))
        sub = df[df["workload"] == wl]
        if sub.empty:
            continue
        for storage in storages:
            ssub = sub[sub["storage"] == storage].sort_values("threads")
            if ssub.empty:
                continue
            x = ssub["threads"]
            y = ssub[metric]
            plt.plot(x, y, marker="o", label=storage)
        plt.title(f"{title} (workload {wl.upper()})")
        plt.xlabel("Threads")
        plt.ylabel(f"{ylabel}")
        if ylim is not None:
            plt.ylim(ylim)
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.legend()
        savefig(f"{metric}_workload_{wl}.png")

def plot_single_percentile(df, metric, title, workload):
    if df.empty:
        return
    plt.figure(figsize=(8,5))
    sub = df[df["workload"] == workload]
    storages = sorted(sub["storage"].unique())

    for storage in storages:
        ssub = sub[sub["storage"] == storage].sort_values("threads")
        if ssub.empty:
            continue
        plt.plot(
            ssub["threads"],
            ssub[metric],
            marker="o",
            label=storage
        )

    plt.title(f"{title} (workload {workload.upper()})")
    plt.xlabel("Threads")
    plt.ylabel("Latency (us)")
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend()
    savefig(f"{metric}_workload_{workload}.png")


def plot_throughput_vs_latency(df, workload):
    if df.empty:
        return
    sub = df[df["workload"] == workload]
    if sub.empty:
        return
    plt.figure(figsize=(8,6))
    storages = sorted(sub["storage"].unique())
    cmap = plt.get_cmap("tab10")
    for i, storage in enumerate(storages):
        ssub = sub[sub["storage"] == storage]
        plt.scatter(ssub["read_avg_us"], ssub["throughput"], label=storage, s=80, alpha=0.9, c=[cmap(i)])
        for _, row in ssub.iterrows():
            plt.annotate(int(row["threads"]), (row["read_avg_us"], row["throughput"]),
                         textcoords="offset points", xytext=(4, -6), fontsize=8, alpha=0.9)

    plt.xlabel("Read avg latency (us)")
    plt.ylabel("Throughput (ops/sec)")
    plt.title(f"Throughput vs Read Avg Latency (workload {workload.upper()})")
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend()
    savefig(f"throughput_vs_readlat_workload_{workload}.png")

def plot_storage_bars(df, workload):
    if df.empty:
        return
    sub = df[df["workload"] == workload]
    if sub.empty:
        return

    threads = sorted(sub["threads"].unique())
    storages = sorted(sub["storage"].unique())
    n_storage = len(storages)

    for t in threads:
        plt.figure(figsize=(7,4))

        vals = []
        errs = []

        for s in storages:
            row = sub[(sub["storage"]==s) & (sub["threads"]==t)]

            if len(row) > 0:
                vals.append(float(row["throughput"].values[0]))
                errs.append(float(row["throughput_ci95"].values[0])) 
            else:
                vals.append(0.0)
                errs.append(0.0)

        x = np.arange(n_storage)

        plt.bar(x, vals, yerr=errs, capsize=6, width=0.6, alpha=0.9)

        plt.xticks(x, storages)
        plt.ylabel("Throughput (ops/sec)")
        plt.title(f"Throughput by storage (threads={t}, workload {workload.upper()})")
        savefig(f"bar_throughput_threads{t}_workload_{workload}.png")


def plot_heatmap(df, metric, workload):
    if df.empty:
        return
    sub = df[df["workload"] == workload]
    if sub.empty:
        return
    storages = sorted(sub["storage"].unique())
    threads = sorted(sub["threads"].unique())
    heat = np.full((len(storages), len(threads)), np.nan)
    for i, s in enumerate(storages):
        for j, t in enumerate(threads):
            v = sub[(sub["storage"]==s) & (sub["threads"]==t)][metric]
            if len(v)>0 and not np.isnan(v.values[0]):
                heat[i,j] = v.values[0]

    plt.figure(figsize=(max(6, 1.5*len(threads)), 3 + 0.6*len(storages)))
    im = plt.imshow(heat, aspect='auto', interpolation='nearest')
    plt.colorbar(im, label=metric)
    plt.xticks(range(len(threads)), threads)
    plt.yticks(range(len(storages)), storages)
    plt.xlabel("Threads")
    plt.ylabel("Storage")
    plt.title(f"{metric} heatmap (workload {workload.upper()})")
    for i in range(len(storages)):
        for j in range(len(threads)):
            val = heat[i,j]
            if not np.isnan(val):
                plt.text(j, i, f"{val:.2f}", ha="center", va="center", color="white" if val>np.nanmean(heat) else "black", fontsize=8)
    savefig(f"heatmap_{metric}_workload_{workload}.png")


def generate_all_plots(df, out_dir="."):


    if df.empty:
        print("No summary files found — nothing to plot.")
        return

    workloads = sorted(df["workload"].unique())
    for wl in workloads:

        plot_lines(df, "throughput", "Throughput vs Threads", "Throughput (ops/sec)", workloads=[wl])
        plot_lines(df, "read_avg_us", "Read Avg Latency vs Threads", "Latency (us)", workloads=[wl])
        plot_lines(df, "update_avg_us", "Update Avg Latency vs Threads", "Latency (us)", workloads=[wl])
    
        plot_single_percentile(df, "read_95_us",   "Read 95th percentile",   wl)
        plot_single_percentile(df, "update_95_us", "Update 95th percentile", wl)

        plot_lines(df, "cpu_user", "CPU User % vs Threads", "CPU user %", workloads=[wl], ylim=[0,100])
        plot_lines(df, "cpu_system", "CPU System % vs Threads", "CPU system %", workloads=[wl], ylim=[0,100])

        plot_lines(df, "disk_rs", "Disk Reads/s vs Threads", "Reads per second (r/s)", workloads=[wl])
        plot_lines(df, "disk_ws", "Disk Writes/s vs Threads", "Writes per second (w/s)", workloads=[wl])


        plot_throughput_vs_latency(df, wl)
        #plot_storage_bars(df, wl)
        #for metric in ["throughput", "read_avg_us", "disk_util"]:
        plot_heatmap(df, "disk_util", wl)

if __name__ == "__main__":

    df = load_results(".")
    print("Loaded rows:", len(df))
    print(df.head())
    generate_all_plots(df)
