"""Diagnostico rapido de uma conta do Instagram conectada em accounts.json."""

from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

ACCOUNTS_PATH = Path(__file__).resolve().parent / "accounts.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account", default="sao-miguel-shop")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    data = json.loads(ACCOUNTS_PATH.read_text(encoding="utf-8"))
    version = data["graph_version"]
    acc = data["accounts"][args.account]
    tok = acc["fb_page_access_token"]
    ig = acc["ig_user_id"]

    def get(ep: str, params: dict) -> dict:
        params = dict(params)
        params["access_token"] = tok
        url = f"https://graph.facebook.com/{version}/{ep}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))

    prof = get(ig, {"fields": "username,name,followers_count,follows_count,media_count,biography"})
    print("=== PERFIL INSTAGRAM ===")
    print(f"Usuario     : @{prof.get('username')} ({prof.get('name')})")
    print(f"Seguidores  : {prof.get('followers_count')}")
    print(f"Seguindo    : {prof.get('follows_count')}")
    print(f"Publicacoes : {prof.get('media_count')}")
    print(f"Bio         : {(prof.get('biography') or '').replace(chr(10), ' | ')}")

    media = get(
        f"{ig}/media",
        {
            "fields": "id,caption,media_type,media_product_type,timestamp,like_count,comments_count",
            "limit": str(args.limit),
        },
    ).get("data", [])

    print(f"\n=== ULTIMOS {len(media)} POSTS ===")
    by_type: dict[str, list[tuple[int, int]]] = {}
    for m in media:
        t = f"{m.get('media_type')}/{m.get('media_product_type')}"
        likes = int(m.get("like_count") or 0)
        comms = int(m.get("comments_count") or 0)
        cap_full = m.get("caption") or ""
        cap = cap_full.replace("\n", " ")[:68]
        has_hash = "#" in cap_full
        by_type.setdefault(t, []).append((likes, comms))
        print(f"{m.get('timestamp', '')[:16]} | {t:14s} | L:{likes:5d} C:{comms:4d} | #:{str(has_hash):5s} | {cap}")

    print("\n=== MEDIAS POR FORMATO ===")
    for t, vals in by_type.items():
        avg_l = sum(x[0] for x in vals) / len(vals)
        avg_c = sum(x[1] for x in vals) / len(vals)
        print(f"  {t:18s}: {len(vals):2d} posts | media curtidas={avg_l:6.1f} | media comentarios={avg_c:5.1f}")


if __name__ == "__main__":
    main()
