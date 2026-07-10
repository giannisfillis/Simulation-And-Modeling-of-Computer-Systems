import ciw
import math
import random
import numpy as np

# t table for 95% Confidence
T_TABLE_95 = {
    1: 12.71, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    30: 2.042, 40: 2.021, 60: 2.000, 100: 1.984, 1000: 1.962
}

def get_t_crit_95(n):
    df = n - 1
    if df < 1: return 12.71
    if df in T_TABLE_95: return T_TABLE_95[df]
    if df > 1000: return 1.960
    available_dfs = sorted(T_TABLE_95.keys())
    selected_df = 1
    for d in available_dfs:
        if d <= df: selected_df = d
        else: break
    return T_TABLE_95[selected_df]

def RoutingDecision1(simulation):
    num_workers = simulation.params['num_workers']
    worker_ids = list(range(2, 2 + num_workers))
    busyness = {nid: simulation.nodes[nid].number_of_individuals for nid in worker_ids}
    sorted_workers = sorted(busyness.keys(), key=lambda x: (busyness[x], x))
    return sorted_workers[0]

def RoutingDecision2(simulation, d_param):
    num_workers = simulation.params['num_workers']
    worker_ids = list(range(2, 2 + num_workers))
    busyness = {nid: simulation.nodes[nid].number_of_individuals for nid in worker_ids}
    sorted_workers = sorted(busyness.keys(), key=lambda x: (busyness[x], x))
    best_node_id = sorted_workers[0]
    
    if best_node_id >= 10:
        return best_node_id
    
    found_fast = False
    chosen_node = best_node_id
    for node_id in sorted_workers:
        if node_id >= 10: 
            if busyness[node_id] <= busyness[best_node_id] + d_param:
                chosen_node = node_id
                found_fast = True
                break
    return chosen_node if found_fast else best_node_id

class DispatcherNode(ciw.Node):
    def next_node(self, ind):
        alg = self.simulation.algorithm_type
        d = self.simulation.d_param
        if alg == 1:
            return self.simulation.nodes[RoutingDecision1(self.simulation)]
        elif alg == 2:
            return self.simulation.nodes[RoutingDecision2(self.simulation, d)]

def create_lab_network(params):
    arrival_dists = [ciw.dists.Exponential(rate=1.0)] + [ciw.dists.NoArrivals() for _ in range(params['num_workers'])]
    service_dists = [ciw.dists.Deterministic(value=0.0)] 
    means = params['service_means']
    service_dists += [ciw.dists.Exponential(rate=1.0/means['slow']) for _ in range(5)]
    service_dists += [ciw.dists.Exponential(rate=1.0/means['medium']) for _ in range(3)] 
    service_dists += [ciw.dists.Exponential(rate=1.0/means['fast']) for _ in range(3)]

    total_nodes = params['num_workers'] + 1
    routing = [[0.0]*total_nodes for _ in range(total_nodes)]
    number_of_servers = [1] * total_nodes

    return ciw.create_network(
        arrival_distributions=arrival_dists,
        service_distributions=service_dists,
        routing=routing,
        number_of_servers=number_of_servers
    )

# return_raw: kathorizei an trexoume m anexartites epanalipseis gia na vroume to transiet period 
def _run_single_replication(alg_type, d_val, sim_time, warmup_time, params, seed, return_raw=False):
    ciw.seed(seed)
    N = create_lab_network(params)
    node_classes = [DispatcherNode] + [ciw.Node]*params['num_workers']
    Q = ciw.Simulation(N, node_class=node_classes)
    
    Q.algorithm_type = alg_type
    Q.d_param = d_val
    Q.params = params 
    
    # run_duration = sim_time: stin ektelesi gia ipologismo transiet period 
    # run_duration = sim_time + warmup_time: stin kanoniki ektelesi tou simulation me warmup = transiet phase 
    run_duration = sim_time if return_raw else (sim_time + warmup_time)

    try:
        Q.simulate_until_max_time(run_duration)
    except Exception:
        return None
    
    recs = Q.get_all_records()

    # gia ipologismo transiet phase 
    if return_raw:
        sorted_recs = sorted(recs, key=lambda r: r.arrival_date)
        return [(r.waiting_time, r.arrival_date) for r in sorted_recs]
    # ---------------------------------------------------------

    # normal simulation

    valid_recs = [r for r in recs if r.arrival_date > warmup_time]
    
    if not valid_recs: return None

    waits = [r.waiting_time for r in valid_recs]
    mean_wait = sum(waits) / len(waits) if waits else 0
    total_jobs_finished = len(valid_recs)
    throughput = total_jobs_finished / (sim_time) # sim_time is the collection window
    
    # utilization 
    observation_time = sim_time  # steady state 
    
    # records for each node
    node_records = {i: [] for i in range(2, 13)}  # 2-12
    
    for rec in valid_recs:
        node_id = rec.node
        if node_id in node_records:
            node_records[node_id].append(rec)
    
    utilizations = {}
    for node_id in range(2, 13):
        recs_for_node = node_records[node_id]
        
        if not recs_for_node:
            utilizations[node_id] = 0.0
            continue
        
        # total busy time
        total_busy = sum(r.service_time for r in recs_for_node)
        
        # util per node
        utilizations[node_id] = total_busy / observation_time
    
    # total util
    avg_total_util = sum(utilizations.values()) / len(utilizations)

    return mean_wait, throughput, avg_total_util, utilizations



def calculate_transient_period(alg, d, params, sim_time):
    print(f"   [Transient Analysis] Calculating warmup (Initial Data Deletion) for Alg={alg}, d={d}...")
    
    m_reps = 12
    raw_waits = []
    raw_times = []
    min_len = float('inf')

    # 1) m replications
    for i in range(m_reps):
        seed = 99900 + (alg*100) + (d*10) + i
        res = _run_single_replication(alg, d, sim_time, 0, params, seed, return_raw=True)
        if res:
            w = [x[0] for x in res]
            t = [x[1] for x in res]
            raw_waits.append(w)
            raw_times.append(t)
            if len(w) < min_len: min_len = len(w)
    
    if not raw_waits: return 0.0

    # 2) total mean
    matrix = np.array([row[:min_len] for row in raw_waits])
    x_bar_j = np.mean(matrix, axis=0)

    # 3) iterative deletion
    grand_means = []
    l_vals = []
    step = 50
    limit = int(min_len * 0.4)

    for l in range(0, limit, step):
        current_mean = np.mean(x_bar_j[l:])
        grand_means.append(current_mean)
        l_vals.append(l)

    # 4) find knee - threshold check
    final_mean = grand_means[-1]
    threshold = 0.001 
    optimal_l = 0

    for i, val in enumerate(grand_means):
        diff = abs((val - final_mean) / final_mean) if final_mean > 0 else 0
        if diff <= threshold:
            # Look ahead check
            is_stable = True
            for k in range(1, 4):
                if i + k < len(grand_means):
                    d_fut = abs((grand_means[i+k] - final_mean) / final_mean)
                    if d_fut > threshold:
                        is_stable = False
                        break
            if is_stable:
                optimal_l = l_vals[i]
                break
    
    # calculate optimal l and warmup time (transiet period)
    warmup_time = raw_times[0][optimal_l] if optimal_l < len(raw_times[0]) else 0.0
    if warmup_time < 60: warmup_time = 60.0 # orizoume 60 elaxisto

    print(f"   -> Detected Transient: {optimal_l} customers (~{warmup_time:.1f} sec)")
    return warmup_time, optimal_l



def run_simulation_scenario(alg, d, sim_time, params):
     
    calculated_warmup, calculated_optimal_l = calculate_transient_period(alg, d, params, sim_time)

    replications_data = {
        'waits': [], 
        'throughputs': [], 
        'total_utils': [], 
        'node_utils': {i: [] for i in range(2, 2 + params['num_workers'])}
    }
    
    n = 0
    min_reps = 5
    max_reps = 30
    target_rel_error = 0.05
    converged = False

    print(f"   [Simulator] Running Production Reps (Warmup={calculated_warmup:.1f}s)...", end="", flush=True)
    
    while n < max_reps:
        unique_seed = (alg * 1000) + (d * 100) + n 
 
        res = _run_single_replication(alg, d, sim_time, calculated_warmup, params, unique_seed)
        
        if res:
            mw, tp, avg_u, u_dict = res
            
            replications_data['waits'].append(mw)
            replications_data['throughputs'].append(tp)
            replications_data['total_utils'].append(avg_u)
            
            for nid, val in u_dict.items():
                replications_data['node_utils'][nid].append(val)
                
            n += 1
        
        if n >= min_reps:
            data = replications_data['waits']
            mean_val = np.mean(data)
            std_val = np.std(data, ddof=1)
            
            if mean_val > 0:
                t_crit = get_t_crit_95(n)
                half_width = t_crit * (std_val / math.sqrt(n))
                rel_error = half_width / mean_val
                
                if rel_error <= target_rel_error:
                    print(f" Converged at N={n} (Err={rel_error:.2%})")
                    converged = True
                    break
    
    if not converged:
        print(f" Stopped at Max Reps N={n}")

    if n > 0:
        waits = replications_data['waits']
        mean_w = float(np.mean(waits))
        std_w = float(np.std(waits, ddof=1))
        t_crit = get_t_crit_95(n)
        ci_hw = float(t_crit * (std_w / math.sqrt(n)))
        
        return {
            "algorithm": alg,
            "d_param": d,
            "replications_count": n,
            "calculated_warmup_time": calculated_warmup, 
            "optimal_l": calculated_optimal_l,
            "metrics": {
                "mean_waiting_time": mean_w,
                "confidence_interval_half_width": ci_hw,
                "mean_throughput": float(np.mean(replications_data['throughputs'])),
                "mean_total_utilization": float(np.mean(replications_data['total_utils'])),
                "utilization_per_node": {str(k): float(np.mean(v)) for k, v in replications_data['node_utils'].items()}
            }
        }
    return None
