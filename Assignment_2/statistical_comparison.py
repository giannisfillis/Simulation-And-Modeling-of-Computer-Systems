import json
import math
import numpy as np

# t-distribution
T_TABLE_95 = {
    1: 12.71, 10: 2.228, 15: 2.131, 20: 2.086, 
    30: 2.042, 40: 2.021, 60: 2.000, 100: 1.984, 1000: 1.962
}

def get_t_crit(df):
    available = sorted(T_TABLE_95.keys())
    selected = 1
    for d in available:
        if d <= df: selected = d
        else: break
    return T_TABLE_95[selected]

def load_data():
    try:
        with open("simulation_results.json", 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("Δεν βρέθηκε το simulation_results.json")
        return []

def calculate_stats(scen_data):
    
    n = scen_data['replications_count']
    mean = scen_data['metrics']['mean_waiting_time']
    ci_hw = scen_data['metrics']['confidence_interval_half_width']
    
    t_val = get_t_crit(n - 1)
    std_dev = (ci_hw * math.sqrt(n)) / t_val
    
    return mean, std_dev, n

def welch_confidence_interval(m1, s1, n1, m2, s2, n2):
    diff_mean = m1 - m2
    se_diff = math.sqrt((s1**2 / n1) + (s2**2 / n2))
    
    num = ((s1**2 / n1) + (s2**2 / n2))**2
    den = ((s1**2 / n1)**2 / (n1 - 1)) + ((s2**2 / n2)**2 / (n2 - 1))
    df = int(num / den)
    
    t_crit = get_t_crit(df)
    half_width = t_crit * se_diff
    
    return diff_mean, half_width, df

def main():
    data = load_data()
    if not data: return

    # find alg1
    alg1 = next((x for x in data if x['algorithm'] == 1), None)
    if not alg1: return

    # find best alg2
    alg2_list = [x for x in data if x['algorithm'] == 2]
    best_alg2 = min(alg2_list, key=lambda x: x['metrics']['mean_waiting_time'])
    
    print(f"--- Στατιστική Σύγκριση ---")
    print(f"Σύστημα 1: Alg 1")
    print(f"Σύστημα 2: Alg 2 (d={best_alg2['d_param']})")
    
    #get stats
    m1, s1, n1 = calculate_stats(alg1)
    m2, s2, n2 = calculate_stats(best_alg2)
    
    diff, hw, df = welch_confidence_interval(m1, s1, n1, m2, s2, n2)
    
    lower = diff - hw
    upper = diff + hw
    
    print(f"\nΔιαφορά Μέσων (Alg1 - Alg2): {diff:.4f}")
    print(f"95% CI Διαφοράς: [{lower:.4f}, {upper:.4f}] (df={df})")
    
    print("\n--- ΣΥΜΠΕΡΑΣΜΑ ---")
    if lower > 0:
        print(f"Το διάστημα είναι εξ ολοκλήρου ΘΕΤΙΚΟ.")
        print(f"   Άρα μ1 > μ2 με 95% βεβαιότητα.")
        print(f"   Ο Αλγόριθμος 2 πετυχαίνει στατιστικά χαμηλότερο χρόνο αναμονής.")
    elif upper < 0:
        print(f" Το διάστημα είναι εξ ολοκλήρου ΑΡΝΗΤΙΚΟ.")
        print(f"   Άρα μ1 < μ2. Ο Αλγόριθμος 1 είναι καλύτερος.")
    else:
        print(f" Το διάστημα περιέχει το 0.")
        print(f"   ΔΕΝ υπάρχει στατιστικά σημαντική διαφορά μεταξύ των αλγορίθμων.")

    u1 = alg1['metrics']['mean_total_utilization']
    u2 = best_alg2['metrics']['mean_total_utilization']
    print(f"\nΜέση Χρησιμοποίηση: Alg1={u1:.2%}, Alg2={u2:.2%}")
    if u2 > u1:
        print("Ο Alg 2 έχει υψηλότερη χρησιμοποίηση.")
    else:
        print("Ο Alg 2 ΔΕΝ έχει υψηλότερη χρησιμοποίηση.")

if __name__ == "__main__":
    main()