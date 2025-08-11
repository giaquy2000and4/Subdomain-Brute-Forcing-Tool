import argparse
import concurrent.futures
import csv
import json
import re
import socket
import sys
from threading import Lock
from typing import List, Optional, Tuple

import requests
from colorama import Fore, Style, init

# Initialize color output
init(autoreset=True)

DEFAULT_TIMEOUT = 5.0

# --- Thread-safe logging -------------------------------------------------------
_print_lock = Lock()
def log(msg: str, color: str = "") -> None:
    """Print one complete line, atomically, to avoid interleaved lines from threads."""
    with _print_lock:
        print((color or "") + msg, flush=True)

# --- Wordlist label cleaning/validation ---------------------------------------
# DNS label: 1..63 chars, a-z0-9- only, cannot start/end with '-'
LABEL_RE = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")

def is_valid_label(s: str) -> bool:
    return bool(LABEL_RE.match(s))

def clean_label(raw: str) -> str:
    """Normalize a raw line from the wordlist into a safe DNS label candidate."""
    s = raw.strip().lower()
    # Trim any stray punctuation that sometimes appears in lists
    s = s.strip().strip(".").strip("/")
    return s

def read_wordlist(path: str) -> List[str]:
    """Read unique, cleaned, valid labels from a wordlist."""
    seen = set()
    out: List[str] = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            w = clean_label(line)
            if not w or w.startswith("#"):
                continue
            if not is_valid_label(w):
                continue
            if w not in seen:
                seen.add(w)
                out.append(w)
    return out

# --- Domain normalization ------------------------------------------------------
def normalize_domain(s: str) -> str:
    """
    Normalize user-supplied domain:
    - Strip scheme, path, query, fragment
    - Drop port if present
    - Remove trailing dot or slash
    - Lowercase
    """
    s = s.strip()
    if "://" in s:
        from urllib.parse import urlparse
        p = urlparse(s)
        host = p.hostname or ""
    else:
        # If someone pastes "example.com/foo", keep only the host part
        host = s.split("/")[0]
    host = host.split(":")[0].strip().strip(".").strip("/").lower()
    if not host or "." not in host:
        raise SystemExit("Invalid domain. Use a bare hostname, e.g. qldaotao.utehy.edu.vn")
    return host

# --- Network helpers -----------------------------------------------------------
def dns_resolves(host: str) -> bool:
    """Return True if the hostname resolves (IPv4 or IPv6)."""
    try:
        socket.getaddrinfo(host, None)
        return True
    except OSError:
        return False

def make_urls(host: str, scheme_opt: str) -> List[str]:
    """Build the URL(s) to probe for a given host."""
    if scheme_opt == "both":
        return [f"http://{host}", f"https://{host}"]
    return [f"{scheme_opt}://{host}"]

def request_once(session: requests.Session,
                 url: str,
                 timeout: float,
                 head_first: bool,
                 verify_tls: bool) -> Tuple[Optional[int], Optional[str]]:
    """
    Perform a single HTTP probe.
    Returns: (status_code or None, final_url_or_reason)
    - On success: (status_code, final_url_after_redirects)
    - On timeout/conn/other error: (None, "timeout"/"conn_error"/"error:<type>")
    """
    try:
        if head_first:
            r = session.head(url, timeout=timeout, allow_redirects=True, verify=verify_tls)
            if r.status_code in (405,):  # Method Not Allowed -> fallback to GET
                r = session.get(url, timeout=timeout, allow_redirects=True, verify=verify_tls)
        else:
            r = session.get(url, timeout=timeout, allow_redirects=True, verify=verify_tls)
        return r.status_code, r.url
    except requests.Timeout:
        return None, "timeout"
    except requests.ConnectionError:
        return None, "conn_error"
    except requests.RequestException as e:
        return None, f"error:{e.__class__.__name__}"

# --- Worker --------------------------------------------------------------------
def worker(label: str,
           domain: str,
           opts,
           session: requests.Session,
           ok_codes: set,
           counts: dict) -> Optional[Tuple[str, int, str]]:
    """
    Worker for a single subdomain label.
    1) Optionally resolves DNS first to skip obvious NXDOMAIN.
    2) Probes the requested scheme(s).
    3) Returns first positive result (label.domain, status, final_url) or None.
    """
    sub = f"{label}.{domain}"

    # DNS-first filter to reduce unnecessary HTTP requests
    if opts.dns_first:
        if not dns_resolves(sub):
            if not opts.quiet_nxdomain and not opts.silent:
                log(f"[-] NXDOMAIN: {sub}", Fore.RED)
            counts["nxdomain"] += 1
            return None

    # Probe HTTP/HTTPS as requested
    for url in make_urls(sub, opts.scheme):
        sc, fin = request_once(session, url, opts.timeout, opts.head, opts.verify)
        counts["probed"] += 1

        if sc is None:
            if not opts.silent:
                if fin == "timeout":
                    log(f"[!] Timeout: {url}", Fore.YELLOW)
                    counts["timeout"] += 1
                else:
                    log(f"[-] Failed: {url} ({fin})", Fore.RED)
                    counts["errors"] += 1
            continue

        if sc in ok_codes:
            log(f"[+] Found: {url} (Status: {sc}) -> {fin}", Fore.GREEN)
            counts["found"] += 1
            return (sub, sc, fin)
        else:
            if not opts.silent:
                log(f"[.] {url} (Status: {sc})", Fore.CYAN)

    return None

# --- Output --------------------------------------------------------------------
def write_output(path: str, results: List[Tuple[str, int, str]]) -> None:
    """Write results to TXT, CSV, or JSON based on the file extension."""
    if not path:
        return
    p = path.lower()
    if p.endswith(".json"):
        data = [{"subdomain": s, "status": c, "final_url": u} for s, c, u in results]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    elif p.endswith(".csv"):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["subdomain", "status", "final_url"])
            for s, c, u in results:
                w.writerow([s, c, u])
    else:
        # Plain text
        with open(path, "w", encoding="utf-8") as f:
            for s, c, u in results:
                f.write(f"{s} {c} {u}\n")

# --- CLI -----------------------------------------------------------------------
def parse_args():
    parser = argparse.ArgumentParser(
        description="Fast subdomain brute-forcer with DNS-first, HTTP/HTTPS probing, concurrency, and flexible output."
    )
    parser.add_argument("domain", help="Target root domain (e.g., example.com)")
    parser.add_argument("wordlist", help="Path to wordlist file (one label per line)")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT,
                        help="Per-request timeout in seconds (default: %(default)s)")
    parser.add_argument("--concurrency", type=int, default=20,
                        help="Number of concurrent workers (default: %(default)s)")
    parser.add_argument("--scheme", choices=["http", "https", "both"], default="http",
                        help="Scheme(s) to probe (default: %(default)s)")
    parser.add_argument("--output",
                        help="Output file; format inferred from extension (.txt, .csv, .json)")
    parser.add_argument("--status-include", default="200,201,202,204,301,302,303,307,308",
                        help="Comma-separated HTTP status codes to consider as 'found' (default: 2xx + 3xx)")
    parser.add_argument("--head", action="store_true",
                        help="Use HEAD first; fallback to GET if 405")
    parser.add_argument("--no-dns-first", dest="dns_first", action="store_false",
                        help="Disable DNS resolution step before HTTP probing")
    parser.add_argument("--verify", action="store_true",
                        help="Verify TLS certificates for HTTPS (default: off)")
    parser.add_argument("--silent", action="store_true",
                        help="Reduce logging to only positives and summary")
    parser.add_argument("--quiet-nxdomain", action="store_true",
                        help="Do not print NXDOMAIN lines (useful with large wordlists)")
    parser.set_defaults(dns_first=True)
    return parser.parse_args()

# --- Main ----------------------------------------------------------------------
def main():
    opts = parse_args()
    opts.domain = normalize_domain(opts.domain)

    ok_codes = {int(x) for x in opts.status_include.split(",") if x.strip().isdigit()}
    words = read_wordlist(opts.wordlist)
    if not words:
        raise SystemExit("Wordlist is empty after cleaning/validation.")

    log(f"[*] Target: {opts.domain}", Fore.CYAN)
    log(f"[*] Candidates: {len(words)} | Concurrency: {opts.concurrency} | Scheme: {opts.scheme} | DNS-first: {opts.dns_first}", Fore.CYAN)

    # Single session to reuse connections
    session = requests.Session()
    session.headers.update({"User-Agent": "subdomain-bruteforce/2.0"})

    results: List[Tuple[str, int, str]] = []
    counts = {"probed": 0, "found": 0, "nxdomain": 0, "timeout": 0, "errors": 0}

    with concurrent.futures.ThreadPoolExecutor(max_workers=opts.concurrency) as exe:
        futures = [exe.submit(worker, w, opts.domain, opts, session, ok_codes, counts) for w in words]
        for fut in concurrent.futures.as_completed(futures):
            res = fut.result()
            if res:
                results.append(res)

    # De-duplicate by subdomain
    uniq = {}
    for s, c, u in results:
        if s not in uniq:
            uniq[s] = (c, u)
    results = [(s, c, u) for s, (c, u) in uniq.items()]

    # Summary
    log("")
    log(f"[+] Done. Found {len(results)} unique subdomain(s).", Fore.CYAN)
    log(f"    Probed: {counts['probed']} | NXDOMAIN: {counts['nxdomain']} | Timeout: {counts['timeout']} | Errors: {counts['errors']}", Fore.CYAN)
    if not opts.silent and results:
        for s, c, u in results:
            log(f" - {s} ({c}) -> {u}", Fore.GREEN)

    # Optional output file
    if opts.output:
        try:
            write_output(opts.output, results)
            log(f"[+] Results written to: {opts.output}", Fore.CYAN)
        except Exception as e:
            log(f"[!] Failed to write output: {e}", Fore.RED)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("\n[!] Interrupted by user.", Fore.YELLOW)
        sys.exit(130)
