import json
import simulation as sim


CLUSTER_PARAMS = {
    'num_workers': 11,          
    'service_means': {          
        'slow': 12.0,           
        'medium': 8.0,          
        'fast': 4.0             
    }
}


def generate_report_file(filename, scenarios_data):
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("--------------------------- SIMULATION REPORT ---------------------------\n")
        f.write("\n")
        f.write("--- System Description ---\n")
        f.write("\n")
        f.write("The implementation of the Node Network System follows the configuration from Table 1. The Ciw Simulator was used.\n")
        f.write("\n")

        for entry in scenarios_data:
            alg = entry['algorithm']
            d = entry['d_param']
            metrics = entry['metrics']
            reps = entry['replications_count']
            
            f.write("==========================================\n")
            f.write("\n")
            f.write("--- Experiment Input ---\n")
            f.write("\n")
            f.write(f"Algorithm {alg}" + (f" (d={d})" if alg == 2 else "") + "\n")
            f.write("\n")
            f.write("---------------------------------\n")
            f.write("\n")
            f.write("--- Simulation Results ---\n")
            f.write("\n")
            f.write(f"Done {reps} Replications\n")
            
            mw = metrics['mean_waiting_time']
            ci = metrics['confidence_interval_half_width']
            tp = metrics['mean_throughput']
            mtu = metrics['mean_total_utilization']
            
            f.write(f"a) Mean Wait: {mw:.4f} +/- {ci:.4f} sec\n")
            f.write(f"b) Mean Throughput: {tp:.4f} jobs/sec\n")
            f.write(f"c) Mean Total Utilization: {mtu:.2%}\n")   
            f.write("d) Mean Utilization per Node:\n")
            utils = metrics['utilization_per_node']
            
            f.write("\n")
            f.write(f"   {'Node':<6} {'Type':<8} {'Util %':<10}\n")
            f.write("---------------------------------\n")
            
            for nid in sorted([int(k) for k in utils.keys()]):
                nid_str = str(nid)
                srv_type = "Slow" if nid <=6 else ("Medium" if nid <=9 else "Fast")
                u_val = utils[nid_str]
                f.write(f"   {nid:<6} {srv_type:<8} {u_val:.2%}\n")
            f.write("\n")
            f.write("\n")

def main():

    SIM_TIME = 24 * 60 * 60 
    WARMUP = 1 * 60 * 60    
    
    scenarios = [
        (1, 0), 
        (2, 0),   
        (2, 1),
        (2, 2),
        (2, 3),
        (2, 4),
        (2, 5),
        (2,10),
        (2,20)
    ]

    results_data = []
    print("Starting Simulation ...")
    
    for alg, d in scenarios:
        stats = sim.run_simulation_scenario(alg, d, SIM_TIME, WARMUP, CLUSTER_PARAMS)
        if stats:
            results_data.append(stats)

    with open("simulation_results.json", 'w') as f:
        json.dump(results_data, f, indent=4)
    
    generate_report_file("report_output.txt", results_data)
    print("\nSimulation Done.")

if __name__ == "__main__":
    main()