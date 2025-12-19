import os
import json

# --- 1. DEFINE THE RAW INPUT (Your exact order) ---
RAW_VARIABLES = [
  "nbtag", "njets", "deltaR_ditaupair", "mt_2", "eta_2", "eta_1", "pt_2", "pt_1", 
  "m_fastmtt",
  # "eta_fastmtt",
  "pt_vis", "mt_tot", "met", "pt_fastmtt", "pt_tt",
  "m_vis", "mjj",
  # "pzetamissvis",
  "jpt_1", "jpt_2", "pt_dijet", "jeta_1", "jeta_2", "deltaEta_ditaupair", "pt_ttjj",
]

# --- 2. PREPARE LISTS ---

# A. USER_ORDERED_VARIABLES: Preserves order, removes duplicates. 
#    This goes into the JSON so the JS knows the grid order.
seen = set()
USER_ORDERED_VARIABLES = []
for var in RAW_VARIABLES:
    if var not in seen:
        seen.add(var)
        USER_ORDERED_VARIABLES.append(var)

# B. PARSING_VARIABLES: Sorted by length descending.
#    This is used ONLY for logic to distinguish overlapping names (e.g. pt_tt vs pt_ttjj)
PARSING_VARIABLES = sorted(USER_ORDERED_VARIABLES, key=len, reverse=True)


def parse_variables_from_string(var_string):
    """
    Parses a string like 'pt_1' or 'eta_1_pt_2' into a list of known variables.
    Uses PARSING_VARIABLES (longest match first) to avoid substring errors.
    """
    
    # 1. Check for exact 1D match first
    if var_string in PARSING_VARIABLES:
        return [var_string]

    # 2. Check for 2D match (varA_varB)
    # We iterate through PARSING_VARIABLES (longest first) to find the split point
    for var in PARSING_VARIABLES:
        prefix = var + "_"
        if var_string.startswith(prefix):
            remainder = var_string[len(prefix):]
            # Check if the remainder is also a valid variable
            if remainder in PARSING_VARIABLES:
                return [var, remainder]
                
    return None

def create_plot_mapping(output_file='plot_mapping.json'):
    plot_types = ["prefit", "postfit", "gof", "gof_KS", "gof_AD"]
    
    # Ensure the structure uses the USER ORDER for the frontend
    mapping = {
        "variables": USER_ORDERED_VARIABLES, 
        "plots": {
            plot_type: {"1d": {}, "2d": {}} for plot_type in plot_types
        },
        "heatmaps": {}
    }

    def scan_directory(plot_category):
        if not os.path.exists(plot_category):
            print(f"Warning: Directory '{plot_category}' does not exist.")
            return

        print(f"--- Scanning {plot_category} ---")
        count = 0
        
        for item in os.listdir(plot_category):
            dir_path = os.path.join(plot_category, item)
            
            if not os.path.isdir(dir_path):
                continue

            # Remove '2018_mt_' prefix to get the variable string
            prefix_to_remove = "2018_mt_"
            if not item.startswith(prefix_to_remove):
                continue
                
            var_string = item[len(prefix_to_remove):]
            
            # Identify which variables correspond to this folder string
            identified_vars = parse_variables_from_string(var_string)
            
            if not identified_vars:
                continue

            # Find the .png file inside
            image_path = None
            for root, _, files in os.walk(dir_path):
                for file in files:
                    if file.endswith(".png"):
                        # Normalize path separators for web
                        image_path = os.path.join(root, file).replace("\\", "/")
                        break
                if image_path: break
            
            if image_path:
                if len(identified_vars) == 1:
                    mapping["plots"][plot_category]["1d"][identified_vars[0]] = image_path
                    count += 1
                elif len(identified_vars) == 2:
                    # Sort keys alphabetically so [x, y] is same key as [y, x]
                    identified_vars.sort()
                    key = f"{identified_vars[0]}_{identified_vars[1]}"
                    mapping["plots"][plot_category]["2d"][key] = image_path
                    count += 1
        
        print(f"Mapped {count} plots in {plot_category}")

    # --- Execution ---
    
    # 1. Scan Plots
    for p_type in plot_types:
        scan_directory(p_type)

    # 2. Scan Heatmaps
    if os.path.isdir('heatmaps'):
        print("\n--- Scanning heatmaps ---")
        for h_file in os.listdir('heatmaps'):
            if h_file.endswith('.png'):
                name = os.path.splitext(h_file)[0]
                
                grid_config = {
                    "startX": 582,
                    "startY": 58,
                    "width": 1666,
                    "height": 1668,
                    "rows": len(USER_ORDERED_VARIABLES),
                    "cols": len(USER_ORDERED_VARIABLES)
                }
                
                mapping["heatmaps"][name] = {
                    "image": f"heatmaps/{h_file}",
                    "grid": grid_config
                }
                print(f"Added heatmap: {name}")

    # 3. Save JSON
    with open(output_file, 'w') as f:
        json.dump(mapping, f, indent=4)
    
    print(f"\nGenerated '{output_file}'")
    
    # Verification
    expected_count = len(USER_ORDERED_VARIABLES) * (len(USER_ORDERED_VARIABLES) + 1) // 2
    print(f"Variables count: {len(USER_ORDERED_VARIABLES)}")
    print(f"Expected plots per category: {expected_count}")
    
    for pt in plot_types:
        n1 = len(mapping["plots"][pt]["1d"])
        n2 = len(mapping["plots"][pt]["2d"])
        print(f"{pt}: Found {n1} (1D) + {n2} (2D) = {n1+n2} total.")

if __name__ == '__main__':
    create_plot_mapping()
