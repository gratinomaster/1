import gzip
import hashlib
import json
import os
import re
from datetime import datetime, time
from zoneinfo import ZoneInfo
from time import sleep
from urllib.parse import quote, unquote, urlsplit

import requests

TIMEZONE = ZoneInfo("America/Sao_Paulo")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_FILE = os.path.join(BASE_DIR, "lista1.M3U")
CACHE_DIR = os.path.join(BASE_DIR, ".m3u_cache")
MANIFEST_FILE = os.path.join(CACHE_DIR, "manifest.json")
REQUEST_TIMEOUT = 30
CONNECT_TIMEOUT = 10
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

M3U_SOURCES = [
    "https://github.com/gmtv4/rastaf/contents",
    "https://github.com/gratinomaster/1/raw/refs/heads/main/lista2.M3U",
    "https://github.com/iptv-org/iptv/raw/6b77242580c3b34d34f984265bfed2937708fce0/streams/us_moveonjoy.m3u",
    "https://github.com/strikeinthehouse/1/raw/refs/heads/main/lista_1.M3U",
    "https://github.com/otoxp/wepg/raw/df55b2ba14f8ec85bd198f85bd3c8cf35d3fa482/list/lista-globos-mitv.m3u",
    "https://github.com/punkstarbr/STR-YT/raw/refs/heads/main/REALITY.m3u",
    "https://github.com/iprtl/m3u/raw/b8507db8229defeda88512eaaf66bfe0e385e81c/Freetv.m3u",
    "https://github.com/ipstreet312/freeiptv/raw/refs/heads/master/all.m3u",
    "https://github.com/punkrastafari/neta/raw/refs/heads/main/lista_final.m3u",
]

GITHUB_API_SOURCES = [
    "https://api.github.com/repos/gmtv4/rastaf/contents",
    "https://api.github.com/repos/gratinomaster/JCTV/contents",
    "https://api.github.com/repos/strikeinthehouse/YT-OK/contents",
    "https://api.github.com/repos/punkstarbr/STR-YT/contents",
]

SCHEDULED_M3U_SOURCES = [
    {"url": "https://github.com/LITUATUI/M3UPT/raw/main/M3U/M3UPT.m3u", "start": time(17, 30), "end": time(23, 0)},
    {"url": "https://github.com/strikeinthehouse/1/raw/main/lista2.M3U", "start": time(11, 30), "end": time(13, 30)},
    {"url": "https://github.com/punkstarbr/STR-YT/raw/main/lista1.M3U", "start": time(6, 0), "end": time(23, 59)},
    {"url": "https://github.com/strikeinthehouse/M3UPT/raw/main/M3U/M3UPT.m3u", "start": time(6, 0), "end": time(23, 59)},
]

VOD_SOURCES = [
    "https://archive.org/details/television?query=cbs&sort=date&tab=collection",
]

ADDITIONAL_M3U_SOURCES = [
    "https://github.com/punkstarbr/STR-YT/raw/refs/heads/main/REALITY.m3u",
    "https://github.com/iprtl/m3u/raw/b8507db8229defeda88512eaaf66bfe0e385e81c/Freetv.m3u",
    "https://github.com/ipstreet312/freeiptv/raw/refs/heads/master/all.m3u",
    "https://github.com/punkrastafari/neta/raw/refs/heads/main/lista_final.m3u",
]

SOURCE_FALLBACKS = {
    "https://github.com/gmtv4/rastaf/contents": [
        "https://api.github.com/repos/gmtv4/rastaf/contents",
    ],
    "https://github.com/strikeinthehouse/1/raw/refs/heads/main/lista_1.M3U": [
        "https://raw.githubusercontent.com/gratinomaster/JCTV/main/lista1.m3u",
        "https://raw.githubusercontent.com/Mahiroooh270/canaisinternacionaiss/main/iptvinternacional",
    ],
    "https://github.com/strikeinthehouse/1/raw/main/lista2.M3U": [
        "https://github.com/gratinomaster/1/raw/main/lista2.M3U",
    ],
    "https://github.com/strikeinthehouse/M3UPT/raw/main/M3U/M3UPT.m3u": [
        "https://github.com/LITUATUI/M3UPT/raw/main/M3U/M3UPT.m3u",
    ],
    "https://github.com/punkstarbr/STR-YT/raw/main/lista1.M3U": [
        "https://github.com/punkstarbr/STR-YT/raw/main/lista1.m3u",
    ],
    "https://github.com/punkstarbr/STR-YT/raw/refs/heads/main/lista1.M3U": [
        "https://raw.githubusercontent.com/punkstarbr/STR-YT/main/lista1.m3u",
    ],
    "https://github.com/otoxp/wepg/raw/df55b2ba14f8ec85bd198f85bd3c8cf35d3fa482/list/lista-globos-mitv.m3u": [
        "https://raw.githubusercontent.com/25011966V/iptv/master/Teste",
    ],
    "https://github.com/toxp/wepg/raw/df55b2ba14f8ec85bd198f85bd3c8cf35d3fa482/list/lista-globos-mitv.m3u": [
        "https://raw.githubusercontent.com/25011966V/iptv/master/Teste",
    ],
    "https://github.com/ipstreet312/freeiptv/raw/refs/heads/master/all.m3u": [
        "https://web.archive.org/web/20260208044525if_/https://raw.githubusercontent.com/ipstreet312/freeiptv/master/all.m3u",
        "https://raw.githubusercontent.com/Fraewin/iptv/main/playlist.m3u",
    ],
    "https://api.github.com/repos/strikeinthehouse/YT-OK/contents": [
        "https://api.github.com/repos/punkstarbr/STR-YT/contents",
    ],
}

GITHUB_CONTENTS_PATTERN = re.compile(
    r"^https?://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)/contents/?$", re.IGNORECASE
)
GITHUB_API_CONTENTS_PATTERN = re.compile(
    r"^https?://api\.github\.com/repos/(?P<owner>[^/]+)/(?P<repo>[^/]+)/contents/?$", re.IGNORECASE
)
GITHUB_REPO_PAGE_PATTERN = re.compile(
    r"^https?://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)/?$", re.IGNORECASE
)
GITHUB_RAW_PATTERN = re.compile(
    r"^https?://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)/raw/(?P<refs>refs/heads/)?(?P<branch>[^/]+)/(?P<path>.+)$",
    re.IGNORECASE,
)
VIDEO_EXTENSIONS = (".mp4", ".m4v", ".mpeg4", ".webm", ".ogv", ".mov")
PLACEHOLDER_URLS = {
    "http://blank",
    "https://blank",
    "http://section",
    "https://section",
    "blank",
    "section",
}
MANIFEST = {}


def normalize_stream_url(url):
    if not url:
        return None
    cleaned = url.strip()
    while cleaned.startswith("+"):
        cleaned = cleaned[1:].strip()
    return cleaned


def is_stream_url(url):
    if not url or any(char.isspace() for char in url):
        return False
    cleaned = url.strip()
    if cleaned.lower() in PLACEHOLDER_URLS:
        return False
    if cleaned.lower().startswith("error"):
        return False
    try:
        parsed = urlsplit(cleaned)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.hostname)


def fetch_text(url, retries=2):
    for attempt in range(retries + 1):
        try:
            response = requests.get(
                url,
                headers=HEADERS,
                allow_redirects=True,
                timeout=(CONNECT_TIMEOUT, REQUEST_TIMEOUT),
            )
            if response.status_code == 200:
                return response.text
            if response.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                print(f"  HTTP {response.status_code}, nova tentativa em 5s")
                sleep(5)
                continue
            print(f"  Erro HTTP {response.status_code}: {url}")
            if 400 <= response.status_code < 500 and response.status_code != 429:
                return None
        except requests.exceptions.RequestException as e:
            print(f"  Falha ao acessar {url}: {e}")
            if attempt < retries:
                sleep(10)
                continue
    return None


def extract_epg_urls(line):
    urls = []
    for value in re.findall(r'(?:url-tvg|tvg-url|x-tvg-url)=["\']([^"\']+)["\']', line, flags=re.IGNORECASE):
        for part in re.split(r'[,|]', value):
            part = part.strip()
            if part.startswith("http") and part not in urls:
                urls.append(part)
    return urls


def parse_m3u(text):
    entries = []
    lines = [line.strip() for line in text.splitlines()]
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.startswith("#EXTINF"):
            i += 1
            continue
        extras = []
        url = None
        j = i + 1
        while j < len(lines):
            nxt = lines[j]
            if not nxt:
                j += 1
                continue
            if nxt.startswith("#"):
                if nxt.startswith("#EXTM3U") or nxt.startswith("#EXTINF"):
                    break
                extras.append(nxt)
                j += 1
            else:
                url = nxt
                j += 1
                break
        url = normalize_stream_url(url)
        if not is_stream_url(url):
            url = None
        if url:
            if "," in line:
                name = line.split(",")[-1].strip()
            else:
                match = re.search(r'tvg-name="([^"]*)"', line)
                name = match.group(1).strip() if match else line.strip()
            entries.append({"extinf": line, "extras": extras, "url": url, "name": name})
        i = j
    return entries


def normalize_source_url(url):
    match = GITHUB_CONTENTS_PATTERN.match(url)
    if match:
        return f"https://api.github.com/repos/{match.group('owner')}/{match.group('repo')}/contents"
    return url


def github_repo_page(url):
    match = GITHUB_CONTENTS_PATTERN.match(url) or GITHUB_API_CONTENTS_PATTERN.match(url)
    if not match:
        return None
    return f"https://github.com/{match.group('owner')}/{match.group('repo')}"


def raw_github_equivalent(url):
    match = GITHUB_RAW_PATTERN.match(url)
    if not match:
        return None
    owner = match.group("owner")
    repo = match.group("repo")
    branch = match.group("branch")
    path = match.group("path")
    return f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"


def cache_path(url):
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    return os.path.join(CACHE_DIR, f"{digest}.m3u.gz")


def format_header(epg_urls):
    if not epg_urls:
        return "#EXTM3U"
    return f'#EXTM3U url-tvg="{epg_urls[0]}" x-tvg-url="{",".join(epg_urls)}"'


def render_playlist(entries, epg_urls):
    lines = [format_header(epg_urls)]
    for entry in entries:
        lines.append(entry["extinf"])
        lines.extend(entry["extras"])
        lines.append(entry["url"])
    return "\n".join(lines) + "\n"


def load_cache(url):
    path = cache_path(url)
    if not os.path.exists(path):
        return None
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            text = f.read()
    except (OSError, EOFError, gzip.BadGzipFile) as e:
        print(f"  Falha ao ler cache: {e}")
        return None
    first_line = text.splitlines()[0] if text.splitlines() else ""
    return parse_m3u(text), extract_epg_urls(first_line)


def save_cache(url, entries, epg_urls):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with gzip.open(cache_path(url), "wt", encoding="utf-8") as f:
            f.write(render_playlist(entries, epg_urls))
        MANIFEST[url] = {
            "updated_at": datetime.now(TIMEZONE).isoformat(timespec="seconds"),
            "channels": len(entries),
        }
    except OSError as e:
        print(f"  Falha ao gravar cache: {e}")


def save_manifest():
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
            json.dump(MANIFEST, f, indent=2, ensure_ascii=False, sort_keys=True)
    except OSError as e:
        print(f"Falha ao gravar manifesto: {e}")


def load_manifest():
    if not os.path.exists(MANIFEST_FILE):
        return
    try:
        with open(MANIFEST_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            MANIFEST.update(data)
    except (OSError, ValueError) as e:
        print(f"Falha ao ler manifesto: {e}")


def source_key(url):
    return normalize_source_url(url).rstrip("/").lower()


def parse_payload(url, text, downloaded):
    epg_urls = []
    lines = text.splitlines()
    first_line = lines[0] if lines else ""

    if url.lower().endswith((".m3u", ".m3u8")) or "#EXTM3U" in text[:200]:
        print("  Arquivo M3U direto")
        epg_urls.extend(extract_epg_urls(first_line))
        return parse_m3u(text), epg_urls, True

    if "<html" in text[:2000].lower() and GITHUB_REPO_PAGE_PATTERN.match(url):
        print("  Pagina HTML do repositorio GitHub")
        entries, epg_urls = parse_github_html(url, text, downloaded)
        return entries, epg_urls, True

    try:
        contents = json.loads(text)
    except ValueError:
        print("  Conteudo nao reconhecido, ignorando")
        return [], [], False

    if not isinstance(contents, list):
        print("  Resposta JSON invalida, ignorando")
        return [], [], False

    print(f"  Diretorio GitHub com {len(contents)} itens")
    entries = []
    for item in contents:
        name = item.get("name", "")
        if not name.lower().endswith((".m3u", ".m3u8")):
            continue
        download_url = item.get("download_url")
        if not download_url or download_url in downloaded:
            continue
        downloaded.add(download_url)
        print(f"  Baixando: {name}")
        m3u_text = fetch_text(download_url)
        if m3u_text is None:
            continue
        sub_lines = m3u_text.splitlines()
        epg_urls.extend(extract_epg_urls(sub_lines[0] if sub_lines else ""))
        entries.extend(parse_m3u(m3u_text))
    return entries, epg_urls, True


def parse_github_html(page_url, text, downloaded):
    match = GITHUB_REPO_PAGE_PATTERN.match(page_url)
    if not match:
        return [], []
    owner = match.group("owner")
    repo = match.group("repo")
    paths = []
    for href in re.findall(r'href="/[^"]+/blob/([^"?#]+)"', text, flags=re.IGNORECASE):
        path = unquote(href)
        if "/" in path:
            path = path.split("/", 1)[1]
        if not path.lower().endswith((".m3u", ".m3u8")) or path in paths:
            continue
        paths.append(path)
    entries = []
    epg_urls = []
    for path in paths:
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{quote(path, safe='/')}"
        if raw_url in downloaded:
            continue
        downloaded.add(raw_url)
        print(f"  Baixando: {path}")
        m3u_text = fetch_text(raw_url)
        if m3u_text is None:
            continue
        sub_lines = m3u_text.splitlines()
        epg_urls.extend(extract_epg_urls(sub_lines[0] if sub_lines else ""))
        entries.extend(parse_m3u(m3u_text))
    return entries, epg_urls


def source_candidates(url):
    candidates = []
    target = normalize_source_url(url)
    if target != url:
        print(f"  Convertido para API: {target}")
    candidates.append(target)
    raw_equivalent = raw_github_equivalent(url)
    if raw_equivalent and raw_equivalent not in candidates:
        candidates.append(raw_equivalent)
    for fallback in SOURCE_FALLBACKS.get(url, []):
        if fallback not in candidates:
            candidates.append(fallback)
    for candidate in list(candidates):
        repo_page = github_repo_page(candidate)
        if repo_page and repo_page not in candidates:
            candidates.append(repo_page)
    return candidates


def fetch_source(url):
    # O controle de arquivos ja baixados vale apenas para esta fonte,
    # para que uma fonte (ou fallback) nao impeça outra de coletar os seus arquivos.
    downloaded = set()
    saw_valid = False
    for index, candidate in enumerate(source_candidates(url)):
        if candidate != normalize_source_url(url):
            print(f"  Tentando alternativa: {candidate}")
        text = fetch_text(candidate)
        if text is None:
            continue
        entries, epg_urls, valid = parse_payload(candidate, text, downloaded)
        saw_valid = saw_valid or valid
        if entries:
            return entries, epg_urls, True
    return [], [], saw_valid


def collect_source(url, allow_network=True):
    if allow_network:
        entries, epg_urls, reachable = fetch_source(url)
        if entries:
            save_cache(url, entries, epg_urls)
            return entries, epg_urls
        if reachable:
            print("  Fonte sem canais, preservando dados anteriores")
        else:
            print("  Fonte indisponivel, preservando dados anteriores")
    else:
        print("  Fora do horario, sem atualizar")
    cached = load_cache(url)
    if cached is None:
        if not allow_network:
            print("  Sem cache anterior, coletando uma unica vez")
            entries, epg_urls, ok = fetch_source(url)
            if ok and entries:
                save_cache(url, entries, epg_urls)
                return entries, epg_urls
        print("  Sem dados preservados")
        return [], []
    print(f"  Dados preservados do cache: {len(cached[0])} canais")
    return cached[0], cached[1]


def in_schedule(start, end):
    now = datetime.now(TIMEZONE).time()
    if start <= end:
        return start <= now <= end
    return now >= start or now <= end


def collect_vod(downloaded):
    entries = []
    epg_urls = []
    print("Processando VOD do Internet Archive")
    for details_url in VOD_SOURCES:
        match = re.search(r"query=([^&]+)", details_url)
        query_term = match.group(1) if match else "cbs"
        params = [
            ("q", f"collection:television AND {query_term}"),
            ("fl[]", "identifier"),
            ("fl[]", "title"),
            ("rows", "25"),
            ("page", "1"),
            ("output", "json"),
            ("sort[]", "date desc"),
        ]
        try:
            response = requests.get(
                "https://archive.org/advancedsearch.php",
                params=params,
                headers=HEADERS,
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            docs = response.json().get("response", {}).get("docs", [])
        except (requests.exceptions.RequestException, ValueError) as e:
            print(f"  Falha na busca do Archive: {e}")
            continue

        for doc in docs:
            identifier = doc.get("identifier")
            if not identifier:
                continue
            try:
                meta_response = requests.get(
                    f"https://archive.org/metadata/{identifier}",
                    headers=HEADERS,
                    timeout=REQUEST_TIMEOUT,
                )
                meta_response.raise_for_status()
                meta = meta_response.json()
            except (requests.exceptions.RequestException, ValueError):
                continue

            files = meta.get("files", [])
            video_file = None
            for candidate in files:
                name = candidate.get("name", "")
                if not name.lower().endswith(VIDEO_EXTENSIONS):
                    continue
                if candidate.get("private") or candidate.get("private_original"):
                    continue
                if candidate.get("source") == "derivative":
                    continue
                video_file = candidate
                break
            if not video_file:
                continue

            title = doc.get("title") or meta.get("metadata", {}).get("title") or identifier
            if isinstance(title, list):
                title = title[0] if title else identifier
            title = " ".join(str(title).split())
            if not title:
                continue
            thumbnail = f"https://archive.org/services/img/{identifier}"
            play_url = f"https://archive.org/download/{identifier}/{quote(video_file['name'])}"
            entries.append({
                "extinf": f'#EXTINF:-1 group-title="VOD" tvg-logo="{thumbnail}",{title}',
                "extras": [],
                "url": play_url,
                "name": title,
            })
            print(f"  VOD encontrado: {title}")

    vod_url = VOD_SOURCES[0] if VOD_SOURCES else None
    if entries:
        if vod_url:
            save_cache(vod_url, entries, epg_urls)
        return entries, epg_urls
    if vod_url:
        cached = load_cache(vod_url)
        if cached is not None:
            print(f"  VOD preservado do cache: {len(cached[0])} itens")
            return cached[0], cached[1]
    return entries, epg_urls


def main():
    load_manifest()
    all_entries = []
    epg_urls = []
    seen_sources = set()

    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, encoding="utf-8") as f:
                previous_header = f.readline().strip()
            epg_urls.extend(extract_epg_urls(previous_header))
        except OSError as e:
            print(f"Falha ao ler o EPG anterior: {e}")

    def add_source(url, allow_network=True):
        key = source_key(url)
        if key in seen_sources:
            print(f"Ja processada, ignorando duplicata: {url}")
            return
        seen_sources.add(key)
        print(f"Processando: {url}")
        entries, found_epg = collect_source(url, allow_network=allow_network)
        all_entries.extend(entries)
        epg_urls.extend(found_epg)

    print("\n=== A. Playlists M3U ===")
    for source_url in M3U_SOURCES:
        add_source(source_url)

    print("\n=== B. Repositorios via API do GitHub ===")
    for source_url in GITHUB_API_SOURCES:
        add_source(source_url)

    print("\n=== C. Fontes programadas ===")
    for item in SCHEDULED_M3U_SOURCES:
        allowed = in_schedule(item["start"], item["end"])
        state = "dentro" if allowed else "fora"
        print(f"Janela {item['start'].strftime('%H:%M')}-{item['end'].strftime('%H:%M')} ({state}): {item['url']}")
        add_source(item["url"], allow_network=allowed)

    print("\n=== D. VOD do Internet Archive ===")
    vod_entries, vod_epg = collect_vod(set())
    all_entries.extend(vod_entries)
    epg_urls.extend(vod_epg)

    print("\n=== E. Fontes adicionais ===")
    for source_url in ADDITIONAL_M3U_SOURCES:
        add_source(source_url)

    deduped = []
    seen_channels = set()
    for entry in all_entries:
        key = entry["url"]
        if key in seen_channels:
            continue
        seen_channels.add(key)
        deduped.append(entry)

    unique_epg = []
    for epg_url in epg_urls:
        if epg_url not in unique_epg:
            unique_epg.append(epg_url)

    if not deduped:
        print("Nenhum canal coletado; preservando o arquivo existente")
        save_manifest()
        return

    header = format_header(unique_epg)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(header + "\n")
        for entry in deduped:
            f.write(entry["extinf"] + "\n")
            for extra in entry["extras"]:
                f.write(extra + "\n")
            f.write(entry["url"] + "\n")

    save_manifest()

    print(f"\n{OUTPUT_FILE} salvo com {len(deduped)} canais ({len(all_entries)} antes da remocao de duplicados)")
    if unique_epg:
        print(f"EPG preservado: {len(unique_epg)} URLs")


if __name__ == "__main__":
    main()
