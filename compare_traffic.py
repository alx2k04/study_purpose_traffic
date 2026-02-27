import xml.etree.ElementTree as ET
import csv
import os

# --- CONFIGURATION ---
SAVE_FILENAME = "comparison_results.csv"  # The name of the output file
ALGORITHMS = {
    "Baseline (RR)": {
        "xml": "tripinfo_BASELINE.xml",
        "csv": "baseline_metrics.csv",
    },
    "MOHEFT": {
        "xml": "tripinfo_MOHEFT.xml",
        "csv": "moheft_metrics.csv",
    },
    "GA": {
        "xml": "tripinfo_GA.xml",
        "csv": "ga_metrics.csv",
    },
    "QIGA (Yours)": {
        "xml": "tripinfo.xml", 
        "csv": "scheduler_metrics.csv",
    }
}

def parse_sumo_xml(filepath):
    """Parses SUMO tripinfo.xml using standard xml library."""
    if not os.path.exists(filepath):
        return None
    try:
        tree = ET.parse(filepath)
        root = tree.getroot()
        waits = []
        durations = []
        
        for trip in root.findall('tripinfo'):
            waits.append(float(trip.get('waitingTime')))
            durations.append(float(trip.get('duration')))
            
        if not waits: return None
        
        return {
            "Avg Waiting Time (s)": sum(waits) / len(waits),
            "Avg Travel Time (s)": sum(durations) / len(durations),
            "Total Vehicles": len(waits)
        }
    except Exception as e:
        print(f"Error parsing XML {filepath}: {e}")
        return None

def parse_algo_csv(filepath):
    """Parses metrics CSV using standard csv library (No Pandas)."""
    if not os.path.exists(filepath):
        return None
    try:
        latencies = []
        energies = []
        cloud_count = 0
        total_rows = 0
        
        with open(filepath, mode='r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                lat = float(row['Latency_sec'])
                eng = float(row['Energy_J'])
                tier = int(row['Tier'])
                
                latencies.append(lat)
                energies.append(eng)
                if tier == 3:
                    cloud_count += 1
                total_rows += 1
        
        if total_rows == 0: return None
        
        return {
            "Avg Latency (s)": sum(latencies) / len(latencies),
            "Avg Energy (J)": sum(energies) / len(energies),
            "Cloud Usage (%)": (cloud_count / total_rows) * 100
        }
    except Exception as e:
        print(f"Error parsing CSV {filepath}: {e}")
        return None

def main():
    print("="*100)
    print(f"{'FINAL PERFORMANCE COMPARISON REPORT (LITE VERSION)':^100}")
    print("="*100)
    
    results = {}
    csv_rows = [] # List to hold data for CSV export
    
    # Headers for the CSV
    headers = [
        "Algorithm", 
        "Wait Time (s)", "Travel Time (s)",
        "Latency (s)", "Energy (J)", "Cloud Usage (%)"
    ]

    for alg_name, files in ALGORITHMS.items():
        print(f"Processing {alg_name}...")
        t_data = parse_sumo_xml(files['xml'])
        a_data = parse_algo_csv(files['csv'])
        
        if t_data and a_data:
            results[alg_name] = {'traffic': t_data, 'algo': a_data}
            
            # Prepare row for CSV
            csv_rows.append({
                "Algorithm": alg_name,
                "Wait Time (s)": round(t_data['Avg Waiting Time (s)'], 4),
                "Travel Time (s)": round(t_data['Avg Travel Time (s)'], 4),
                "Latency (s)": round(a_data['Avg Latency (s)'], 6),
                "Energy (J)": round(a_data['Avg Energy (J)'], 6),
                "Cloud Usage (%)": round(a_data['Cloud Usage (%)'], 2)
            })
        else:
            print(f"  -> Warning: Missing or corrupt data for {alg_name}.")

    if not results:
        print("\nNo results found! Run your controllers first.")
        return

    # --- PRINT TEXT TABLE TO CONSOLE ---
    row_fmt = "{:<20} | {:<15} | {:<15} | {:<15} | {:<15} | {:<15}"
    print("-" * 105)
    print(row_fmt.format(*headers))
    print("-" * 105)
    
    for row in csv_rows:
        print(row_fmt.format(
            row["Algorithm"],
            row["Wait Time (s)"],
            row["Travel Time (s)"],
            row["Latency (s)"],
            row["Energy (J)"],
            f"{row['Cloud Usage (%)']}%"
        ))
    print("-" * 105)

    # --- SAVE TO CSV FILE ---
    try:
        with open(SAVE_FILENAME, mode='w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(csv_rows)
        print(f"\n[SUCCESS] Results saved to: {SAVE_FILENAME}")
    except Exception as e:
        print(f"\n[ERROR] Could not save CSV: {e}")

    # --- CALCULATE IMPROVEMENT ---
    if "Baseline (RR)" in results and "QIGA (Yours)" in results:
        b_wait = results["Baseline (RR)"]["traffic"]["Avg Waiting Time (s)"]
        q_wait = results["QIGA (Yours)"]["traffic"]["Avg Waiting Time (s)"]
        b_lat = results["Baseline (RR)"]["algo"]["Avg Latency (s)"]
        q_lat = results["QIGA (Yours)"]["algo"]["Avg Latency (s)"]
        
        wait_imp = ((b_wait - q_wait) / b_wait) * 100
        lat_imp = ((b_lat - q_lat) / b_lat) * 100
        
        print("\n*** CONCLUSION ***")
        print(f"QIGA reduces Traffic Waiting Time by {wait_imp:.1f}% compared to Baseline.")
        print(f"QIGA reduces Computational Latency by {lat_imp:.1f}% compared to Baseline.")

if __name__ == "__main__":
    main()