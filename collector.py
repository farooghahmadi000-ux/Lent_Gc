import json
import re
import urllib.request
import urllib.parse
from pathlib import Path

OUTPUT = Path("collected_configs.txt")

SEARCHES = [
    "v2ray subscription",
    "free v2ray configs",
    "vless vmess trojan configs"
]

PATTERN = re.compile(
    r'(?:vless|vmess|trojan|ss)://[^\s<>"\']+',
    re.IGNORECASE
)

def request(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Lent-Gc-Collector"}
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return response.read()

def collect():
    found = set()

    for query in SEARCHES:
        url = (
            "https://api.github.com/search/repositories?q="
            + urllib.parse.quote(query)
            + "&sort=updated&per_page=10"
        )

        try:
            data = json.loads(request(url))
        except Exception as error:
            print("GitHub search error:", error)
            continue

        for repo in data.get("items", []):
            branch = repo.get("default_branch", "main")
            owner = repo["owner"]["login"]
            name = repo["name"]

            api = (
                f"https://api.github.com/repos/"
                f"{owner}/{name}/git/trees/{branch}?recursive=1"
            )

            try:
                tree = json.loads(request(api))
            except Exception:
                continue

            files = [
                item for item in tree.get("tree", [])
                if item.get("type") == "blob"
                and any(word in item["path"].lower()
                        for word in ("config", "sub", "proxy"))
                and item.get("size", 0) < 500000
            ]

            for item in files[:8]:
                raw = (
                    f"https://raw.githubusercontent.com/"
                    f"{owner}/{name}/{branch}/{item['path']}"
                )

                try:
                    content = request(raw).decode(
                        "utf-8", errors="ignore"
                    )
                    found.update(PATTERN.findall(content))
                except Exception:
                    continue

    old = set()
    if OUTPUT.exists():
        old.update(OUTPUT.read_text(
            encoding="utf-8"
        ).splitlines())

    combined = old | found
    OUTPUT.write_text(
        "\n".join(sorted(combined)),
        encoding="utf-8"
    )

    print("New configs:", len(combined - old))
    print("Total configs:", len(combined))

if __name__ == "__main__":
    collect()
