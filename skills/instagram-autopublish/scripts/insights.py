"""Pull per-post performance for the planner (read-only).  python3 tools/insights.py  -> content/insights.json
Metric names change between Graph API versions, so each metric is requested separately and skipped if refused."""
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ig
from project import ROOT

METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions", "ig_reels_avg_watch_time"]


def media_insights(mid):
    out = {}
    for m in METRICS:
        try:
            d = ig.call("GET", f"{mid}/insights", metric=m).get("data", [])
            if d:
                out[m] = d[0].get("values", [{}])[0].get("value", d[0].get("total_value", {}).get("value"))
        except SystemExit:
            pass
    return out


def main(limit=40):
    uid = ig.ig_user_id()
    prof = ig.call("GET", uid, fields="followers_count,media_count")
    media = ig.call("GET", f"{uid}/media", limit=limit,
                    fields="id,timestamp,media_type,media_product_type,caption,like_count,comments_count,permalink")["data"]
    rows = [{"timestamp": m["timestamp"], "type": m.get("media_product_type") or m["media_type"],
             "caption": (m.get("caption") or "")[:120], "permalink": m.get("permalink"),
             "likes": m.get("like_count"), "comments": m.get("comments_count"), **media_insights(m["id"])} for m in media]
    data = {"pulled_at": time.strftime("%Y-%m-%d %H:%M"), "followers": prof.get("followers_count"),
            "media_count": prof.get("media_count"), "posts": rows}
    (ROOT / "content").mkdir(exist_ok=True)
    (ROOT / "content/insights.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    return data


if __name__ == "__main__":
    d = main()
    print("followers", d["followers"], "posts", len(d["posts"]))
    for r in d["posts"][:12]:
        print(r["timestamp"][:10], r["type"], "views", r.get("views"), "reach", r.get("reach"), "likes", r.get("likes"),
              "avg_watch_ms", r.get("ig_reels_avg_watch_time"))
