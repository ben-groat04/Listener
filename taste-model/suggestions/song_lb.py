"""ListenBrainz labs helpers (no auth): acr-lookup (artist+title -> recording MBID), similar-recordings. Disk-cached in .cache/song/lb_*.json"""
import os, json, time, re, threading, urllib.request, urllib.parse
CD = "/home/user/Listener/taste-model/.cache/song/"; os.makedirs(CD, exist_ok=True)
UA = {"User-Agent": "song-sim-research/1.0"}; GAP = 0.05; _last = [0.0]; _lk = threading.Lock()
ALGO = "session_based_days_9000_session_300_contribution_5_threshold_15_limit_50_skip_30"
class Store:
    def __init__(s, name): s.p = CD + name; s.d = json.load(open(s.p)) if os.path.exists(s.p) else {}
    def save(s): json.dump(dict(list(s.d.items())), open(s.p + ".tmp", "w")); os.replace(s.p + ".tmp", s.p)
def get(url, tries=4):
    for i in range(tries):
        with _lk:
            w = GAP - (time.time() - _last[0])
            if w > 0: time.sleep(w)
            _last[0] = time.time()
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))
        except urllib.error.HTTPError as e:
            if e.code in (404,): return []
            time.sleep(2 * (i + 1))
        except Exception: time.sleep(2 * (i + 1))
    return None
ACR = Store("lb_acr.json"); SIM = Store("lb_sim_rec.json")
_CL = re.compile(r"\s*[-(\[]\s*(\d{4}\s+)?(remaster(ed)?|digital remaster|mono|stereo|single|album|radio|deluxe|bonus|live|version|edit)[^)\]]*[)\]]?\s*$", re.I)
def clean(t):
    t = t or ""
    for _ in range(2): t = _CL.sub("", t)
    return t.strip()
def acr(artist, title):
    title = clean(title)
    k = artist + "||" + title
    if k not in ACR.d:
        r = get("https://labs.api.listenbrainz.org/acr-lookup/json?" + urllib.parse.urlencode({"artist_credit_name": artist, "recording_name": title}))
        if r is None: return None
        ACR.d[k] = r[0]["recording_mbid"] if r else ""
    return ACR.d[k] or None
def sim(mbid, algo=ALGO):
    k = algo + "|" + mbid
    if k not in SIM.d:
        r = get("https://labs.api.listenbrainz.org/similar-recordings/json?" + urllib.parse.urlencode({"recording_mbids": mbid, "algorithm": algo}))
        if r is None: return None
        SIM.d[k] = [(x["recording_mbid"], x["score"], x["recording_name"], x["artist_credit_name"]) for x in r]
    return SIM.d[k]
