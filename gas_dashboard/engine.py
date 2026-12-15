"""Engine pengolahan gas UCI 322/308/270 (pipeline SERAGAM). Dipanggil dashboard Rust: python engine.py  (JSON params di stdin, JSON hasil di stdout)
cmd = "meta"  -> daftar dataset + target + sensor
cmd = "run"   -> preprocessing -> fitur -> PCA -> model (cross-validation)
cmd = "bench" -> pipeline default yang sama untuk semua dataset x target x model -> results/benchmark.json"""
import sys, os, json, warnings
import numpy as np
from scipy.signal import savgol_filter
from scipy.ndimage import uniform_filter1d
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedKFold, KFold, GroupKFold, cross_val_predict
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.svm import SVC, SVR
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, r2_score, mean_absolute_error, mean_squared_error

warnings.filterwarnings("ignore")
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
FEATS = ["max", "min", "mean", "std", "slope", "auc", "last"]


def load(key):
    X = np.load(os.path.join(CACHE, key + ".npz"))["X"].astype(np.float64)
    meta = json.load(open(os.path.join(CACHE, key + ".json"), encoding="utf-8"))
    return X, meta


def fill_nan(X):
    med = np.nanmedian(X.reshape(-1, X.shape[2]), axis=0)
    med = np.where(np.isfinite(med), med, 0.0)
    idx = np.where(~np.isfinite(X))
    X[idx] = med[idx[2]]
    return X


def preprocess(X, p, warns):
    """X (N,L,C) -> (N,L',C). Urutan: crop -> baseline -> smoothing -> log -> normalisasi."""
    N, L, C = X.shape
    if not p.get("time_axis", True):   # sumbu L = deskriptor, bukan waktu: crop/baseline/smoothing tidak bermakna
        warns.append("sumbu L bukan waktu: crop/baseline/smoothing dilewati")
        p = dict(p, crop_start=0, crop_end=100, baseline="none", smooth="none")
    a, b = int(L * p["crop_start"] / 100), int(L * p["crop_end"] / 100)
    if b - a < 5:
        warns.append("crop terlalu sempit, diabaikan"); a, b = 0, L
    X = X[:, a:b, :]
    nb = max(1, min(int(p["baseline_n"]), X.shape[1] - 1))
    base = X[:, :nb, :].mean(axis=1, keepdims=True)
    if p["baseline"] == "subtract":
        X = X - base
    elif p["baseline"] == "ratio":
        X = X / np.where(np.abs(base) < 1e-12, 1e-12, base)
    w = int(p["smooth_win"])
    if p["smooth"] != "none" and w >= 3:
        w = min(w, X.shape[1] - (1 - X.shape[1] % 2))
        if p["smooth"] == "moving_average":
            X = uniform_filter1d(X, size=w, axis=1, mode="nearest")
        elif p["smooth"] == "savgol":
            w += (w % 2 == 0)
            po = min(int(p["smooth_poly"]), w - 1)
            X = savgol_filter(X, w, po, axis=1)
    if p["log10"]:
        if X.min() > 0:
            X = np.log10(X)
        else:
            warns.append("log10 dilewati: ada nilai <= 0 (pakai baseline ratio atau matikan baseline subtract)")
    if p["norm"] == "zscore":
        X = (X - X.mean(1, keepdims=True)) / (X.std(1, keepdims=True) + 1e-12)
    elif p["norm"] == "minmax":
        lo, hi = X.min(1, keepdims=True), X.max(1, keepdims=True)
        X = (X - lo) / (hi - lo + 1e-12)
    return X


def features(X, names):
    out = []
    for n in names:
        if n == "max": out.append(X.max(1))
        elif n == "min": out.append(X.min(1))
        elif n == "mean": out.append(X.mean(1))
        elif n == "std": out.append(X.std(1))
        elif n == "slope": out.append(np.abs(np.diff(X, axis=1)).max(1))
        elif n == "auc": out.append(np.trapezoid(X, axis=1))
        elif n == "last": out.append(X[:, -1, :])
    return np.hstack(out)


def make_model(kind, task, hp, seed):
    hp = float(hp)
    if task == "cls":
        m = {"rf": lambda: RandomForestClassifier(int(hp), random_state=seed, n_jobs=-1),
             "knn": lambda: KNeighborsClassifier(max(1, int(hp))),
             "svm": lambda: SVC(C=hp, gamma="scale"),
             "linear": lambda: LogisticRegression(C=hp, max_iter=2000)}[kind]
    else:
        m = {"rf": lambda: RandomForestRegressor(int(hp), random_state=seed, n_jobs=-1),
             "knn": lambda: KNeighborsRegressor(max(1, int(hp))),
             "svm": lambda: SVR(C=hp),
             "linear": lambda: Ridge(alpha=hp)}[kind]
    return make_pipeline(StandardScaler(), m())


def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, np.ndarray): return clean(o.tolist())
    if isinstance(o, (np.floating, float)): return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer): return int(o)
    return o


def clean_means(m):
    return {k: np.nan_to_num(np.array(v)).tolist() for k, v in m.items()}


def cmd_meta():
    out = []
    for f in sorted(os.listdir(CACHE)):
        if f.endswith(".json"):
            m = json.load(open(os.path.join(CACHE, f), encoding="utf-8"))
            m["targets"] = {k: dict(type=v["type"]) for k, v in m["targets"].items()}  # nilai target tak perlu dikirim
            m["groups"] = {k: len(set(v)) for k, v in m["groups"].items()}
            out.append(m)
    return out


def cmd_run(p):
    warns = []
    X, meta = load(p["dataset"])
    N, L, C = X.shape
    sel = [i for i, s in enumerate(meta["sensors"]) if s in set(p["sensors"])] or list(range(C))
    X = fill_nan(X)[:, :, sel]
    names = [meta["sensors"][i] for i in sel]
    p = dict(p, time_axis=meta.get("time_axis", True))
    Xp = preprocess(X, p, warns)
    # --- sampel yang ditampilkan di plot sinyal
    si = int(np.clip(p["sample"], 0, N - 1))
    t = meta["targets"][p["target"]]
    y = np.array(t["values"])
    task = t["type"]
    xs = np.linspace(0, 1, X.shape[1]) if False else list(range(Xp.shape[1]))
    # --- fitur + PCA
    fn = [f for f in p["features"] if f in FEATS] or ["mean"]
    F = features(Xp, fn)
    F = np.nan_to_num(F, nan=0.0, posinf=0.0, neginf=0.0)
    Z = StandardScaler().fit_transform(F)
    nc = int(max(2, min(p["pca_n"], Z.shape[1], Z.shape[0])))
    pca = PCA(n_components=nc).fit(Z)
    sc = pca.transform(Z)
    # --- model
    G = None
    if p["group"] != "none" and p["group"] in meta["groups"]:
        G = np.array(meta["groups"][p["group"]])
    k = int(p["folds"])
    seed = int(p["seed"])
    Fm = sc if p["model_on_pca"] else F
    mdl = make_model(p["model"], task, p["hp"], seed)
    if task == "cls":
        cls, yi = np.unique(y, return_inverse=True)
        if G is not None:
            k = min(k, len(set(G)))
            cv = GroupKFold(n_splits=max(2, k)); pred = cross_val_predict(mdl, Fm, yi, cv=cv, groups=G)
        else:
            mc = np.bincount(yi).min()
            if mc >= k: cv = StratifiedKFold(k, shuffle=True, random_state=seed)
            else:
                cv = KFold(k, shuffle=True, random_state=seed); warns.append(f"kelas terkecil {mc} < folds, pakai KFold biasa")
            pred = cross_val_predict(mdl, Fm, yi, cv=cv)
        dm = cross_val_predict(DummyClassifier(strategy="prior"), Fm, yi, cv=cv, groups=G) if G is not None else None
        model = dict(type="cls", dummy_acc=(accuracy_score(yi, dm) if dm is not None else None), acc=accuracy_score(yi, pred), f1=f1_score(yi, pred, average="macro"),
                     labels=cls.tolist(), cm=confusion_matrix(yi, pred, labels=range(len(cls))).tolist(),
                     chance=float(np.bincount(yi).max() / len(yi)))
        # rata-rata sinyal per kelas (sensor pertama terpilih / pilihan user)
        cs = int(np.clip(p["plot_sensor"], 0, len(sel) - 1))
        means = {str(c): Xp[yi == i, :, cs].mean(0).tolist() for i, c in enumerate(cls)} if len(cls) <= 12 else {}
        color = [int(v) for v in yi]
        sample_label = str(y[si])
    else:
        yv = y.astype(float)
        if G is not None:
            k = min(k, len(set(G))); cv = GroupKFold(n_splits=max(2, k)); pred = cross_val_predict(mdl, Fm, yv, cv=cv, groups=G)
        else:
            pred = cross_val_predict(mdl, Fm, yv, cv=KFold(k, shuffle=True, random_state=seed))
        dm = cross_val_predict(DummyRegressor(), Fm, yv, cv=cv, groups=G) if G is not None else None
        model = dict(type="reg", dummy_rmse=(float(np.sqrt(mean_squared_error(yv, dm))) if dm is not None else None), r2=r2_score(yv, pred), mae=mean_absolute_error(yv, pred),
                     rmse=float(np.sqrt(mean_squared_error(yv, pred))), true=yv.tolist(), pred=pred.tolist())
        means, color, sample_label = {}, yv.tolist(), f"{yv[si]:g}"
    if p["model_on_pca"] and nc < 2: warns.append("PCA<2")
    cs = int(np.clip(p["plot_sensor"], 0, len(sel) - 1))
    return clean(dict(
        warnings=warns, dataset=p["dataset"], title=meta["title"], xlabel=meta["xlabel"], task=task, target=p["target"],
        sensors=names, n_samples=N, n_features=int(F.shape[1]), feature_names=fn,
        signal=dict(x=list(range(Xp.shape[1])), raw=X[si].T, proc=np.nan_to_num(Xp[si].T), index=si, label=sample_label,
                    raw_x=list(range(X.shape[1]))),
        classmeans=clean_means(means), class_sensor=names[cs],
        pca=dict(scores=sc[:, :3].tolist() if nc >= 3 else sc[:, :2].tolist(), var=pca.explained_variance_ratio_.tolist(), color=color,
                 labels=(model["labels"] if task == "cls" else None)),
        model=model, model_name=p["model"], folds=k, grouped=G is not None))


DEFAULT = dict(crop_start=0, crop_end=100, baseline="none", baseline_n=5, smooth="savgol", smooth_win=11, smooth_poly=3,
               log10=False, norm="none", features=FEATS, pca_n=3, model_on_pca=False, folds=5, seed=2026, sample=0, plot_sensor=0)
HP = dict(rf=100, knn=5, svm=10, linear=1)


def cmd_bench():
    """Pipeline & parameter IDENTIK untuk semua dataset/target; grup CV = satu-satunya grup tiap dataset."""
    rows = []
    for f in sorted(os.listdir(CACHE)):
        if not f.endswith(".json"): continue
        meta = json.load(open(os.path.join(CACHE, f), encoding="utf-8"))
        grp = next(iter(meta["groups"]))
        for tg, t in meta["targets"].items():
            for m in ["rf", "knn", "svm", "linear"]:
                p = dict(DEFAULT, cmd="run", dataset=meta["key"], target=tg, sensors=meta["sensors"], model=m, hp=HP[m], group=grp)
                r = cmd_run(p); md = r["model"]
                rows.append(dict(dataset=meta["key"], title=meta["title"], target=tg, task=t["type"], model=m, group=grp, n=r["n_samples"],
                                 n_sensors=len(r["sensors"]), L=meta["shape"][1], n_features=r["n_features"], folds=r["folds"], pca_var=r["pca"]["var"],
                                 **{k: md.get(k) for k in ("acc", "f1", "chance", "dummy_acc", "r2", "mae", "rmse", "dummy_rmse")}))
                print(rows[-1]["dataset"], tg, m, {k: rows[-1][k] for k in ("acc", "r2", "rmse") if rows[-1][k] is not None}, flush=True)
    out = os.path.join(os.path.dirname(CACHE), "results"); os.makedirs(out, exist_ok=True)
    json.dump(dict(params=dict(DEFAULT, hp=HP), rows=rows), open(os.path.join(out, "benchmark.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return dict(rows=len(rows), file=os.path.join(out, "benchmark.json"))


if __name__ == "__main__":
    q = json.load(sys.stdin)
    try:
        r = cmd_meta() if q["cmd"] == "meta" else cmd_bench() if q["cmd"] == "bench" else cmd_run(q)
    except Exception as e:
        import traceback
        r = {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-800:]}
    sys.stdout.write(json.dumps(clean(r), ensure_ascii=False))
