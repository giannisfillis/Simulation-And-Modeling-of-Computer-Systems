import re
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.cm as cm

# parse the report_output.txt file
def parse_report(filename):
    data = []
    current_scenario = {}
    
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()

    sections = content.split('--- Experiment Input ---')
    
    for section in sections[1:]: # skip preamble
        scenario = {}
        
        alg_match = re.search(r'Algorithm (\d+)(?: \(d=(\d+)\))?', section)
        if alg_match:
            alg_num = int(alg_match.group(1))
            d_val = int(alg_match.group(2)) if alg_match.group(2) else None
            scenario['algorithm'] = alg_num
            scenario['d_param'] = d_val if d_val is not None else -1 # -1 for Alg 1
            scenario['label'] = f"Alg {alg_num}" + (f" (d={d_val})" if d_val is not None else "")
        
        # extracting metrics
        # b) throughput
        tp_match = re.search(r'Mean Throughput:\s+([\d\.]+)', section)
        if tp_match:
            scenario['throughput'] = float(tp_match.group(1))
            
        # c) total util
        tu_match = re.search(r'Mean Total Utilization:\s+([\d\.]+)%', section)
        if tu_match:
            scenario['total_util'] = float(tu_match.group(1))
            
        # d) node util
        node_utils = {}
        node_matches = re.findall(r'\s+(\d+)\s+(?:Slow|Medium|Fast)\s+([\d\.]+)%', section)
        for nid, u_val in node_matches:
            node_utils[int(nid)] = float(u_val)
        
        scenario['node_utils'] = node_utils
        
        if 'throughput' in scenario:
            data.append(scenario)
            
    return data

def create_plots(data):
    alg1 = next((x for x in data if x['algorithm'] == 1), None)
    alg2_data = [x for x in data if x['algorithm'] == 2]
    alg2_data.sort(key=lambda x: x['d_param'])
    
    d_values = [x['d_param'] for x in alg2_data]
    

    # plot1: throughput (Metric b)
    plt.figure(figsize=(10, 6))
    tp_alg2 = [x['throughput'] for x in alg2_data]
    
    plt.plot(d_values, tp_alg2, marker='o', label='Alg 2', color='purple')
    if alg1:
        plt.axhline(y=alg1['throughput'], color='blue', linestyle='--', label='Alg 1 (Baseline)')
        
    plt.title('Μέσος Ρυθμός Εξυπηρέτησης (Throughput) vs d')
    plt.xlabel('Παράμετρος d')
    plt.ylabel('Throughput (jobs/sec)')
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.legend()
    plt.tight_layout()
    plt.savefig('metric_beta_throughput.png')
    plt.close()

    # plot2: mean total util (Metric c)
    plt.figure(figsize=(10, 6))
    util_alg2 = [x['total_util'] for x in alg2_data]
    
    plt.plot(d_values, util_alg2, marker='s', label='Alg 2', color='green')
    if alg1:
        plt.axhline(y=alg1['total_util'], color='blue', linestyle='--', label='Alg 1 (Baseline)')
        
    plt.title('Μέση Συνολική Χρησιμοποίηση (Total Utilization) vs d')
    plt.xlabel('Παράμετρος d')
    plt.ylabel('Total Utilization (%)')
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.legend()
    plt.tight_layout()
    plt.savefig('metric_gamma_total_util.png')
    plt.close()


    # plot3: node utilization (metric d)
    # view A: Alg 1 vs Alg 2 (d=0)
    best_alg2 = next((x for x in alg2_data if x['d_param'] == 0), None)
    
    if alg1 and best_alg2:
        nodes = sorted(alg1['node_utils'].keys())
        x = np.arange(len(nodes))
        width = 0.35
        
        plt.figure(figsize=(12, 6))
        u1 = [alg1['node_utils'][n] for n in nodes]
        u2 = [best_alg2['node_utils'][n] for n in nodes]
        
        plt.bar(x - width/2, u1, width, label='Alg 1', color='skyblue')
        plt.bar(x + width/2, u2, width, label='Alg 2 (d=0)', color='orange')
        
        plt.xlabel('Worker Nodes')
        plt.ylabel('Utilization (%)')
        plt.title('Σύγκριση Χρησιμοποίησης: Alg 1 vs Alg 2 (d=0)')
        plt.xticks(x, nodes)
        plt.ylim(0, 115)
        plt.legend()
        plt.grid(axis='y', linestyle='--', alpha=0.5)
        plt.tight_layout()
        plt.savefig('metric_delta_nodes_comparison.png')
        plt.close()

    # view B: αlg 2 εvolution (d=1, 2, 5, 10, 20)
    target_ds = [1, 2, 5, 10, 20]
    alg2_subset = [x for x in alg2_data if x['d_param'] in target_ds]
    
    if alg2_subset:
        plt.figure(figsize=(14, 7))
        nodes = sorted(alg2_subset[0]['node_utils'].keys())
        x = np.arange(len(nodes))
        width = 0.8 / len(alg2_subset)
        
        cmap = cm.get_cmap('viridis')
        norm = plt.Normalize(0, len(alg2_subset)-1)
        
        for i, scen in enumerate(alg2_subset):
            offset = (i - len(alg2_subset)/2) * width + width/2
            vals = [scen['node_utils'][n] for n in nodes]
            color = cmap(norm(i))
            plt.bar(x + offset, vals, width, label=f"d={scen['d_param']}", color=color)
            
        plt.xlabel('Worker Nodes')
        plt.ylabel('Utilization (%)')
        plt.title('Εξέλιξη Χρησιμοποίησης Αλγόριθμου 2 (για d > 0)')
        plt.xticks(x, nodes)
        plt.ylim(0, 115)
        plt.legend(title='Parameter d')
        plt.grid(axis='y', linestyle='--', alpha=0.5)
        plt.tight_layout()
        plt.savefig('metric_delta_nodes_evolution.png')
        plt.close()

data = parse_report('report_output.txt')
if data:
    create_plots(data)
    print("Plots created successfully.")
else:
    print("No data found to plot.")
