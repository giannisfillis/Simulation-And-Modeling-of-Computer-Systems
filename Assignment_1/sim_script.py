# Konstantinos Zois 5226
# Ioannis Fillis 5380

import os
import subprocess
import time
import math
import re
from statistics import mean, stdev
#from scipy.stats import t

# setting the params
YCSB_HOME = "/home/user/Benchmarks/ycsb-0.17.0"
SCRIPTS = "/home/user/Scripts/mariadb.sh"
TMP_DIR = "/tmp/"
ALPHA = 0.05 
INITIAL_RUNS = 3
MAX_RUNS = 10#30

#  setting up the workload settings
workloads = [{"name": "workloada", "path": "workloads/workloada"}, {"name": "workloadb", "path": "workloads/workloadb"}, {"name": "workloadc", "path": "workloads/workloadc"}]
threads_list = [1,8,16,32]
db_hosts = ["native", "layered", "volume"]

# buffer pool size = 128 mb



# workload 162 mb > buffer pool 
# size of a tuple: (10 * 255) + 191 = 2555+ 191 = 2.741 bytes = 2.7 KB
#  60000 * 2.7 kb = 162 mb
ycsb_recordcount = 60000 
ycsb_operationcount = 120000
ycsb_fieldcount = 10 
ycsb_fieldlength = 255



chosen_metric = "OVERALL - Throughput(ops/sec)"



# helper functions
def run_cmd(cmd, shell=False, timeout=None):
    print("RUN:", " ".join(cmd) if isinstance(cmd, list) else cmd)
    return subprocess.run(cmd, shell=shell, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)

def init_db_mode(db_host):
    if db_host == "native":
        param = "create-native"
    elif db_host == "layered":
        param = "create-layered"
    else:
        param = "create-volume"
    run_cmd([SCRIPTS, param])

def delete_db_mode(db_host):
    if db_host == "native":
        param = "delete-native"
    elif db_host == "layered":
        param = "delete-layered"
    else:
        param = "delete-volume"
    run_cmd([SCRIPTS, param])

    if db_host in ["layered", "volume"]:
        print("Cleaning up unused Docker layers...")
        run_cmd(["docker", "volume", "prune", "-f"])
 
def restart_db(db_host):
    # stop then start
    if db_host == "native":
        run_cmd([SCRIPTS, "stop-native"])
        time.sleep(2)
        run_cmd([SCRIPTS, "start-native"])
    elif db_host == "layered":
        run_cmd([SCRIPTS, "stop-layered"])
        time.sleep(2)
        run_cmd([SCRIPTS, "start-layered"])
    else:
        run_cmd([SCRIPTS, "stop-volume"])
        time.sleep(2)
        run_cmd([SCRIPTS, "start-volume"])
    time.sleep(3)

def start_monitors(tag):
    # start mpstat,iostat,vmstat in background and send to files
    mp = subprocess.Popen(["mpstat", "1"], stdout=open(f"{TMP_DIR}/mpstat_{tag}.out","w"), stderr=subprocess.DEVNULL)
    io = subprocess.Popen(["iostat", "-x", "1"], stdout=open(f"{TMP_DIR}/iostat_{tag}.out","w"), stderr=subprocess.DEVNULL)
    vm = subprocess.Popen(["vmstat", "1"], stdout=open(f"{TMP_DIR}/vmstat_{tag}.out","w"), stderr=subprocess.DEVNULL)
    return (mp, io, vm)

def stop_monitors(procs):
    for p in procs:
        try:
            p.terminate()
        except Exception:
            pass
    time.sleep(1)

def clear_fs_cache():
    run_cmd(["/bin/sh", "-c", "echo 3 > /proc/sys/vm/drop_caches"], shell=False)


def run_ycsb_load(properties_file, workload_path):
    cmd = [f"{YCSB_HOME}/bin/ycsb.sh", "load", "jdbc",
            "-P", workload_path,
            "-P", properties_file,
            "-p", f"recordcount={ycsb_recordcount}",
            "-p", f"fieldcount={ycsb_fieldcount}",
            "-p", f"fieldlength={ycsb_fieldlength}"]
    p = run_cmd(cmd)
    print(p.stdout)
    if p.returncode != 0:
        print("YCSB LOAD failed:", p.stderr)

def run_ycsb_run(properties_file, workload_path, threads, out_file):
    cmd = [f"{YCSB_HOME}/bin/ycsb.sh", "run", "jdbc",
            "-P", workload_path,
            "-P", properties_file,
            "-threads", str(threads),
            "-p", f"operationcount={ycsb_operationcount}"]
    with open(out_file, "w") as fo:
        proc = subprocess.Popen(cmd, stdout=fo, stderr=subprocess.PIPE, text=True)
        proc.wait()
    return

def parse_ycsb_results(file_path):
    metrics = {}

    pattern = re.compile(r'^\[([A-Za-z0-9]+)\],\s*([A-Za-z0-9\-/() ]+),\s*([\d\.]+)')

    with open(file_path, "r") as f:
        for line in f:
            m = pattern.match(line)
            if m:
                group = m.group(1)
                key = f"{group} - {m.group(2)}"
                val = float(m.group(3))
                metrics[key] = val

    return metrics
    
def compute_ci95(values):
    n = len(values)
    if n < 2: # an kai logika den xreiazetai, alla etsi gia asfaleia
        return (mean(values), 0.0, 0.0)
    avg = mean(values)
    sd = stdev(values)

    # t table gia ton ypologismo tou ci
    t_table = {
            1: 12.71, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
            6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228
        }
    t_critical = t_table.get(n) 
    
    ci95 = t_critical * sd / math.sqrt(n)

    return (avg, sd, ci95)

# main function for automation
import json

def experiment_for(db_host, workload, threads):
    tag_base = f"{db_host}_{workload['name']}_{threads}"
    properties_file = f"{YCSB_HOME}/jdbc-binding/conf/db.properties" if db_host=="native" else f"{YCSB_HOME}/jdbc-binding/conf/db.container.properties"

    # init DB
    init_db_mode(db_host)

    # load phase ,only one time
    print("=== LOAD PHASE ===")
    run_ycsb_load(properties_file, f"{YCSB_HOME}/{workload['path']}")

    runs = 0
    need_more_runs = True
    throughput_values = []
    monitor_per_run = []
    core_metrics_per_run = []
    
    while need_more_runs and runs < MAX_RUNS:
        runs += 1
        tag = f"{tag_base}_run{runs}"
        print(f"--- Run #{runs} for {tag} ---")

        restart_db(db_host)

        # starting the monitors
        procs = start_monitors(tag)

        # clearing caches
        clear_fs_cache()

        # start running ycsb
        out_file = f"{TMP_DIR}/results_{tag}.txt"
        run_ycsb_run(properties_file, f"{YCSB_HOME}/{workload['path']}", threads, out_file)

        # stop the monitors
        stop_monitors(procs)

        # parsing ycsb results
        metrics = parse_ycsb_results(out_file)
        throughput_values.append(metrics.get(chosen_metric, 0.0))
        
        core_metrics_per_run.append(parse_ycsb_core_metrics(out_file))


        # parsing monitor outputs
        mpstat_file = f"{TMP_DIR}/mpstat_{tag}.out"
        iostat_file = f"{TMP_DIR}/iostat_{tag}.out"
        vmstat_file = f"{TMP_DIR}/vmstat_{tag}.out"

        avg_mp = parse_average_mpstat(mpstat_file)
        avg_io = parse_average_iostat(iostat_file)
        avg_vm = parse_average_vmstat(vmstat_file)

        monitor_per_run.append({
            "mpstat": avg_mp,
            "iostat": avg_io,
            "vmstat": avg_vm
        })

        # check if we need more runs 
        if runs >= INITIAL_RUNS:
            avg, sd, ci95 = compute_ci95(throughput_values)
            rel = ci95 / avg if avg != 0 else float('inf')
            print(f"After {runs} runs: mean={avg:.3f}, sd={sd:.3f}, ci95={ci95:.3f}, rel_CI={rel:.4f}")
            if rel < ALPHA:
                need_more_runs = False

    delete_db_mode(db_host)

    # compute final throughput stats
    avg_throughput, sd_throughput, ci95_throughput = compute_ci95(throughput_values) if throughput_values else (0.0, 0.0, 0.0)
    
    #core_metrics = parse_ycsb_core_metrics(out_file)
    final_core_metrics = compute_overall_avg(core_metrics_per_run)

    overall_mp = compute_overall_avg([m["mpstat"] for m in monitor_per_run])
    overall_io = compute_overall_avg([m["iostat"] for m in monitor_per_run])
    overall_vm = compute_overall_avg([m["vmstat"] for m in monitor_per_run])
    

    summary = {
        "db_host": db_host,
        "workload": workload['name'],
        "threads": threads,
        "runs": runs,
        "mean_throughput": avg_throughput,
        "sd_throughput": sd_throughput,
        "ci95_throughput": ci95_throughput,
	"ycsb_core_metrics_per_run": core_metrics_per_run,
        "ycsb_core_metrics": final_core_metrics,
        "monitor_per_run": monitor_per_run,   # list of per-run averages
        "monitor_overall_avg": {               # averages across all runs
            "mpstat": overall_mp,
            "iostat": overall_io,
            "vmstat": overall_vm
        }
    }

    # save to json
    json_file = f"{TMP_DIR}/summary_{db_host}_{workload['name']}_{threads}.json"
    with open(json_file, "w") as fo:
        json.dump(summary, fo, indent=2)

    return summary

def compute_overall_avg(dict_list):
    if not dict_list:
        return {}
    
    result = {}
    keys = dict_list[0].keys()
    
    for k in keys:
        vals = [d[k] for d in dict_list if d[k] is not None]
        result[k] = mean(vals) if vals else None

    return result

    
def parse_ycsb_core_metrics(file_path):
    metrics = {
        "read_avg_latency_us": 0,
        "read_95th_us": 0,
        "read_99th_us": 0,
        "update_avg_latency_us": 0,
        "update_95th_us": 0,
        "update_99th_us": 0,
        "runtime_ms": 0
    }


    pattern = re.compile(r'^\[([A-Za-z]+)\],\s*([A-Za-z0-9()]+),\s*([\d\.]+)')

    with open(file_path, "r") as f:
        for line in f:
            m = pattern.match(line)
            if not m:
                continue

            group = m.group(1)      
            metric = m.group(2) 
            value = float(m.group(3))

            # read metrics 
            if group == "READ":
                if metric == "AverageLatency(us)":
                    metrics["read_avg_latency_us"] = value
                elif metric == "95thPercentileLatency(us)":
                    metrics["read_95th_us"] = value
                elif metric == "99thPercentileLatency(us)":
                    metrics["read_99th_us"] = value

            #  update metrics 
            elif group == "UPDATE":
                if metric == "AverageLatency(us)":
                    metrics["update_avg_latency_us"] = value
                elif metric == "95thPercentileLatency(us)":
                    metrics["update_95th_us"] = value
                elif metric == "99thPercentileLatency(us)":
                    metrics["update_99th_us"] = value

            # runtime metric
            elif group == "OVERALL" and metric == "RunTime(ms)":
                metrics["runtime_ms"] = value

    return metrics

        

# the parser for the mpstat
def parse_average_mpstat(file_path):
    values = []
    with open(file_path) as f:
        for line in f:
            parts = line.split()
            if len(parts) < 5:
                continue
            cpu = parts[2]
            if cpu.lower() == "cpu":
                continue
            if cpu.lower() != "all":
                continue  
            try:
                user = float(parts[3])
                system = float(parts[5])
                idle = float(parts[-1])
                values.append((user, system, idle))
            except ValueError:
                continue
    if not values:
        return {"%user": 0.0, "%system": 0.0, "%idle": 0.0}
    avg_user = mean(v[0] for v in values)
    avg_system = mean(v[1] for v in values)
    avg_idle = mean(v[2] for v in values)
    return {"%user": avg_user, "%system": avg_system, "%idle": avg_idle}



# the parser for the iostat
def parse_average_iostat(file_path):
    values = []
    with open(file_path) as f:
        for line in f:
            parts = line.split()
            if not parts or parts[0].lower() != "sda":
                continue
            try:
                r_s = float(parts[1])
                w_s = float(parts[7])
                util = float(parts[-1])
                values.append((r_s, w_s, util))
            except (IndexError, ValueError):
                continue
    if not values:
        return {"r/s": 0.0, "w/s": 0.0, "%util": 0.0}
    avg_r_s = mean(v[0] for v in values)
    avg_w_s = mean(v[1] for v in values)
    avg_util = mean(v[2] for v in values)
    return {"r/s": avg_r_s, "w/s": avg_w_s, "%util": avg_util}



# the parser for the vmstat
def parse_average_vmstat(file_path):
    columns = ["r","b","swpd","free","buff","cache","si","so","bi","bo","in","cs","us","sy","id","wa","st"]
    values = {col: [] for col in columns}

    with open(file_path) as f:
        for line in f:
            parts = line.split()
            if len(parts) < len(columns):
                continue
            # for skipping header lines
            if any(c.isalpha() for c in parts[:len(columns)]):
                continue
            try:
                for i, col in enumerate(columns):
                    values[col].append(float(parts[i]))
            except ValueError:
                continue

    avg_values = {col: mean(vals) if vals else 0.0 for col, vals in values.items()}
    return avg_values



def main():
    results = []

    # setting the cache settings
    run_cmd(["/bin/sh", "-c", "echo 500 > /proc/sys/vm/dirty_expire_centisecs"], shell=False)
    run_cmd(["/bin/sh", "-c", "echo 100 > /proc/sys/vm/dirty_writeback_centisecs"], shell=False)

    for db_host in db_hosts:
        for workload in workloads:
            for th in threads_list:
                print(f"\n=== START EXP: db={db_host}, workload={workload['name']}, threads={th} ===")
                summary = experiment_for(db_host, workload, th)
                results.append(summary)

                with open(f"{TMP_DIR}/summary_{db_host}_{workload['name']}_{th}.json", "w") as fo:
                    import json
                    json.dump(summary, fo, indent=2)

    print("\n=== ALL EXPERIMENTS DONE ===")
    for r in results:
        print(r)

if __name__ == "__main__":
    main()
    
