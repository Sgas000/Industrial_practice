import sys
import time
import sqlite3
import datetime
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup




def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS audits (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            url         TEXT    NOT NULL,
            started_at  TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS pages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            audit_id    INTEGER NOT NULL,
            url         TEXT    NOT NULL,
            status_code INTEGER,
            load_time   REAL,
            title       TEXT,
            description TEXT,
            keywords    TEXT,
            FOREIGN KEY (audit_id) REFERENCES audits(id)
        );

        CREATE TABLE IF NOT EXISTS links (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            audit_id    INTEGER NOT NULL,
            source_url  TEXT    NOT NULL,
            target_url  TEXT    NOT NULL,
            status_code INTEGER,
            is_broken   INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (audit_id) REFERENCES audits(id)
        );
    """)
    conn.commit()




HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; SiteAuditor/1.0; "
        "+https://github.com/your-repo/site-auditor)"
    )
}


def fetch_page(url: str, timeout: int = 10) -> tuple[requests.Response | None, float]:

    try:
        t0 = time.time()
        response = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        elapsed = time.time() - t0
        return response, elapsed
    except requests.RequestException as exc:
        print(f"    [ERROR] Could not fetch {url}: {exc}")
        return None, 0.0


def check_link(url: str, timeout: int = 8) -> int | None:

    try:
        resp = requests.head(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        if resp.status_code == 405:          # Method Not Allowed → retry with GET
            resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        return resp.status_code
    except requests.RequestException:
        return None




def extract_meta(soup: BeautifulSoup) -> dict[str, str | None]:
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else None

    def _meta(name: str) -> str | None:
        tag = soup.find("meta", attrs={"name": name})
        if tag and tag.get("content"):
            return tag["content"].strip()
        return None

    return {
        "title":       title,
        "description": _meta("description"),
        "keywords":    _meta("keywords"),
    }


def extract_links(soup: BeautifulSoup, base_url: str) -> list[str]:

    seen: set[str] = set()
    links: list[str] = []

    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()

        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue

        full_url = urljoin(base_url, href)

        parsed = urlparse(full_url)
        full_url = parsed._replace(fragment="").geturl()

        if full_url not in seen:
            seen.add(full_url)
            links.append(full_url)

    return links



def is_same_domain(url: str, base_domain: str) -> bool:
    return urlparse(url).netloc == base_domain


def audit_site(start_url: str, max_pages: int = 20) -> None:
    """
    Main audit entry point.

    Crawls pages within the same domain (up to max_pages),
    records SEO meta data and load times,
    checks every discovered link for HTTP errors,
    and writes everything to audit.db + a text report.
    """
    base_domain = urlparse(start_url).netloc
    print(f"\n{'='*60}")
    print(f"  Site Auditor — {start_url}")
    print(f"{'='*60}\n")

    conn = sqlite3.connect("audit.db")
    init_db(conn)

    started_at = datetime.datetime.now().isoformat(timespec="seconds")
    cursor = conn.execute(
        "INSERT INTO audits (url, started_at) VALUES (?, ?)",
        (start_url, started_at),
    )
    audit_id = cursor.lastrowid
    conn.commit()
    queue: list[str] = [start_url]
    visited: set[str] = set()
    all_results: list[dict] = []         
    all_link_results: list[dict] = []    

    while queue and len(visited) < max_pages:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)

        print(f"[PAGE] {url}")
        response, load_time = fetch_page(url)

        if response is None:
            page_data = {
                "url": url, "status_code": None, "load_time": 0.0,
                "title": None, "description": None, "keywords": None,
            }
            all_results.append(page_data)
            conn.execute(
                "INSERT INTO pages (audit_id, url, status_code, load_time) VALUES (?,?,?,?)",
                (audit_id, url, None, 0.0),
            )
            conn.commit()
            continue

        print(f"         status={response.status_code}  load={load_time:.2f}s")

        soup = BeautifulSoup(response.text, "html.parser")
        meta = extract_meta(soup)
        links = extract_links(soup, url)

        page_data = {
            "url": url,
            "status_code": response.status_code,
            "load_time": round(load_time, 3),
            **meta,
        }
        all_results.append(page_data)

        conn.execute(
            """INSERT INTO pages
               (audit_id, url, status_code, load_time, title, description, keywords)
               VALUES (?,?,?,?,?,?,?)""",
            (audit_id, url,
             response.status_code, load_time,
             meta["title"], meta["description"], meta["keywords"]),
        )
        conn.commit()

        for link in links:
            if link in visited:
                continue

            print(f"  [LINK] {link[:80]}", end="", flush=True)
            status = check_link(link)
            is_broken = int(status is None or status >= 400)
            print(f"  → {status or 'ERR'}{'  ✗ BROKEN' if is_broken else ''}")

            link_data = {
                "source": url,
                "target": link,
                "status_code": status,
                "is_broken": bool(is_broken),
            }
            all_link_results.append(link_data)

            conn.execute(
                """INSERT INTO links
                   (audit_id, source_url, target_url, status_code, is_broken)
                   VALUES (?,?,?,?,?)""",
                (audit_id, url, link, status, is_broken),
            )
            conn.commit()

            if is_same_domain(link, base_domain) and link not in visited:
                queue.append(link)

    conn.close()

    report = generate_report(start_url, started_at, all_results, all_link_results)
    report_file = "audit_report.txt"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"\n{'='*60}")
    print(f"  Audit complete. Report saved to: {report_file}")
    print(f"  Raw data saved to:               audit.db")
    print(f"{'='*60}\n")



def generate_report(
    start_url: str,
    started_at: str,
    pages: list[dict],
    links: list[dict],
) -> str:
    broken_links  = [l for l in links if l["is_broken"]]
    slow_pages    = [p for p in pages if p["load_time"] and p["load_time"] > 2.0]
    missing_title = [p for p in pages if not p.get("title")]
    missing_desc  = [p for p in pages if not p.get("description")]

    lines = [
        "=" * 60,
        "  SITE AUDIT REPORT",
        "=" * 60,
        f"  URL:     {start_url}",
        f"  Date:    {started_at}",
        f"  Pages crawled:  {len(pages)}",
        f"  Links checked:  {len(links)}",
        "=" * 60,
        "",
        "── SUMMARY ──────────────────────────────────────────────",
        f"  Broken links:        {len(broken_links)}",
        f"  Slow pages (>2s):    {len(slow_pages)}",
        f"  Missing <title>:     {len(missing_title)}",
        f"  Missing description: {len(missing_desc)}",
        "",
    ]

    lines.append("── PAGES ────────────────────────────────────────────────")
    for p in pages:
        lines.append(f"\n  {p['url']}")
        lines.append(f"    Status:      {p['status_code'] or 'N/A'}")
        lines.append(f"    Load time:   {p['load_time']:.2f}s")
        lines.append(f"    Title:       {p.get('title') or '⚠ MISSING'}")
        lines.append(f"    Description: {p.get('description') or '⚠ MISSING'}")
        lines.append(f"    Keywords:    {p.get('keywords') or '—'}")

    if broken_links:
        lines.append("\n── BROKEN LINKS ─────────────────────────────────────────")
        for l in broken_links:
            lines.append(f"\n  Source: {l['source']}")
            lines.append(f"  Target: {l['target']}")
            lines.append(f"  Status: {l['status_code'] or 'Connection Error'}")

    if slow_pages:
        lines.append("\n── SLOW PAGES (>2s) ─────────────────────────────────────")
        for p in sorted(slow_pages, key=lambda x: x["load_time"], reverse=True):
            lines.append(f"  {p['load_time']:.2f}s  {p['url']}")

    lines.append("\n" + "=" * 60)
    lines.append("  End of report")
    lines.append("=" * 60)

    return "\n".join(lines)



if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python site_auditor.py <URL>")
        print("Example: python site_auditor.py https://example.com")
        sys.exit(1)

    target = sys.argv[1]
    if not target.startswith(("http://", "https://")):
        target = "https://" + target

    audit_site(target)
