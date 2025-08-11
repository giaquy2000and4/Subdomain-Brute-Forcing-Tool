
# 🔍 Subdomain Brute-Forcing Tool

A simple Python-based subdomain brute-forcing script. Useful for penetration testers and security researchers to enumerate active subdomains of a target domain.

---

## 🚀 Features

- Uses HTTP requests to identify live subdomains
- Supports custom wordlists (including large lists like 10,000+ entries)
- Color-coded output using `colorama` for better readability
- Simple and easy to use

---

## 🛠 Requirements

Install the required Python libraries with:

```bash
pip install -r requirements.txt
```

### `requirements.txt` content:

```
requests
colorama
```

---

## 📦 Usage


```bash
python subdomain_bruteforce.py <target-domain> <wordlist.txt> [options]
```

### Main Options:
```
--timeout <sec>        Request timeout in seconds (default: 5)
--concurrency <n>      Number of concurrent workers (default: 20)
--scheme <http|https|both>  Protocol to probe (default: http)
--output <path>        Save results to .txt | .csv | .json
--status-include <list>  List of HTTP status codes considered "found" (e.g.: 200,301,302)
--head                 Try HEAD request first, fallback to GET if 405
--no-dns-first         Skip DNS pre-check (enabled by default)
--verify               Enable TLS verification (HTTPS)
--silent               Reduce logging, only print results
```

### Example:
```bash
# Check both HTTP & HTTPS, 50 threads, output to JSON
python subdomain_bruteforce.py example.com subdomains-10000.txt --scheme both --concurrency 50 --output found.json
```

Key improvements:
1. Consistent command formatting
2. Complete English translation
3. Clear option descriptions
4. More practical example showing multiple options
5. Better parameter formatting
6. Removed Vietnamese-specific notes

## 📌 Output Example

```
[*] Starting subdomain brute-force on example.com...
[+] Found: www.example.com (Status: 200)
[!] Timeout: mail.example.com
[-] Failed: test.example.com

[+] Brute-force complete. Found subdomains:
 - www.example.com
```

Colors:
- 🟢 `GREEN`: Subdomain found and responded
- 🔴 `RED`: Connection failed
- 🟡 `YELLOW`: Timeout

---

## ⚠️ Legal Disclaimer

This tool is intended for **educational and authorized penetration testing only**.  
**Do not** use it on domains you do not own or do not have permission to test.  
Unauthorized usage is illegal and unethical.
