"""LIKE v2: richer song-level features + pre-declared keep rule. Import for helpers; run `python like_v2.py` for the paired tests -> .cache/like/v2_results.json
Rule (fixed in advance): paired held-out love AUC (new minus current GBM), artist-cluster bootstrap, 1000 resamples, seed 0; keep iff lower end of the 80% interval > 0. Changes tested in fixed order, cumulative on kept ones."""
import json, os, sys, warnings; warnings.filterwarnings("ignore")
import like_model as L
from like_model import *
import like_eval as E
from like_eval import fit_pred, auc, boot
NM = {int(k): v for k, v in json.load(open("/home/user/Listener/taste-model/.cache/bt2/artist_names.json")).items()}
def jl(n, default=None):
    p = OUT + n; return json.load(open(p)) if os.path.exists(p) else (default if default is not None else {})
def sk(t): return data.song_key(t)
TRK, ALB, ART, LBT = jl("dz_tracks.json"), jl("dz_albums.json"), jl("dz_artists.json"), jl("lb_top.json")
BASE_FEATS = list(L.FEATS)
def flags(tx, albt):
    return dict(seasonal=int(bool(SEAS.search(tx))), cover=int(bool(COVER.search(tx))), live=int(bool(LIVE.search(tx))), remix=int(bool(REMIX.search(tx))), remast=int(bool(REMAST.search(tx))), comp=int(bool(COMP.search(albt or ""))))
def extend_P():
    """add search-matched first-listen tracks to the Deezer catalogue P (C1: coverage)."""
    rows = []
    for k, v in TRK.items():
        if not v: continue
        a, tk = k.split("|", 1); a = int(a)
        if (tk, a) in L.PD: continue
        al = ALB.get(str(v["alb"])) or {}
        rows.append(dict(seed=a, dz=v["id"], title=v["title"], artist=NM.get(a), rank=v["rank"], dur=v["dur"], rd=al.get("rd"), alb=v["alb"], albt=v["albt"], rt=al.get("rt"), src="search", link=v["link"],
                         k2=(tk, a), **flags(v["title"] + " " + v["albt"], v["albt"]), key=(tk, norm(NM.get(a)))))
    P2 = pd.concat([L.P.reset_index().assign(src=lambda x: x.src)] + [pd.DataFrame(rows)], ignore_index=True) if rows else L.P.reset_index()
    P2["rdt"] = pd.to_datetime(P2.rd, errors="coerce"); P2["lr"] = np.log10(P2["rank"].clip(lower=1)); P2["prank"] = P2.groupby("seed").lr.rank(ascending=False)
    P2["albn"] = P2.groupby("alb").k2.transform("size"); P2 = P2.drop_duplicates("k2").set_index("k2")
    L.PD.clear(); L.PD.update({k: v for k, v in zip(P2.index.tolist(), P2.to_dict("records"))})
    L.alb_mates.clear()
    for k, v in L.PD.items(): L.alb_mates.setdefault(v["alb"], []).append(k)
    L.P_lrmax.clear(); L.P_lrmax.update(P2.groupby("seed").lr.max().to_dict()); L.P_n.clear(); L.P_n.update(P2.groupby("seed").size().to_dict())
    return len(rows)
RT = {"single": 0, "ep": 1, "album": 2, "compile": 3}
def extra(a, tk, p):
    """song/artist-level extras. p = Deezer record (or None)."""
    f = {c: np.nan for c in ("albtype", "albn_true", "pos_rel", "explicit", "lb_frac", "lb_rank", "artfan")}
    ar = ART.get(str(a)) if a >= 0 else ART.get(str(a))
    if ar and ar.get("fan") is not None: f["artfan"] = np.log10(1 + ar["fan"])
    if p is not None:
        al = ALB.get(str(int(p["alb"]))) if p.get("alb") is not None and not pd.isna(p["alb"]) else None
        if al:
            f["albtype"] = RT.get(al.get("rt"), np.nan); f["albn_true"] = al.get("n")
            ids = [t[0] for t in al["tr"]]
            if p["dz"] in ids:
                i = ids.index(p["dz"]); f["pos_rel"] = i / max(len(ids) - 1, 1); f["explicit"] = int(bool(al["tr"][i][1]))
    lt = LBT.get(str(a))
    if lt:
        mx = max(c for _, c in lt); hit = [(i, c) for i, (n, c) in enumerate(lt) if sk(n) == tk]
        f["lb_frac"] = hit[0][1] / mx if hit else 0.0; f["lb_rank"] = hit[0][0] / len(lt) if hit else 1.0
    return f
def rebuild_X(with_extra=True):
    X0 = L.F0[L.F0.t0 >= START].copy(); ttl = d.drop_duplicates(["pa", "tk"]).set_index(["pa", "tk"]).trackName; rows = []
    for r in X0.itertuples():
        f = feats(r.pa, r.tk, r.t0, r.tk, ttl.get((r.pa, r.tk), r.tk)); f.update(extra(r.pa, r.tk, L.PD.get((r.tk, r.pa))))
        f.update(pa=r.pa, tk=r.tk, t0=r.t0, love=r.love, kept=r.kept, love_ok=r.love_ok, kept_ok=r.kept_ok); rows.append(f)
    return pd.DataFrame(rows)
def split(Xv):
    D = Xv[Xv.love_ok]; return D[D.t0 < TRAIN_MAX], D[D.t0 >= TRAIN_MAX].copy()
def paired(Xcur, fcur, Xnew, fnew):
    tr, te = split(Xcur); tr2, te2 = split(Xnew); assert (te.tk.values == te2.tk.values).all()
    te = te.copy(); te["cur"], _ = fit_pred(tr, te, "love", fcur); te["new"], _ = fit_pred(tr2, te2, "love", fnew)
    return boot(te, "love", ["cur", "new"], B=1000, seed=0), te
def candidate_feats(a, tk, rec_key_title=None): pass
if __name__ == "__main__":
    R = {}; Xold = L.X.copy(); cov0 = float(Xold.has_dz.mean()); cov0h = float(Xold[Xold.t0 >= TRAIN_MAX].has_dz.mean())
    n_add = extend_P(); Xn = rebuild_X(); R["n_added_tracks"] = n_add
    R["coverage"] = dict(before_all=cov0, before_heldout=cov0h, after_all=float(Xn.has_dz.mean()), after_heldout=float(Xn[Xn.t0 >= TRAIN_MAX].has_dz.mean()))
    R["coverage"].update({c + "_nonnull": float(Xn[c].notna().mean()) for c in ("lb_frac", "artfan", "pos_rel", "albtype")}); R["n_first"] = len(Xn); R["n_dz_new_matches"] = int((Xn.has_dz.sum() - Xold.has_dz.sum()))
    print(R["coverage"], flush=True)
    cur_X, cur_F = Xold, BASE_FEATS; keep = []
    STEPS = [("C1 Deezer coverage (search match)", [], None),
             ("C2 album extras (type, true track count, position, explicit)", ["albtype", "albn_true", "pos_rel", "explicit"], None),
             ("C3 ListenBrainz fan-play rank", ["lb_frac", "lb_rank"], None),
             ("C4 artist popularity (Deezer nb_fan)", ["artfan"], None)]
    R["steps"] = []
    for name, add, _ in STEPS:
        newF = cur_F + add; out, te = paired(cur_X, cur_F, Xn, newF); dl = out["d_new"]; ok = bool(dl[1] > 0)
        R["steps"].append(dict(step=name, features=add, auc_cur=out["cur"], auc_new=out["new"], delta=dl[0], lo80=dl[1], hi80=dl[2], kept=ok)); print(R["steps"][-1], flush=True)
        if ok: cur_X, cur_F = Xn, newF
    R["final_feats"] = cur_F; R["final_is_rebuilt"] = cur_X is Xn
    tr, te = split(cur_X); te["gbm"], _ = fit_pred(tr, te, "love", cur_F); b = boot(te, "love", ["gbm"], B=1000, seed=0); R["final_auc"] = b["gbm"]
    R["final_sub"] = {k: float(auc(s.love, s.gbm)) for k, s in (("never-played artist", te[te.art_new == 1]), ("played artist", te[te.art_new == 0]))}
    print(R["final_auc"], R["final_sub"]); json.dump(R, open(OUT + "v2_results.json", "w"), default=float, indent=1); Xn.to_pickle(OUT + "firsts_v2.pkl")
