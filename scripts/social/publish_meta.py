"""Publicador automatico na Meta Graph API (Instagram Feed/Stories + Facebook Feed/Stories).

Suporta dois modos claros:
- --image caminho/foto.jpg  -> publica em FORMATO IMAGEM PURA (IG Feed Photo, IG Story Photo, FB Feed Photo, FB Photo Story)
- --video caminho/video.mp4 -> publica em FORMATO VIDEO (IG Reels, IG Video Story, FB Reels, FB Video Story)
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ACCOUNTS_PATH = Path(__file__).resolve().parent / "accounts.json"


def load_account(slug: str) -> tuple[str, dict]:
    if not ACCOUNTS_PATH.exists():
        raise FileNotFoundError(
            f"Arquivo {ACCOUNTS_PATH} nao encontrado. Rode scripts/social/meta_setup.py primeiro."
        )
    data = json.loads(ACCOUNTS_PATH.read_text(encoding="utf-8"))
    version = data.get("graph_version", "v22.0")
    accounts = data.get("accounts", {})
    if slug not in accounts:
        available = ", ".join(accounts.keys())
        raise KeyError(f"Conta '{slug}' nao encontrada. Disponiveis: {available}")
    return version, accounts[slug]


def http_json(
    url: str,
    method: str = "GET",
    params: dict[str, str] | None = None,
    data_bytes: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> dict:
    if params:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, data=data_bytes, method=method)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} em {url}: {body}") from exc


def http_multipart(url: str, fields: dict[str, str], file_field: str, file_path: Path) -> dict:
    boundary = f"----MetaBoundary{uuid.uuid4().hex}"
    parts: list[bytes] = []
    for k, v in fields.items():
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
            f"{v}\r\n".encode("utf-8")
        )
    mime = mimetypes.guess_type(file_path.name)[0] or "image/jpeg"
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode("utf-8")
        + file_path.read_bytes()
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    return http_json(
        url,
        method="POST",
        data_bytes=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )


def upload_binary_to_rupload(upload_url: str, token: str, file_path: Path) -> dict:
    payload = file_path.read_bytes()
    headers = {
        "Authorization": f"OAuth {token}",
        "offset": "0",
        "file_size": str(len(payload)),
        "Content-Type": "application/octet-stream",
    }
    return http_json(upload_url, method="POST", data_bytes=payload, headers=headers)


def wait_ig_container(graph_base: str, creation_id: str, token: str, timeout_s: int = 300) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        res = http_json(
            f"{graph_base}/{creation_id}",
            params={"fields": "status_code,status", "access_token": token},
        )
        code = res.get("status_code", "")
        if code in {"FINISHED", ""}:
            return
        if code in {"ERROR", "EXPIRED"}:
            raise RuntimeError(f"Container IG {creation_id} falhou: {res}")
        time.sleep(4)
    raise TimeoutError(f"Timeout aguardando processamento do container IG {creation_id}")


# ==================== PUBLICACAO DE IMAGEM PURA ====================

def upload_fb_photo(
    graph_base: str, page_id: str, token: str, image_path: Path, published: bool, caption: str = ""
) -> tuple[str, str]:
    fields = {
        "access_token": token,
        "published": "true" if published else "false",
    }
    if published and caption:
        fields["caption"] = caption
    res = http_multipart(f"{graph_base}/{page_id}/photos", fields, "source", image_path)
    photo_id = str(res["id"])
    # Obtem URL publica da CDN da Meta para usar no Instagram Graph API
    info = http_json(f"{graph_base}/{photo_id}", params={"fields": "images", "access_token": token})
    images = info.get("images") or []
    image_url = images[0]["source"] if images else ""
    return photo_id, image_url


def publish_fb_photo_story(graph_base: str, page_id: str, token: str, photo_id: str) -> str:
    res = http_json(
        f"{graph_base}/{page_id}/photo_stories",
        method="POST",
        params={"photo_id": photo_id, "access_token": token},
    )
    return str(res.get("post_id") or res.get("id") or photo_id)


def publish_ig_photo(
    graph_base: str, ig_user_id: str, token: str, image_url: str, caption: str, is_story: bool
) -> str:
    params = {"image_url": image_url, "access_token": token}
    if is_story:
        params["media_type"] = "STORIES"
    elif caption:
        params["caption"] = caption

    init = http_json(f"{graph_base}/{ig_user_id}/media", method="POST", params=params)
    creation_id = init["id"]
    wait_ig_container(graph_base, creation_id, token)
    pub = http_json(
        f"{graph_base}/{ig_user_id}/media_publish",
        method="POST",
        params={"creation_id": creation_id, "access_token": token},
    )
    return str(pub["id"])


# ==================== PUBLICACAO DE VIDEO ====================

def publish_ig_video(
    graph_base: str, ig_user_id: str, token: str, video_path: Path, caption: str, media_type: str
) -> str:
    params = {
        "media_type": media_type,
        "upload_type": "resumable",
        "access_token": token,
    }
    if media_type == "REELS" and caption:
        params["caption"] = caption

    init = http_json(f"{graph_base}/{ig_user_id}/media", method="POST", params=params)
    creation_id = init["id"]
    upload_uri = init["uri"]

    upload_binary_to_rupload(upload_uri, token, video_path)
    wait_ig_container(graph_base, creation_id, token)

    pub = http_json(
        f"{graph_base}/{ig_user_id}/media_publish",
        method="POST",
        params={"creation_id": creation_id, "access_token": token},
    )
    return str(pub["id"])


def publish_fb_reel(graph_base: str, page_id: str, token: str, video_path: Path, caption: str) -> str:
    init = http_json(
        f"{graph_base}/{page_id}/video_reels",
        method="POST",
        params={"upload_phase": "start", "access_token": token},
    )
    video_id = init["video_id"]
    upload_url = init["upload_url"]
    upload_binary_to_rupload(upload_url, token, video_path)
    fin = http_json(
        f"{graph_base}/{page_id}/video_reels",
        method="POST",
        params={
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": caption,
            "access_token": token,
        },
    )
    return str(fin.get("post_id") or video_id)


def publish_fb_story_video(graph_base: str, page_id: str, token: str, video_path: Path) -> str:
    init = http_json(
        f"{graph_base}/{page_id}/video_stories",
        method="POST",
        params={"upload_phase": "start", "access_token": token},
    )
    video_id = init["video_id"]
    upload_url = init["upload_url"]
    upload_binary_to_rupload(upload_url, token, video_path)
    fin = http_json(
        f"{graph_base}/{page_id}/video_stories",
        method="POST",
        params={"upload_phase": "finish", "video_id": video_id, "access_token": token},
    )
    return str(fin.get("post_id") or video_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Publicar IMAGEM ou VIDEO nos 4 canais Meta")
    parser.add_argument("--account", default="sao-miguel-shop")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--image", type=Path, help="Arquivo JPG/PNG para publicar em FORMATO IMAGEM")
    group.add_argument("--video", type=Path, help="Arquivo MP4 para publicar em FORMATO VIDEO")
    parser.add_argument("--caption", default="")
    parser.add_argument("--caption-file", type=Path)
    parser.add_argument("--targets", default="ig_feed,ig_story,fb_feed,fb_story")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    version, acc = load_account(args.account)
    graph_base = f"https://graph.facebook.com/{version}"
    caption = args.caption
    if args.caption_file and args.caption_file.exists():
        caption = args.caption_file.read_text(encoding="utf-8").strip()

    targets = [t.strip() for t in args.targets.split(",") if t.strip()]
    token = acc["fb_page_access_token"]
    page_id = acc["fb_page_id"]
    ig_user_id = acc["ig_user_id"]

    mode = "IMAGEM" if args.image else "VIDEO"
    media_path = (args.image or args.video).resolve()
    if not media_path.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {media_path}")

    print(f"Conta : {acc['fb_page_name']} (FB: {page_id}) | @{acc['ig_username']} (IG: {ig_user_id})")
    print(f"Modo  : {mode} -> {media_path.name} ({media_path.stat().st_size // 1024} KB)")
    print(f"Alvos : {', '.join(targets)}")

    if args.dry_run:
        print("\n[DRY-RUN] Validacao OK!")
        return

    results: dict[str, str] = {}

    if args.image:
        hosted_url = ""
        if "fb_feed" in targets:
            print("\n-> Publicando IMAGEM em fb_feed...")
            try:
                pid, url = upload_fb_photo(graph_base, page_id, token, media_path, published=True, caption=caption)
                results["fb_feed"] = pid
                hosted_url = url
                print(f"   OK! ID publicado: {pid}")
            except Exception as exc:
                results["fb_feed"] = f"ERRO: {exc}"
                print(f"   [ERRO] fb_feed: {exc}", file=sys.stderr)

        if "fb_story" in targets:
            print("\n-> Publicando IMAGEM em fb_story...")
            try:
                unpub_id, url = upload_fb_photo(graph_base, page_id, token, media_path, published=False)
                if not hosted_url:
                    hosted_url = url
                sid = publish_fb_photo_story(graph_base, page_id, token, unpub_id)
                results["fb_story"] = sid
                print(f"   OK! ID publicado: {sid}")
            except Exception as exc:
                results["fb_story"] = f"ERRO: {exc}"
                print(f"   [ERRO] fb_story: {exc}", file=sys.stderr)

        if ("ig_feed" in targets or "ig_story" in targets) and not hosted_url:
            _, hosted_url = upload_fb_photo(graph_base, page_id, token, media_path, published=False)

        if "ig_feed" in targets:
            print("\n-> Publicando IMAGEM em ig_feed...")
            try:
                iid = publish_ig_photo(graph_base, ig_user_id, token, hosted_url, caption, is_story=False)
                results["ig_feed"] = iid
                print(f"   OK! ID publicado: {iid}")
            except Exception as exc:
                results["ig_feed"] = f"ERRO: {exc}"
                print(f"   [ERRO] ig_feed: {exc}", file=sys.stderr)

        if "ig_story" in targets:
            print("\n-> Publicando IMAGEM em ig_story...")
            try:
                isid = publish_ig_photo(graph_base, ig_user_id, token, hosted_url, "", is_story=True)
                results["ig_story"] = isid
                print(f"   OK! ID publicado: {isid}")
            except Exception as exc:
                results["ig_story"] = f"ERRO: {exc}"
                print(f"   [ERRO] ig_story: {exc}", file=sys.stderr)
    else:
        for target in targets:
            print(f"\n-> Publicando VIDEO em {target}...")
            try:
                if target == "ig_feed":
                    results[target] = publish_ig_video(graph_base, ig_user_id, token, media_path, caption, "REELS")
                elif target == "ig_story":
                    results[target] = publish_ig_video(graph_base, ig_user_id, token, media_path, "", "STORIES")
                elif target == "fb_feed":
                    results[target] = publish_fb_reel(graph_base, page_id, token, media_path, caption)
                elif target == "fb_story":
                    results[target] = publish_fb_story_video(graph_base, page_id, token, media_path)
                print(f"   OK! ID publicado: {results[target]}")
            except Exception as exc:
                results[target] = f"ERRO: {exc}"
                print(f"   [ERRO] {target}: {exc}", file=sys.stderr)

    print("\n=== RESUMO DA PUBLICACAO ===")
    for k, v in results.items():
        print(f"  {k:10s}: {v}")


if __name__ == "__main__":
    main()
