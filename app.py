import streamlit as st
import xml.etree.ElementTree as ET
import subprocess
import os
import pandas as pd

# Define your Scenarios (mapping to flow IDs in your cross.rou.xml)
SCENARIOS = {
    "Morning Peak (Heavy West/East)": {
        "f_W": "2000", "f_W_L": "800", "f_W_R": "800",
        "f_E": "2000", "f_E_L": "800", "f_E_R": "800",
        "f_S": "500", "f_S_L": "200", "f_S_R": "200",
        "f_N": "500", "f_N_L": "200", "f_N_R": "200",
    },
    "Midnight (Low Traffic)": {
        "f_W": "200", "f_W_L": "50", "f_W_R": "50",
        "f_E": "200", "f_E_L": "50", "f_E_R": "50",
        "f_S": "100", "f_S_L": "20", "f_S_R": "20",
        "f_N": "100", "f_N_L": "20", "f_N_R": "20",
    },
    "Balanced (Normal Day)": {
        "f_W": "1000", "f_W_L": "500", "f_W_R": "500",
        "f_E": "1000", "f_E_L": "500", "f_E_R": "500",
        "f_S": "1000", "f_S_L": "500", "f_S_R": "500",
        "f_N": "1000", "f_N_L": "500", "f_N_R": "500",
    }
}

st.title("🚦 Automated Traffic Research Benchmarking")

selected_scenario = st.selectbox("Select Scenario", list(SCENARIOS.keys()))

if st.button("🚀 Run Full Benchmark"):
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # --- STEP 1: Update XML ---
        status_text.text("Updating XML configuration...")
        tree = ET.parse('cross.rou.xml')
        root = tree.getroot()
        updates = SCENARIOS[selected_scenario]
        for flow in root.findall('flow'):
            if flow.get('id') in updates:
                flow.set('vehsPerHour', updates[flow.get('id')])
        tree.write('cross.rou.xml')
        progress_bar.progress(10)

        # --- STEP 2: Run 4 Algorithms ---
        # List of your algorithm scripts (Update names if they are different)
        algorithms = ["baseline_controller.py", "moheft_controller.py", "ga_controller.py", "main_controller.py"]
        
        for i, algo in enumerate(algorithms):
            status_text.text(f"Running {algo}...")
            # Using the virtual environment python specifically
            subprocess.run([".venv/Scripts/python.exe", algo], check=True)
            progress_bar.progress(20 + (i * 15)) # Increment progress

        # --- STEP 3: Run Final Comparison ---
        status_text.text("Parsing results and generating comparison...")
        subprocess.run([".venv/Scripts/python.exe", "compare_traffic.py"], check=True)
        progress_bar.progress(90)

        # --- STEP 4: Display Results ---
        # Assuming compare_traffic.py creates a final 'results.csv'
        if os.path.exists("comparison_results.csv"):
            df = pd.read_csv("comparison_results.csv")
            st.success("Analysis Complete!")
            st.header("Final Comparison Dashboard")
            st.dataframe(df)
            
            # Optional: Simple bar chart of the final output
            st.bar_chart(df.set_index("Algorithm")["Latency (s)"])
        else:
            st.error("Error: 'results.csv' not found. Ensure compare_traffic.py saves the output.")
            
        progress_bar.progress(100)

    except subprocess.CalledProcessError as e:
        st.error(f"Execution Error in {e.cmd}: Check the console for details.")
    except Exception as e:
        st.error(f"General Error: {e}")