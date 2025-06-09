import requests
import sys
from colorama import Fore, Style, init

# Initialize colorama
init(autoreset=True)

def get_subdomains(domain, wordlist_file):
    with open(wordlist_file, 'r') as f:
        words = f.read().splitlines()

    print(Fore.CYAN + f"[*] Starting subdomain brute-force on {domain}...")
    found = []

    for word in words:
        subdomain = f"{word}.{domain}"
        url = f"http://{subdomain}"
        try:
            response = requests.get(url, timeout=3)
            print(Fore.GREEN + f"[+] Found: {subdomain} (Status: {response.status_code})")
            found.append(subdomain)
        except requests.ConnectionError:
            print(Fore.RED + f"[-] Failed: {subdomain}")
        except requests.Timeout:
            print(Fore.YELLOW + f"[!] Timeout: {subdomain}")

    print(Fore.CYAN + "\n[+] Brute-force complete. Found subdomains:")
    for sub in found:
        print(Fore.GREEN + f" - {sub}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(Fore.YELLOW + "Usage: python subdomain_bruteforcer_colored.py <domain> <wordlist>")
        sys.exit(1)

    target_domain = sys.argv[1]
    wordlist_path = sys.argv[2]

    get_subdomains(target_domain, wordlist_path)
