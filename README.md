# Simulation and Modeling of Computer Systems - Academic Year 2025-2026

[![Course](https://img.shields.io/badge/Course-Simulation_and_Modeling_(MYE029)-blue.svg)]()
[![Institution](https://img.shields.io/badge/Institution-University_of_Ioannina-red.svg)]()
[![Language](https://img.shields.io/badge/Language-Python_%7C_Bash-orange.svg)]()

This repository contains the laboratory assignments, automation scripts, and project reports for the Simulation and Modeling of Computer Systems course at the University of Ioannina, Department of Computer Science & Engineering.

The projects focus on evaluating system performance through real-world benchmarking and discrete-event simulation models using **Python**, **Bash**, and various Linux profiling tools.

**Team Members:**
* Giannis Fillis, AM: 5380
* Konstantinos Zois, AM: 5226

---

## 📖 Table of Contents
1. [Project 1: Performance Analysis of MariaDB in Virtualization Environments](#project-1-performance-analysis-of-mariadb-in-virtualization-environments)
2. [Project 2: Simulation of Heterogeneous Server Clusters](#project-2-simulation-of-heterogeneous-server-clusters)
3. [Execution and Usage](#execution-and-usage)

---

## 🗄️ Project 1: Performance Analysis of MariaDB in Virtualization Environments

### Overview
The first exercise evaluates how different virtualization environments and storage layers affect the performance of the MariaDB Relational Database Management System. 

### Environment & Tools
* **OS:** Debian 11 Virtual Machine.
* **Database:** MariaDB (InnoDB storage engine).
* **Virtualization:** Docker (Containers, Overlay2 layered filesystem, ext4 volumes).
* **Benchmarking Tool:** Yahoo! Cloud Serving Benchmark (YCSB).
* **Profiling Tools:** `perf`, `mpstat`, `vmstat`, `iostat`.

### Implementation Details
* **Storage Configurations Tested:** 
  1. Native execution directly on the host system.
  2. Docker container with data stored in the writable layered filesystem (Overlay2).
  3. Docker container with data stored in a dedicated ext4 volume.
* **Workloads:** We utilized YCSB to generate three distinct synthetic workloads:
  * **Workload A:** 50% Reads / 50% Updates.
  * **Workload B:** 95% Reads / 5% Updates.
  * **Workload C:** 5% Reads / 95% Updates.
* **Concurrency:** Tested under varying concurrent client threads (1, 8, 16, and 32).
* **Automation:** A custom Python script (`sim_script.py`) automates database initialization, YCSB workload execution, resource monitoring, and 95% confidence interval calculations.

### Key Findings
* **Performance Winner:** The native deployment consistently outperformed the Dockerized versions (layered and volume) in terms of throughput and read/update latency across all workloads.
* **Container Overhead:** Dockerized databases experienced negative scaling after 16 threads, reaching saturation and performance degradation faster than the native setup. 
* **CPU Bottlenecks:** Analysis using `perf record` and `perf stat` revealed that MariaDB is highly CPU-bound. Container setups showed an increase in CPU cycles and context switches due to higher I/O overhead from the virtualized filesystems.

---

## 🖥️ Project 2: Simulation of Heterogeneous Server Clusters

### Overview
The second project involves building a discrete-event simulator to study load balancing algorithms in a heterogeneous cluster consisting of 1 dispatcher and 11 worker servers with varying processing speeds (Fast, Medium, Slow).

### Environment & Tools
* **Language:** Python.
* **Simulation Library:** `Ciw` (Discrete-event simulation library for open queueing networks).

### Implementation Details
* **Cluster Architecture:** 1 Dispatcher (exponential arrival rate of 1 sec) and 11 Workers with varying exponential service rates (Fast: 4s, Medium: 8s, Slow: 12s).
* **Algorithms Implemented:**
  * **Algorithm 1 (Baseline):** Forwards requests to the worker with the shortest queue (least busy), completely oblivious to the processing speed of the nodes.
  * **Algorithm 2 (Speed-Aware):** Sorts workers by queue length. It prioritizes fast servers if their queue length is at most $d$ requests larger than the absolute shortest queue in the cluster.
* **Statistical Rigor:** The simulator runs independent replications dynamically until the mean waiting time converges within a 95% confidence interval (relative error < 5%). A warm-up period of 1 hour was simulated before recording metrics for a 24-hour window.
* **Bonus Implementation (Transient Period Analysis):** Instead of using a fixed warm-up period, an advanced MSER-like (Marginal Standard Error Rule) truncation method was implemented (`bonus_simulation.py`). The script runs 12 independent replications, tracking the waiting times of each customer. It iteratively deletes the first `l` customers until the mean waiting time stabilizes (relative difference threshold < 0.001%), dynamically calculating the true length of the transient state to ensure accurate steady-state metrics.

### Key Findings
* **Best Strategy:** Algorithm 2 with the parameter set to $d = 0$ is the optimal routing strategy. It drastically reduced the Mean Waiting Time by 68% (from 0.76s to 0.24s) compared to Algorithm 1.
* **Parameter d:** Increasing the $d$ parameter forces the dispatcher to overload the fast servers, leading to a bottleneck. Waiting times increased exponentially as $d$ grew (e.g., reaching 28.6 seconds for $d=20$), while slower nodes remained idle.
* **Utilization vs Efficiency:** Algorithm 2 ($d=0$) displayed a lower overall system utilization (63%) compared to Algorithm 1 (75%). This counter-intuitive result indicates higher efficiency: tasks were completed so quickly by the fast servers that the system remained empty for longer periods.
* **Bonus Results:** The dynamic transient period deletion method yielded nearly identical graphical and statistical results as the static 1-hour warm-up approach, proving that the simpler warm-up method was sufficiently reliable for this specific queueing system.


---

## 🚀 Execution and Usage

### Project 1
To run the automated benchmarking script, navigate to the Project 1 directory and execute it with root privileges (required for clearing filesystem caches and running `perf`):
```bash
sudo python3 sim_script.py
```
To parse the output JSON files and generate performance graphs (Throughput, Latency, Heatmaps):
```bash
python3 sum_parser.py
```

### Project 2
To run the simulation and generate the load-balancing report:
```bash
python3 run_experiments.py
```
To generate the visualizations comparing the algorithms and varying values of parameter $d$:
```bash
python3 plot_all_results.py
```
For the bonus transient-period deletion (MSER-like) simulation:
```bash
python3 run_bonus.py
python3 plot_bonus.py
```