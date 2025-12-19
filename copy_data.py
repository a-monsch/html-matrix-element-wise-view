import os
import shutil
import glob
import sys
from tqdm import tqdm

def create_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)

def copy_file(src, dst):
    if os.path.exists(src):
        create_dir(os.path.dirname(dst))
        shutil.copy2(src, dst)
        return True
    return False

def main():
    # --- CONFIGURATION ---
    # 1. Source of the raw Combine/Harvester output
    SOURCE_ROOT = "/work/amonsch/HiggsToTauTau/2018Redone/smhtt_ul.NewApproach/output/gof"
    
    # 2. Destination where index.html and script.js live
    DESTINATION_ROOT = '.'
    # ---------------------

    # 1. Find the production folder inside output/gof
    if not os.path.exists(SOURCE_ROOT):
        print(f"Error: Source directory '{SOURCE_ROOT}' does not exist.")
        sys.exit(1)
    
    subdirs = [d for d in glob.glob(os.path.join(SOURCE_ROOT, "*")) if os.path.isdir(d)]
    if not subdirs:
        print(f"Error: No production folder found inside '{SOURCE_ROOT}'.")
        sys.exit(1)
    
    # Assuming the first one is the correct production folder
    production_dir = subdirs[0]
    print(f"Detected Source: {production_dir}")
    print(f"Destination:     {DESTINATION_ROOT}\n")

    stats = {
        "gof": 0, "gof_AD": 0, "gof_KS": 0,
        "prefit": 0, "postfit": 0, "heatmaps": 0
    }

    # 2. Copy Summary Heatmaps (Found at the root of production_dir)
    heatmap_dest_dir = os.path.join(DESTINATION_ROOT, 'heatmaps')
    
    # Patterns for the heatmap files
    heatmap_patterns = [
        "gof_summary_2d_matrix_gof.png",
        "gof_summary_2d_matrix_gof_AD.png",
        "gof_summary_2d_matrix_gof_KS.png"
    ]

    for pattern in heatmap_patterns:
        for src_path in glob.glob(os.path.join(production_dir, pattern)):
            dst_path = os.path.join(heatmap_dest_dir, os.path.basename(src_path))
            if copy_file(src_path, dst_path):
                print(f"[Heatmap] Copied {os.path.basename(src_path)}")
                stats["heatmaps"] += 1

    # 3. Iterate over Variable Directories
    # We scan directory by directory to keep the structure 2018_mt_VAR...
    for item in tqdm(os.listdir(production_dir)):
        src_folder = os.path.join(production_dir, item)
        
        # Skip if not a directory
        if not os.path.isdir(src_folder):
            continue
            
        # The directory name acts as the variable ID (e.g., 2018_mt_deltaEta_ditaupair)
        var_id = item 

        # --- A. Standard GOF (gof.png) ---
        # Source: VAR/gof.png -> Dest: gof/VAR/gof.png
        src_gof = os.path.join(src_folder, "gof.png")
        dst_gof = os.path.join(DESTINATION_ROOT, "gof", var_id, "gof.png")
        if copy_file(src_gof, dst_gof):
            stats["gof"] += 1

        # --- B. AD GOF (*gof_AD.png) ---
        # Source: VAR/*gof_AD.png -> Dest: gof_AD/VAR/filename.png
        for f in glob.glob(os.path.join(src_folder, "*gof_AD.png")):
            fname = os.path.basename(f)
            dst = os.path.join(DESTINATION_ROOT, "gof_AD", var_id, fname)
            if copy_file(f, dst):
                stats["gof_AD"] += 1

        # --- C. KS GOF (*gof_KS.png) ---
        # Source: VAR/*gof_KS.png -> Dest: gof_KS/VAR/filename.png
        for f in glob.glob(os.path.join(src_folder, "*gof_KS.png")):
            fname = os.path.basename(f)
            dst = os.path.join(DESTINATION_ROOT, "gof_KS", var_id, fname)
            if copy_file(f, dst):
                stats["gof_KS"] += 1

        # --- D. Pre-fit Plots (plots/*_prefit.png) ---
        # Source: VAR/plots/*prefit.png -> Dest: prefit/VAR/plots/filename.png
        for f in glob.glob(os.path.join(src_folder, "plots", "*prefit.png")):
            fname = os.path.basename(f)
            dst = os.path.join(DESTINATION_ROOT, "prefit", var_id, "plots", fname)
            if copy_file(f, dst):
                stats["prefit"] += 1

        # --- E. Post-fit Plots (plots/*_postfit.png) ---
        # Source: VAR/plots/*postfit.png -> Dest: postfit/VAR/plots/filename.png
        for f in glob.glob(os.path.join(src_folder, "plots", "*postfit.png")):
            fname = os.path.basename(f)
            dst = os.path.join(DESTINATION_ROOT, "postfit", var_id, "plots", fname)
            if copy_file(f, dst):
                stats["postfit"] += 1

    print("\n" + "="*30)
    print(" PROCESSING COMPLETE ")
    print("="*30)
    print(f"Standard GOF plots: {stats['gof']}")
    print(f"AD GOF plots:       {stats['gof_AD']}")
    print(f"KS GOF plots:       {stats['gof_KS']}")
    print(f"Pre-fit plots:      {stats['prefit']}")
    print(f"Post-fit plots:     {stats['postfit']}")
    print(f"Heatmaps:           {stats['heatmaps']}")
    print("="*30)
    print(f"Data populated in: {os.path.abspath(DESTINATION_ROOT)}")

if __name__ == "__main__":
    main()
