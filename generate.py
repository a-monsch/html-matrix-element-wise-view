import os
import json

# The list of variables should match the one in your script.js
VARIABLES_LIST_1D = [
  "jeta_1", "jeta_2", "deltaR_jj", "pt_ttjj", "pt_tt", "pt_fastmtt", "eta_fastmtt", "deltaEta_ditaupair", "met",
  "deltaEta_jj", "jpt_1", "jpt_2",
  "mjj", "pt_dijet", "mt_tot", "m_vis", "pt_vis", "m_fastmtt",
  "pt_1", "eta_1", "mt_1", "pt_2", "eta_2", "mt_2",
  "deltaR_ditaupair", "njets", "nbtag"
]

def create_plot_mapping(output_file='plot_mapping.json'):
    """
    Generates a JSON file mapping plot files for the interactive heatmap.
    It recursively scans 'prefit', 'postfit', 'gof', etc., for .png files.
    """
    plot_types = ["prefit", "postfit", "gof", "gof_KS", "gof_AD"]
    mapping = {
        "variables": VARIABLES_LIST_1D,
        "plots": {
            plot_type: {"1d": {}, "2d": {}} for plot_type in plot_types
        },
        "heatmaps": {}
    }

    # Sort variables by length descending to prioritize longer matches
    sorted_variables = sorted(VARIABLES_LIST_1D, key=len, reverse=True)

    def categorize_plots(base_directory, plot_type):
        """
        Scans a directory *recursively* and categorizes plots based on
        either the filename or the directory name.
        """
        print(f"--- Scanning directory: {base_directory} ---")
        found_count = 0
        for root, dirs, files in os.walk(base_directory):
            for filename in files:
                if not filename.endswith('.png'):
                    continue

                # --- NEW LOGIC: Determine where to look for variable names ---
                # For gof plots, variables are in the directory path (root).
                # For others, they are in the filename.
                if plot_type in ["gof", "gof_KS", "gof_AD"]:
                    search_string = root
                else:
                    search_string = filename
                # --- END NEW LOGIC ---

                # Make a copy for modification
                search_string_copy = search_string

                # Find variables using greedy longest-first matching
                found_vars = []
                for var in sorted_variables:
                    if var in search_string_copy:
                        found_vars.append(var)
                        search_string_copy = search_string_copy.replace(var, "")  # Remove to avoid substring matches

                # Construct the full relative path from the script's location
                file_path = os.path.join(root, filename)

                if len(found_vars) == 1:
                    # Likely a 1D plot
                    mapping["plots"][plot_type]["1d"][found_vars[0]] = file_path
                    found_count += 1
                elif len(found_vars) >= 2:
                    # Likely a 2D plot. Sort to create a consistent key.
                    found_vars.sort()
                    key = f"{found_vars[0]}_{found_vars[1]}"
                    mapping["plots"][plot_type]["2d"][key] = file_path
                    found_count += 1
        print(f"Found {found_count} plots in {base_directory}.")

    # --- Main plot scanning loop (unchanged) ---
    for plot_directory in plot_types:
        if os.path.isdir(plot_directory):
            categorize_plots(plot_directory, plot_directory)
        else:
            print(f"Warning: '{plot_directory}' directory not found. Skipping.")

    # --- Scan for heatmap images (unchanged) ---
    if os.path.isdir('heatmaps'):
        print("\n--- Scanning directory: heatmaps ---")
        for heatmap_file in os.listdir('heatmaps'):
            if heatmap_file.endswith('.png'):
                heatmap_name = os.path.splitext(heatmap_file)[0]
                mapping["heatmaps"][heatmap_name] = {
                    "image": os.path.join('heatmaps', heatmap_file),
                    "grid": {
                        "startX": 50, "startY": 50,
                        "width": 800, "height": 600,
                        "rows": len(VARIABLES_LIST_1D),
                        "cols": len(VARIABLES_LIST_1D)
                    }
                }
        print(f"Found {len(mapping['heatmaps'])} heatmaps.")
    else:
        print("\nWarning: 'heatmaps' directory not found. Skipping.")

    # --- Write output file (unchanged) ---
    with open(output_file, 'w') as f:
        json.dump(mapping, f, indent=4)

    print(f"\nSuccessfully generated '{output_file}'")


if __name__ == '__main__':
    create_plot_mapping()
