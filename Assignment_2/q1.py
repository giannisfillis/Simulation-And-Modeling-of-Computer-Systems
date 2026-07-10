import json
import matplotlib.pyplot as plt

def load_results():
    try:
        with open("bonus_results.json", 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("Δεν βρέθηκε το αρχείο bonus_results.json!")
        return []

def plot_final_metrics(data):
    alg2_data = [x for x in data if x['algorithm'] == 2]
    alg2_data.sort(key=lambda x: x['d_param'])

    if not alg2_data:
        print("Δεν βρέθηκαν δεδομένα για τον Αλγόριθμο 2.")
        return

    d_values = [x['d_param'] for x in alg2_data]
    wait_times = [x['metrics']['mean_waiting_time'] for x in alg2_data]
    
    total_utils = [x['metrics']['mean_total_utilization'] * 100 for x in alg2_data]


    # plot 1: μεσος χρινος αναμονης vs d
    plt.figure(figsize=(10, 6))
    plt.plot(d_values, wait_times, marker='o', linestyle='-', color='tab:blue', linewidth=2)
    
    plt.title('Επίδραση του d στον Μέσο Χρόνο Αναμονής (Alg 2)')
    plt.xlabel('Παράμετρος d')
    plt.ylabel('Μέσος Χρόνος Αναμονής (sec)')
    plt.grid(True, linestyle='--', alpha=0.7)
    
    for i, txt in enumerate(wait_times):
        plt.annotate(f"{txt:.2f}s", (d_values[i], wait_times[i]), 
                     textcoords="offset points", xytext=(0,10), ha='center', color='blue')

    plt.tight_layout()
    plt.savefig('final_plot_wait_time.png')
    plt.close()
    print("Δημιουργήθηκε: final_plot_wait_time.png")

    # plot2: μεση συνολικη χρησιμοποιηση vs d
    plt.figure(figsize=(10, 6))
    plt.plot(d_values, total_utils, marker='s', linestyle='-', color='tab:green', linewidth=2)
    
    plt.title('Επίδραση του d στη Μέση Συνολική Χρησιμοποίηση (Alg 2)')
    plt.xlabel('Παράμετρος d')
    plt.ylabel('Μέση Συνολική Χρησιμοποίηση (%)')
    plt.grid(True, linestyle='--', alpha=0.7)
    
    for i, txt in enumerate(total_utils):
        plt.annotate(f"{txt:.1f}%", (d_values[i], total_utils[i]), 
                     textcoords="offset points", xytext=(0,10), ha='center', color='darkgreen')

    plt.tight_layout()
    plt.savefig('final_plot_total_utilization.png')
    plt.close()
    print("Δημιουργήθηκε: final_plot_total_utilization.png")

if __name__ == "__main__":
    results = load_results()
    if results:
        plot_final_metrics(results)
