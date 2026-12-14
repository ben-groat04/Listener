"""Step 1: from history alone, which prior-play buckets do 'lot played' artists come from?"""
from bt_common import *
d = streams()
END = d.t.max()
B = [(0,0,"never"),(1,3,"1-3"),(4,10,"4-10"),(11,50,"11-50"),(51,10**9,"51+")]
def bucket(n):
    for lo,hi,l in B:
        if lo<=n<=hi: return l
out = []
for cut in ["2023-01-01","2023-07-01","2024-01-01","2024-07-01","2025-01-01","2025-07-01","2026-01-01","2026-05-20"]:
    c = pd.Timestamp(cut); e = c + pd.DateOffset(months=6)
    if e > END: continue
    pre = d[d.t < c].groupby("pa").size(); post = d[(d.t >= c) & (d.t < e)].groupby("pa").size()
    firstseen = d.groupby("pa").t.min()
    arts = set(pre.index) | set(post.index)
    # artists with any pre-play are the 'known' population; never = first heard after cutoff within window
    for a in arts:
        n0 = int(pre.get(a, 0)); n1 = int(post.get(a, 0))
        if n0 == 0 and firstseen[a] >= e: continue
        out.append(dict(cut=cut, art=a, pre=n0, post=n1, b=bucket(n0)))
o = pd.DataFrame(out)
for T in (20, 40):
    o["hit"] = o.post >= T
    # exclude artists whose post window plays >= T but also a lot of first-play tracks? keep simple
    g = o.groupby("b").agg(n=("art","size"), hits=("hit","sum")); g["rate%"] = (100*g.hits/g.n).round(1); g["share_of_hits%"] = (100*g.hits/g.hits.sum()).round(1)
    print(f"\n== artist plays >= {T} in the 6 months after cutoff (pooled over {o.cut.nunique()} cutoffs) =="); print(g.loc[[l for _,_,l in B]])
# 'never' bucket only counts artists first heard in window (population = new artists)
# also restrict to artists whose prior >= 1 and the hit is 'followed up' = gaining >=20 plays
print("\nper cutoff hits by bucket (T=20)"); o["hit"] = o.post >= 20; print(o[o.hit].pivot_table(index="cut", columns="b", values="art", aggfunc="count", fill_value=0)[[l for _,_,l in B]])
# Dormant: pre 1-10 plays and none in the last 12 months before cutoff vs recent
