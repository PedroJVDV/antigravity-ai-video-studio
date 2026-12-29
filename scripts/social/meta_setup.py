"""Configura e valida a conexao com a Meta Graph API (multiplas Paginas FB + Instagram).

Uso:
    python scripts/social/meta_setup.py

Le META_APP_ID, META_APP_SECRET e META_USER_TOKEN do .env, troca por um
Long-Lived User Token, busca TODAS as Paginas do Facebook autorizadas e suas
contas do Instagram vinculadas, valida os Page Access Tokens permanentes,
salva o catalogo completo em scripts/social/accounts.json e atualiza o .env
com a primeira conta como padrao.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

GRAPH_VERSION = "v22.0"
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_VERSION}"
ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT_DIR / ".env"
ACCOUNTS_PATH = Path(__file__).resolve().parent / "accounts.json"


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "conta"


def load_env(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.exists():
        return data
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        data[key.strip()] = val.strip().strip('"').strip("'")
    return data


def upsert_env(path: Path, updates: dict[str, str]) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    remaining = dict(updates)
    new_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in remaining:
                new_lines.append(f"{key}={remaining.pop(key)}")
                continue
        new_lines.append(line)

    if remaining:
        if new_lines and new_lines[-1].strip() != "":
            new_lines.append("")
        for key, val in remaining.items():
            new_lines.append(f"{key}={val}")

    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def graph_get(endpoint: str, params: dict[str, str]) -> dict:
    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"\n[ERRO HTTP {exc.code}] em {endpoint}:\n{body}\n", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    env = load_env(ENV_PATH)

    app_id = env.get("META_APP_ID") or os.environ.get("META_APP_ID") or ""
    app_secret = env.get("META_APP_SECRET") or os.environ.get("META_APP_SECRET") or ""
    short_token = env.get("META_USER_TOKEN") or os.environ.get("META_USER_TOKEN") or ""

    if not (app_id and app_secret and short_token):
        print("Faltam credenciais no .env (META_APP_ID, META_APP_SECRET ou META_USER_TOKEN).")
        sys.exit(1)

    print("1/3 Trocando token temporario por Long-Lived User Token...")
    long_resp = graph_get(
        "oauth/access_token",
        {
            "grant_type": "fb_exchange_token",
            "client_id": app_id,
            "client_secret": app_secret,
            "fb_exchange_token": short_token,
        },
    )
    long_user_token = long_resp["access_token"]
    print("    OK! Long-Lived User Token obtido.")

    print("2/3 Buscando Paginas do Facebook e contas do Instagram vinculadas...")
    pages_resp = graph_get(
        "me/accounts",
        {
            "fields": "id,name,access_token,instagram_business_account{id,username,name}",
            "limit": "100",
            "access_token": long_user_token,
        },
    )
    pages = pages_resp.get("data", [])
    if not pages:
        print(
            "\nNenhuma Pagina do Facebook encontrada nesse token.\n"
            "Verifique se voce marcou 'pages_show_list' e selecionou suas Paginas ao autorizar."
        )
        sys.exit(1)

    accounts: dict[str, dict] = {}
    used_slugs: set[str] = set()

    for page in pages:
        base_slug = slugify(page["name"])
        slug = base_slug
        n = 2
        while slug in used_slugs:
            slug = f"{base_slug}-{n}"
            n += 1
        used_slugs.add(slug)

        ig_info = page.get("instagram_business_account") or {}
        accounts[slug] = {
            "slug": slug,
            "fb_page_id": page["id"],
            "fb_page_name": page["name"],
            "fb_page_access_token": page["access_token"],
            "ig_user_id": ig_info.get("id", ""),
            "ig_username": ig_info.get("username", ""),
            "ig_name": ig_info.get("name", ""),
        }

    ACCOUNTS_PATH.write_text(
        json.dumps({"graph_version": GRAPH_VERSION, "accounts": accounts}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    first = next(iter(accounts.values()))
    print(f"3/3 Validando token permanente via debug_token ({first['fb_page_name']})...")
    debug_resp = graph_get(
        "debug_token",
        {
            "input_token": first["fb_page_access_token"],
            "access_token": f"{app_id}|{app_secret}",
        },
    )
    token_data = debug_resp.get("data", {})
    expires_at = token_data.get("expires_at", -1)
    scopes = token_data.get("scopes", [])

    updates = {
        "META_GRAPH_VERSION": GRAPH_VERSION,
        "META_USER_TOKEN": long_user_token,
        "META_PAGE_ACCESS_TOKEN": first["fb_page_access_token"],
        "FB_PAGE_ID": first["fb_page_id"],
        "FB_PAGE_NAME": first["fb_page_name"],
        "IG_USER_ID": first["ig_user_id"],
        "IG_USERNAME": first["ig_username"],
    }
    upsert_env(ENV_PATH, updates)

    print("\n=== CONEXAO META CONFIGURADA COM SUCESSO ===")
    print(f"Total de Paginas conectadas: {len(accounts)}")
    for slug, acc in accounts.items():
        ig_str = f"@{acc['ig_username']} (ID: {acc['ig_user_id']})" if acc["ig_user_id"] else "sem Instagram vinculado"
        print(f"  - [{slug}] FB: {acc['fb_page_name']} ({acc['fb_page_id']}) | IG: {ig_str}")
    print(f"\nExpiracao dos Page Tokens : {'NUNCA (Permanente!)' if expires_at == 0 else expires_at}")
    print(f"Permissoes ativas         : {', '.join(scopes)}")
    print(f"Catalogo salvo em         : {ACCOUNTS_PATH}")
    print(f"Conta padrao no .env      : {first['fb_page_name']}")


if __name__ == "__main__":
    main()
