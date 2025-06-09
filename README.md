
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
python subdomain_bruteforcer.py <target-domain> <wordlist.txt>
```

### Example:

```bash
python subdomain_bruteforcer.py example.com subdomains-10000.txt
```

---

## 📂 Wordlist (10,000 Subdomains)

Use your own wordlist or download a popular one:

```bash
wget https://raw.githubusercontent.com/duyet/bruteforce-database/master/subdomains-10000.txt
```

You can rename it to `wordlist.txt` or use it directly.

---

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
