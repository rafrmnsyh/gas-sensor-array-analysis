import json, numpy as np
r = json.load(open("results/analysis/part3_results.json"))
print("kunci:", len(r))
print(f"{'frac_lam':10s} {'RMSE_CO':>14s} {'RMSE_C2H4':>14s} {'R2_CO':>6s} {'R2_E':>6s} {'lag':>8s} {'valMSE':>8s}")
for k, v in r.items():
    if k == "physics_only": continue
    print(f"{k:10s} {v['rmse_ppm'][0]:7.1f}±{v['rmse_ppm_std'][0]:5.1f} {v['rmse_ppm'][1]:7.2f}±{v['rmse_ppm_std'][1]:5.2f} {v['r2'][0]:6.2f} {v['r2'][1]:6.2f} {str(np.round(v['lag_s'],1)):>8s} {v['val_mse']:8.4f}")
print("physics_only", r["physics_only"])
