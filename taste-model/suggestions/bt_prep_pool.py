"""Build the backtest ranking pool = baseline + e_deep_known (top 25 per artist) + b_rising; download previews of new tracks (cap ~2500)."""
exec(open('/home/user/Listener/taste-model/suggestions/bt_recall.py').read().split("rows = []")[0])
import hashlib, time, urllib.request, concurrent.futures as cf
from catalogue import catalogue as C
O = "/home/user/Listener/taste-model/.cache/suggest/"
e = pools["e_deep_known"].copy(); e["pos"] = e.groupby("artist_id").cumcount(); e = e[e.pos < 25].drop(columns="pos")
new = prep(pd.concat([e, pools["b_rising"]]))
new = new[~new.dz_id.isin(P["baseline"].dz_id)].drop_duplicates("dz_id").reset_index(drop=True)
print("new clips", len(new))
new["key"] = new.preview.map(lambda u: hashlib.md5(u.encode()).hexdigest())
def dl(r):
    p = O + "audio/" + r.key + ".mp3"
    if os.path.exists(p): return True
    for k in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(r.preview, headers={"User-Agent": C.UA}), timeout=30).read()
            if len(b) > 5000: open(p, "wb").write(b); return True
        except Exception: time.sleep(1)
    return False
with cf.ThreadPoolExecutor(8) as ex: new["audio_ok"] = list(ex.map(dl, new.itertuples()))
print("downloaded", new.audio_ok.sum())
new.to_csv(CACHE + "cands_new.csv", index=False)
