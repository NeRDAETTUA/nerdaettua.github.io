"""Repair Webstudio's placeholder SEO URLs in the exported static pages.

Run this after copying a fresh Webstudio export into this repository.
"""

import html
import json
import re
from pathlib import Path


BASE_URL = "https://nerd-ua.pt"
PAGES = {
    "index.html": {
        "path": "/",
        "title": "Núcleo de Robótica Diversificada",
        "description": "O site oficial do Núcleo de Robótica Diversificada da AETTUA",
    },
    "atv/index.html": {
        "path": "/atv/",
        "title": "ShareToy 2026 | NeRD",
        "description": "Conhece o ShareToy 2026 do NeRD: recolha e reparação solidária de brinquedos na Universidade de Aveiro.",
    },
    "eq/index.html": {
        "path": "/eq/",
        "title": "Equipa | NeRD",
        "description": "Conhece a equipa do Núcleo de Robótica Diversificada da Universidade de Aveiro e os membros da direção.",
    },
    "c/index.html": {
        "path": "/c/",
        "title": "Contactos | NeRD",
        "description": "Contacta o Núcleo de Robótica Diversificada da Universidade de Aveiro.",
    },
}


def replace_tag(document: str, pattern: str, replacement: str, anchor: str) -> str:
    updated, count = re.subn(pattern, lambda _match: replacement, document, count=1, flags=re.S)
    if count:
        return updated
    if anchor not in document:
        raise ValueError(f"Could not find insertion point for {replacement}")
    return document.replace(anchor, anchor + replacement, 1)


def main() -> None:
    root = Path(__file__).resolve().parent
    for relative_path, page in PAGES.items():
        file_path = root / relative_path
        document = file_path.read_text(encoding="utf-8")
        canonical_url = BASE_URL + page["path"]
        escaped_title = html.escape(page["title"], quote=True)
        escaped_description = html.escape(page["description"], quote=True)

        document = replace_tag(
            document,
            r'<meta property="og:url" content="[^"]*"\s*/>',
            f'<meta property="og:url" content="{canonical_url}"/>',
            '<meta property="og:title"',
        )
        document = replace_tag(
            document,
            r'<link rel="canonical" href="[^"]*"\s*/>',
            f'<link rel="canonical" href="{canonical_url}"/>',
            f'<meta property="og:url" content="{canonical_url}"/>',
        )
        document = replace_tag(
            document,
            r'<meta property="og:title" content="[^"]*"\s*/>',
            f'<meta property="og:title" content="{escaped_title}"/>',
            f'<meta property="og:url" content="{canonical_url}"/>',
        )
        document = replace_tag(
            document,
            r'<meta name="description" content=".*?"\s*/>',
            f'<meta name="description" content="{escaped_description}"/>',
            f'<meta property="og:site_name" content="NeRD"/>',
        )
        document = replace_tag(
            document,
            r'<meta property="og:description" content=".*?"\s*/>',
            f'<meta property="og:description" content="{escaped_description}"/>',
            f'<meta property="og:site_name" content="NeRD"/>',
        )
        document = replace_tag(
            document,
            r'<title>.*?</title>',
            f'<title>{escaped_title}</title>',
            '<head>',
        )

        context_pattern = re.compile(
            r'(<script id="vike_pageContext" type="application/json">)(.*?)(</script>)',
            re.S,
        )
        context_match = context_pattern.search(document)
        if not context_match:
            raise ValueError(f"Could not find Webstudio page context in {relative_path}")
        context = json.loads(context_match.group(2))
        context["data"]["url"] = canonical_url
        context["data"]["system"]["origin"] = BASE_URL
        context["data"]["system"]["pathname"] = page["path"].rstrip("/") or "/"
        context["data"]["pageMeta"]["title"] = page["title"]
        context["data"]["pageMeta"]["description"] = page["description"]
        compact_context = json.dumps(context, ensure_ascii=False, separators=(",", ":"))
        document = context_pattern.sub(
            lambda match: match.group(1) + compact_context + match.group(3), document, count=1
        )
        file_path.write_text(document, encoding="utf-8", newline="")
        print(f"Updated {relative_path}: {canonical_url}")


if __name__ == "__main__":
    main()
