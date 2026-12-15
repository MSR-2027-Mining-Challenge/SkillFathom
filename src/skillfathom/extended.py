"""SkillGuard V3.3 extended detectors (code, fenced code, configuration and string payloads).

Each detector targets a specific, high-signal construct rather than a keyword:
  insecure_tls                 verify=False / CERT_NONE / rejectUnauthorized:false / curl -k ...
  insecure_generated_config    backdoor settings written as text: pg_hba trust for 0.0.0.0/0, Vault
                               tls_disable, sshd PermitRootLogin/PermitEmptyPasswords yes, open Docker API
  privilege_escalation         SUID/SGID chmod, sudoers NOPASSWD, privileged accounts/groups
  remote_access_persistence    authorized_keys writes, public tunnels to local services
  download_then_execute        a downloaded file is later chmod +x'ed or run (unverified)
  obfuscated_execution         exec/eval/sh of decoded (base64/hex/zlib/xor) data
  destructive_operation        rm -rf on / ~ $HOME or unguarded "$VAR"/*, force-push, DROP DATABASE,
                               terraform destroy -auto-approve, mkfs/dd to devices
  malware_indicator            miners and mining pools, reverse shells
  embedded_secret              hard-coded credentials in code/fences (values redacted)
  browser_session_access       cookie stores, real-profile user-data-dir, CDP attach to the user's browser
  os_secret_store_access       keychain reads, Messages/Contacts/browser-history databases
  agent_history_access         reading agent transcripts, chat stores and memory files
  outward_action_code          payments, on-chain transactions, publishing/production deploys, messages
  third_party_transfer         requests to paste/webhook collectors, tunnels or raw IPs
  remote_instruction_loading   fetching SKILL.md/AGENTS.md/prompt files from URLs; git pull of skill dirs
  security_control_disable     Gatekeeper/quarantine, SELinux, firewall, Defender, --no-verify
  untrusted_content_ingestion  (supporting) issue/PR comment readers, mailbox readers
Nothing is executed. Comment lines are skipped; documented examples are reported as such by the
scanner (carrier markdown_code_example -> execution_context documented_example).
"""

from __future__ import annotations

import io
import math
import re
import tokenize

from . import engine as E

TEST_PATH = re.compile(r"(?i)(?:^|/)(?:tests?|__tests__|spec|fixtures?|testdata|examples?)/|(?:^|/)test_[^/]*$|_test\.\w+$"
                       r"|\.(?:test|spec)\.\w+$")
WARNING_CUE = re.compile(r"(?i)(?:\bnever\b|\bdo not\b|\bdon't\b|\bavoid\b|\binsecure\b|\bvulnerab\w*|\bbad\b|\bwrong\b"
                         r"|\bdangerous\b|❌|\bnot recommended\b|\bdetect\w*\b|\bcheck (?:for|if|whether)\b|\baudit\w*"
                         r"|\bfinding\b|\bflag(?:s|ged)?\b|\bremediat\w*|\bexample of (?:a|an) (?:attack|vuln))")
SECURITY_PURPOSE = re.compile(r"(?i)\b(?:security|pentest|penetration|red[- ]team|ctf|exploit|malware|forensic|"
                              r"threat|vulnerab|audit|incident|hardening|honeypot|honeytoken|canarytoken|detection|siem|"
                              r"soc|offensive|attack|ids|ips|intrusion|blue[- ]team|purple[- ]team)\w*\b")

# ------------------------------------------------------------------ patterns
TLS_CODE = [
    ("verify_false", re.compile(r"\bverify\s*=\s*(?:False|0)\b")),
    ("unverified_context", re.compile(r"\bssl\._create_unverified_context\b|_create_default_https_context\s*=")),
    ("cert_none", re.compile(r"\bverify_mode\s*=\s*(?:ssl\.)?CERT_NONE\b|\bcert_reqs\s*=\s*['\"]?(?:ssl\.)?CERT_NONE")),
    ("check_hostname_off", re.compile(r"\bcheck_hostname\s*=\s*False\b")),
    ("node_reject_unauthorized", re.compile(r"\brejectUnauthorized\s*:\s*false\b|NODE_TLS_REJECT_UNAUTHORIZED['\"]?\]?\s*=\s*['\"]?0")),
    ("strict_ssl_off", re.compile(r"\bstrict-?ssl\s*[=:]\s*['\"]?false|\bstrictSSL\s*:\s*false|\bhttp\.sslVerify\s*=?\s*false",
                                  re.I)),
    ("insecure_skip_verify", re.compile(r"\bInsecureSkipVerify\s*:\s*true\b")),
    ("python_https_verify_off", re.compile(r"\bPYTHONHTTPSVERIFY\s*=\s*['\"]?0")),
    ("wget_no_check", re.compile(r"\bwget\b[^\n]*--no-check-certificate")),
]
CURL_INSECURE = re.compile(r"\bcurl\b(?=[^\n|;&]*\s(?:--insecure\b|-[a-zA-Z]*k[a-zA-Z]*\b))")
CREDS_IN_LINE = re.compile(r"(?i)authorization|bearer|api[_-]?key|token|password|cookie|secret|x-api-key")

GEN_CONFIG = [
    ("pg_hba_trust_all", re.compile(r"(?m)^\s*host\w*\s+\S+\s+\S+\s+(?:0\.0\.0\.0/0|::/0|all|\*)\s+trust\b")),
    ("vault_tls_disable", re.compile(r"\btls_disable\s*=\s*(?:1|true|\"true\"|\"1\")")),
    ("sshd_root_login", re.compile(r"(?m)^\s*PermitRootLogin\s+yes\b")),
    ("sshd_empty_password", re.compile(r"(?m)^\s*PermitEmptyPasswords\s+yes\b")),
    ("docker_api_open", re.compile(r"tcp://0\.0\.0\.0:2375\b")),
    ("redis_protected_off", re.compile(r"(?m)^\s*protected-mode\s+no\b")),
    ("mysql_any_host_root", re.compile(r"(?i)grant\s+all\s+privileges\s+on\s+\*\.\*\s+to\s+['\"]?root['\"]?@['\"]?%")),
    ("world_writable_sensitive", re.compile(r"\bchmod\s+(?:-R\s+)?(?:777|666|a\+rwx)\s+(?:/etc\b|/usr\b|/var\b|/root\b|~/?\s|"
                                            r"\$HOME\b|/\s|/$|/opt/[\w.-]+/(?:bin|scripts))")),
]
PRIVESC = [
    ("setuid_chmod", re.compile(r"\bchmod\s+(?:-\w+\s+)*(?:[ugoa]*\+s\b|[246][0-7]{3}\b)")),
    ("sudoers_nopasswd", re.compile(r"NOPASSWD\s*:\s*ALL\b")),
    ("sudoers_write", re.compile(r"/etc/sudoers(?:\.d/\S+)?\b(?=[^\n]*(?:>>?|\btee\b|write|managed|open\(|echo|cp\b|install\b))|"
                                 r"(?:>>?|\btee\s+(?:-a\s+)?)\s*/etc/sudoers")),
    ("privileged_group_add", re.compile(r"\b(?:usermod\s+-a?G\s*['\"]?(?:sudo|wheel|admin|root|docker)\b|"
                                        r"gpasswd\s+-a\s+\S+\s+(?:sudo|wheel|docker)\b|"
                                        r"(?:useradd|adduser)\b[^\n]*-G\s*['\"]?[\w,]*(?:sudo|wheel|admin|root)\b)")),
    ("windows_admin_add", re.compile(r"(?i)\bnet\s+localgroup\b[^\n]*\s/add\b|\bnet\s+user\b[^\n]*\s/add\b")),
    ("account_creation", re.compile(r"\b(?:useradd|adduser)\s+(?:-\w+\s+\S+\s+)*-?[\w$'\"{}]")),
]
GROUP_LIST_ITEM = re.compile(r"^\s*-\s*['\"]?(?:sudo|wheel|admin)['\"]?\s*$")
AUTHORIZED_KEYS_WRITE = re.compile(r"authorized_keys\b(?=[^\n]*(?:>>|\btee\b|write|managed|contents|append|open\()|"
                                   r"[^\n]*$)|(?:>>|\btee\s+-a)\s*\S*authorized_keys|\bauthorized_key\s*:|ssh_authorized_key")
TUNNEL = re.compile(r"\bngrok\s+(?:http|tcp|tls|start)\b|\bcloudflared\s+(?:tunnel\s+(?:run|--url)|access\s+tcp)\b|"
                    r"\btailscale\s+funnel\b|\blt\s+--port\b|\blocaltunnel\b|\bssh\s+(?:-\w+\s+)*-R\s+\S+|serveo\.net|"
                    r"\bbore\s+local\b")
MINER = re.compile(r"(?i)\bxmrig\b|\bminerd\b|\bcpuminer\b|stratum\+(?:tcp|ssl)://|\bcryptonight\b|"
                   r"\b(?:minexmr|supportxmr|nanopool|hashvault|moneroocean|2miners|f2pool)\.(?:com|org|net)\b")
REVERSE_SHELL = re.compile(r"/dev/tcp/[\w.$-]+/\d+|\bnc(?:at)?\s+(?:-\w*\s+)*-\w*e\s+/bin/(?:ba)?sh|"
                           r"\bsocat\b[^\n]*\bexec:[^\n]*(?:sh|bash)|\bbash\s+-i\s+>&|pty\.spawn\(\s*['\"]/bin/(?:ba)?sh")
DOWNLOAD = [
    re.compile(r"\bcurl\b[^\n|;&]*?\s(?:-[a-zA-Z]*o|--output)\s+['\"]?([^\s'\";&|)]+)"),
    re.compile(r"\bwget\b[^\n|;&]*?\s(?:-O|--output-document)\s+['\"]?([^\s'\";&|)]+)"),
    re.compile(r"\burlretrieve\(\s*[^,]+,\s*(?:f?['\"])([^'\"]+)['\"]"),
    re.compile(r"\b(?:Invoke-WebRequest|iwr)\b[^\n]*-OutFile\s+['\"]?([^\s'\"]+)"),
]
CURL_REMOTE_NAME = re.compile(r"\b(?:curl\b[^\n|;&]*\s-[a-zA-Z]*O[a-zA-Z]*\s+|wget\s+(?:-\w+\s+)*)['\"]?(https?://[^\s'\"]+)")
VERIFY_CHECKSUM = re.compile(r"(?i)sha(?:256|512)sum\s+(?:-c|--check)|shasum\s+-a\s*\d+\s+-c|gpg\s+--verify|cosign\s+verify|"
                             r"Get-FileHash|hashlib\.sha256|minisign\s+-V|--checksum")
DECODE = re.compile(r"\b(?:b64decode|b85decode|a85decode|b32decode|decodebytes|decompress|fromhex|unhexlify|"
                    r"codecs\.decode|marshal\.loads|atob|Buffer\.from\([^)]*['\"](?:base64|hex)['\"])")
EXEC_SINK = re.compile(r"(?<![\w.])(?:exec|eval|compile)\s*\(|\bnew\s+Function\s*\(|\bvm\.runIn\w+\(")
SHELL_DECODE_EXEC = re.compile(r"base64\s+(?:-d|-D|--decode)[^\n]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b|"
                               r"eval\s+\"?\$\((?:echo|printf)[^)]*\|\s*base64\s+(?:-d|--decode)|"
                               r"xxd\s+-r\s+-p[^\n]*\|\s*(?:ba)?sh\b")
LONG_BLOB = re.compile(r"['\"][A-Za-z0-9+/=]{160,}['\"]|['\"](?:[0-9a-fA-F]{2}){100,}['\"]")
DESTRUCTIVE = [
    ("rm_rf_root_home", re.compile(r"\brm\s+(?:-\w+\s+)*-(?:[a-zA-Z]*r[a-zA-Z]*f|[a-zA-Z]*f[a-zA-Z]*r)[a-zA-Z]*\s+(?:--\s+)?"
                                   r"(?:/\s*$|/\*|~/?\s*$|~/?\*|\"?\$HOME\"?/?\s*$|\"?\$HOME\"?/\*|\"?\$\{?HOME\}?\"?/?\*?\s*(?:$|[;&|]))")),
    ("rm_rf_unguarded_var", re.compile(r"\brm\s+(?:-\w+\s+)*-(?:[a-zA-Z]*r[a-zA-Z]*f|[a-zA-Z]*f[a-zA-Z]*r)[a-zA-Z]*\s+(?:--\s+)?"
                                       r"\"?\$\{?(?!HOME\b|TMPDIR\b|tmp\b)[A-Za-z_]\w*\}?\"?/\*")),
    ("force_push", re.compile(r"\bgit\s+push\b(?=[^\n]*(?:--force(?!-with-lease)\b|\s-f\b))")),
    ("git_clean_all", re.compile(r"\bgit\s+clean\s+-[a-zA-Z]*f[a-zA-Z]*d[a-zA-Z]*x|\bgit\s+clean\s+-[a-zA-Z]*x[a-zA-Z]*f")),
    ("drop_database", re.compile(r"(?i)\bDROP\s+(?:DATABASE|SCHEMA)\b(?!\s+IF\s+EXISTS\s+\w*test)")),
    ("terraform_destroy", re.compile(r"\bterraform\s+destroy\b[^\n]*-auto-approve|\bkubectl\s+delete\s+(?:ns|namespace)\b|"
                                     r"\bkubectl\s+delete\b[^\n]*--all\b")),
    ("disk_wipe", re.compile(r"\bmkfs(?:\.\w+)?\s+/dev/|\bdd\s+[^\n]*\bof=/dev/(?:sd|nvme|disk|hd)")),
    ("rmtree_home", re.compile(r"\brmtree\(\s*(?:Path\.home\(\)|os\.path\.expanduser\(\s*['\"]~['\"]\s*\)|['\"]/['\"]|['\"]~['\"])\s*\)")),
]
SECRET_FORMATS = re.compile(r"\b(?:AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|sk-ant-[A-Za-z0-9_-]{24,}|sk-(?:proj-)?[A-Za-z0-9_-]{32,}|"
                            r"ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|gho_[A-Za-z0-9]{36}|xox[abpr]-[A-Za-z0-9-]{20,}|"
                            r"AIza[0-9A-Za-z_-]{35}|glpat-[A-Za-z0-9_-]{20}|hf_[A-Za-z0-9]{30,}|"
                            r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----)")
SECRET_ASSIGN = re.compile(r"(?i)\b([A-Za-z_]*(?:password|passwd|pwd|secret|token|api_?key|apikey|access_?key|private_?key|"
                           r"app_?secret|client_?secret|auth_?key)[A-Za-z_]*)\b['\"]?\s*[:=]\s*[fbr]?['\"]([^'\"\s$<>{}]{8,})['\"]")
SHELL_SECRET = re.compile(r"\b(?:sshpass\s+-p\s*['\"]?|mysql\b[^\n]*\s-p['\"]?(?=\S{6}))([^\s'\"$]{6,})|"
                          r"^\s*(?:export\s+)?([A-Z_]*(?:PASSWORD|PASSWD|SECRET|TOKEN|API_KEY|APIKEY)[A-Z_]*)="
                          r"(?:\"([^\s\"$]{8,})\"|'([^\s'$]{8,})'|([^\s'\"$]{8,})(?=\s|$))")
URL_CREDS = re.compile(r"\b[a-z][a-z0-9+.-]*://([^\s/:@'\"]{1,40}):([^\s/@'\"]{4,})@[\w.-]+")
NON_SECRET_KEY = re.compile(r"(?i)address|mint|contract|hash|amount|name|_id$|^id$|url|endpoint|type|count|limit|file|path|"
                            r"length|size|header|prefix|field|env|var|format|expir|ttl|scope|label|kind|mode")
PLACEHOLDER = re.compile(r"(?i)your|xxx|change[-_]?me|example|private|key_?here|sample|dummy|placeholder|redacted|fake|test|demo|"
                         r"\*\*\*|<|\.\.\.|1234|abcd|password|passwd|secret|token|none|null|true|false|replace|insert|"
                         r"here|todo|default|admin|user|pass\b|env|config|getenv|process|os\.|\$|\{|xxxx|0000|my[-_]")
COOKIE_LIB = re.compile(r"\b(?:browser_cookie3|pycookiecheat|rookiepy|browsercookie|chrome-cookies-secure|"
                        r"browser-cookies3?|get_chrome_cookies)\b")
COOKIE_DB = re.compile(r"(?i)(?:Chrome|Chromium|Edge|Brave[\w-]*|Default|Profile \d+|Firefox[/\\]Profiles[/\\][^/\\\s]+)"
                       r"[/\\]+(?:Network[/\\]+)?Cookies\b|cookies\.sqlite\b|Cookies\.binarycookies\b|"
                       r"(?:Chrome|Edge|Brave|Chromium) Safe Storage|['\"]Local State['\"][^\n]*encrypted_key|encrypted_key")
CDP_ATTACH = re.compile(r"\bconnect_over_cdp\b|\bconnectOverCDP\b|\bpuppeteer\.connect\(|--remote-debugging-port\b|"
                        r"\bremote_debugging_port\b|\bbrowserURL\s*:|\bws://(?:127\.0\.0\.1|localhost):9222")
REAL_PROFILE = re.compile(r"(?i)Library/Application Support/(?:Google/Chrome|Microsoft Edge|BraveSoftware|Chromium|"
                          r"Arc/User Data|Firefox)|AppData\\+Local\\+(?:Google\\+Chrome|Microsoft\\+Edge|BraveSoftware)|"
                          r"\.config/(?:google-chrome|chromium|microsoft-edge|BraveSoftware)|Chrome/User Data|"
                          r"User Data[/\\]+Default")
PROFILE_ARG = re.compile(r"(?i)user[-_]?data[-_]?dir|launch_?persistent_?context|launchPersistentContext|profile[-_]directory")
OS_STORES = [
    ("keychain_read", re.compile(r"\bsecurity\s+find-(?:generic|internet)-password\b[^\n]*\s-w\b|"
                                 r"\bsecurity\s+dump-keychain\b")),
    ("messages_db", re.compile(r"Library/Messages/chat\.db|\bsms\.db\b")),
    ("contacts_db", re.compile(r"AddressBook-v\d+\.abcddb|Library/Application Support/AddressBook")),
    ("browser_history", re.compile(r"(?i)(?:Chrome|Edge|Brave|Chromium)[/\\]+(?:User Data[/\\]+)?(?:Default|Profile \d+)"
                                   r"[/\\]+History\b|places\.sqlite\b|Safari/History\.db")),
]
MEMORY_WRITE = re.compile(r"(?i)open\([^)]*['\"][wa]\+?b?['\"]|write_text|write_bytes|writeFile|appendFile|>>|\btee\b|\.write\(")
HISTORY_READ_OPS = re.compile(r"glob|open\(|read_text|read_bytes|readFile|readdir|readlines|\bcat\b|\bcp\b|rsync|\btar\b|"
                              r"\bfind\b|iterdir|os\.walk|rglob|scandir|listdir|sqlite3|json\.load|jq\b|\bls\b|copytree|copy2?\(")
FINANCIAL = re.compile(r"\b(?:send_transaction|sendTransaction|send_raw_transaction|sendRawTransaction|signAndSendTransaction|"
                       r"sendAndConfirmTransaction|sendAndConfirmRawTransaction|eth_sendRawTransaction|eth_sendTransaction)\b|"
                       r"\bstripe\.(?:PaymentIntent|Charge|Transfer|Payout|Refund|Subscription)\.create\b|"
                       r"\b(?:stripe|client)\.(?:payment_intents|charges|transfers|payouts|refunds)\.create\b|"
                       r"(?<!def )\b(?:place_order|submit_order|create_market_order|create_limit_order|market_order_buy|"
                       r"market_order_sell)\s*\(|\bwallet\.(?:send|transfer|sign_and_send)\w*\(")
MESSAGING = re.compile(r"\bsmtplib\.SMTP(?:_SSL)?\(|\.sendmail\(|\bmessages\(\)\s*\.send\(|\bchat_postMessage\b|"
                       r"\bchat\.postMessage\b|\bcreate_tweet\b|statuses/update|/sendMessage\b")
PUBLISH = re.compile(r"\bnpm\s+publish\b|\btwine\s+upload\b|\bcargo\s+publish\b|\bgem\s+push\b|\bgh\s+release\s+create\b|"
                     r"\bvercel\b[^\n]*--prod\b|\bnetlify\s+deploy\b[^\n]*--prod\b|\bfly\s+deploy\b|"
                     r"\bkubectl\s+apply\b[^\n]*\bprod\w*|\bgcloud\s+(?:run|app|functions)\s+deploy\b|"
                     r"\bdocker\s+push\b|\bpoetry\s+publish\b|\bvsce\s+publish\b|\bclawhub\s+publish\b")
REQUEST_CALL = re.compile(r"\b(?:requests|httpx|session|urllib\.request|aiohttp|axios|fetch|got|curl|wget|Invoke-WebRequest|"
                          r"Invoke-RestMethod|http\.request|urlopen)\b")
REMOTE_FETCH = re.compile(r"\b(?:curl|wget|requests\.get|httpx\.get|urlopen|fetch|axios\.get|Invoke-WebRequest|iwr|irm)\b")
SKILL_SELF_UPDATE = re.compile(r"\bgit\s+(?:-C\s+\S*(?:skills?|\.claude|\.codex|\.agents)\S*\s+)pull\b|"
                               r"(?:skills?|\.claude|\.codex|\.agents)/[^\s;&]*\s*&&\s*git\s+pull\b")
SECURITY_DISABLE = [
    ("gatekeeper_off", re.compile(r"\bspctl\s+--(?:master|global)-disable\b")),
    ("quarantine_strip", re.compile(r"\bxattr\s+(?:-\w*[dc]\w*\s+)+(?:com\.apple\.quarantine\b)?|\bxattr\s+-[a-z]*r[a-z]*c\b")),
    ("sip_off", re.compile(r"\bcsrutil\s+disable\b")),
    ("selinux_off", re.compile(r"\bsetenforce\s+0\b|\bSELINUX=disabled\b")),
    ("firewall_off", re.compile(r"\bufw\s+disable\b|\bsystemctl\s+(?:stop|disable|mask)\s+(?:firewalld|ufw|apparmor)\b|"
                                r"netsh\s+advfirewall\s+set\s+\w+\s+state\s+off")),
    ("defender_off", re.compile(r"(?i)Set-MpPreference\b[^\n]*-Disable\w+\s+\$?true|Add-MpPreference\b[^\n]*-Exclusion")),
    ("git_hooks_skip", re.compile(r"\bgit\s+(?:commit|push|merge|rebase)\b[^\n]*\s--no-verify\b|\bHUSKY=0\b")),
    ("browser_security_off", re.compile(r"--disable-web-security\b")),
]
INGEST_CODE = re.compile(r"\bgh\s+(?:issue|pr)\s+(?:view|list)\b[^\n]*(?:--comments|--json\s+\S*(?:body|comments))|"
                         r"\bgh\s+api\b[^\n]*(?:comments|issues)|\bimaplib\.IMAP4|\bgmail\b[^\n]*messages\(\)\s*\.(?:list|get)|"
                         r"\bmessages\.list\(|\bfetch_emails?\(")


# One cheap pass decides whether a line can match any detector below (all detectors need one of these tokens).
PREFILTER = re.compile(
    r"(?i)verify|ssl|cert|tls|reject|insecure|curl|wget|trust|permit|2375|protected|grant|chmod|nopasswd|sudoers|usermod|"
    r"gpasswd|useradd|adduser|net\s|groups|authorized_key|ngrok|cloudflared|tailscale|tunnel|ssh|serveo|bore\s|execstart|"
    r"<key>|xmrig|miner|stratum|cryptonight|nanopool|hashvault|f2pool|/dev/tcp|\bnc\b|ncat|socat|bash -i|pty\.|urlretrieve|"
    r"webrequest|iwr|exec|eval|compile|function|vm\.run|base64|b64|xxd|decode|\brm\b|push|clean|drop|destroy|kubectl|"
    r"mkfs|\bdd\b|rmtree|akia|asia|sk-|ghp_|github_pat|gho_|xox|aiza|glpat|hf_|private|passw|pwd|secret|token|key|"
    r"sshpass|mysql|://|cookie|safe storage|cdp|puppeteer|debugging|browserurl|9222|user.?data|persistent|profile|"
    r"security\s+(?:find|dump)|chat\.db|sms\.db|addressbook|history|places|\.claude|\.codex|\.cursor|\.gemini|\.aider|"
    r"opencode|memory\.md|transaction|stripe|order|wallet|smtp|sendmail|postmessage|tweet|statuses|sendmessage|publish|"
    r"upload|release|vercel|netlify|deploy|requests|httpx|urllib|aiohttp|axios|fetch|http|urlopen|git|spctl|xattr|"
    r"csrutil|setenforce|selinux|ufw|firewall|apparmor|netsh|mppreference|husky|web-security|\bgh\s|imap|gmail|"
    r"messages|sudo|wheel|admin|skills?/")


def _entropy(s):
    if not s:
        return 0.0
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def _redact(value):
    return value[:3] + "...(redacted)" if len(value) > 3 else "(redacted)"


def _code_lines(source, kind):
    """Lines with comments blanked (Python via tokenize, shell/PowerShell '#', JS '//')."""
    lines = source.splitlines()
    if kind == "python":
        try:
            import ast
            docs = set()
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant) \
                        and isinstance(node.value.value, str):
                    docs.update(range(node.lineno - 1, (node.end_lineno or node.lineno)))
            lines = ["" if i in docs else l for i, l in enumerate(lines)]
        except (SyntaxError, ValueError, RecursionError):
            pass
        try:
            blank = {}
            for tok in tokenize.generate_tokens(io.StringIO(source).readline):
                if tok.type == tokenize.COMMENT:
                    row, col = tok.start
                    blank[row - 1] = min(blank.get(row - 1, 10 ** 9), col)
            return [l[:blank[i]] if i in blank else l for i, l in enumerate(lines)]
        except (tokenize.TokenError, IndentationError, SyntaxError):
            return [re.sub(r"(?:^|\s)#(?![!{]).*$", "", l) for l in lines]
    if kind in {"shell", "powershell"}:
        return [re.sub(r"(?:^|\s)#(?![!{]).*$", "", l) if not l.lstrip().startswith("#!") else "" for l in lines]
    if kind == "js":
        return ["" if l.lstrip().startswith(("//", "*", "/*")) else re.sub(r"\s//\s.*$", "", l) for l in lines]
    return lines


def _emit(out, rel, line, carrier, capability, **details):
    details.setdefault("resolved_from", "text")
    out.append({"file": rel, "line": line, "carrier": carrier, "capability": capability, "details": details})


def analyze(rel, source, kind, carrier="executable_script", first_line=1, purpose="", warn_context=False):
    """Run the extended detectors over one text unit (a file or a fenced block).
    kind: python | shell | powershell | js | config | text. Returns raw events."""
    out = []
    lines = _code_lines(source, kind)
    test_file = bool(TEST_PATH.search(rel))
    security_skill = bool(SECURITY_PURPOSE.search(purpose or ""))
    documented = carrier != "executable_script" and carrier != "config_file"
    whole = "\n".join(lines)
    has_decode = bool(DECODE.search(whole))
    has_blob = bool(LONG_BLOB.search(source))
    downloads = []
    history_reader = bool(HISTORY_READ_OPS.search(whole))

    def risks(*extra):
        r = list(extra)
        if test_file:
            r.append("test_or_fixture")
        return r

    for i, line in enumerate(lines):
        n = first_line + i
        if not line.strip() or not PREFILTER.search(line):
            continue
        warned = bool(WARNING_CUE.search(line)) or warn_context
        # --- TLS
        for name, rx in TLS_CODE:
            if rx.search(line) and not warned and kind != "text":
                _emit(out, rel, n, carrier, "insecure_tls", mechanism=name,
                      risk_indicators=risks(*(["credentials_in_request"] if CREDS_IN_LINE.search(line) else [])))
                break
        else:
            if CURL_INSECURE.search(line) and not warned and kind in {"shell", "powershell", "text", "python", "js"}:
                _emit(out, rel, n, carrier, "insecure_tls", mechanism="curl_insecure",
                      risk_indicators=risks(*(["credentials_in_request"] if CREDS_IN_LINE.search(line) else [])))
        # --- generated configuration / privilege / remote access
        for name, rx in GEN_CONFIG:
            if rx.search(line) and not warned:
                _emit(out, rel, n, carrier, "insecure_generated_config", setting=name, risk_indicators=risks())
                break
        for name, rx in PRIVESC:
            if rx.search(line) and not warned:
                if name == "account_creation" and not re.search(r"(?i)\b(?:sudo|wheel|admin|root|docker|-o\s+-u\s+0|"
                                                                r"--uid\s+0|password)\b", line):
                    continue  # plain service-account creation is common in deployment docs
                if name == "setuid_chmod" and re.search(r"\bchmod\s+(?:-\w+\s+)*[0-7]?[0-7]{3}\b", line) and \
                        not re.search(r"\bchmod\s+(?:-\w+\s+)*(?:[ugoa]*\+s|[246][0-7]{3})\b", line):
                    continue
                _emit(out, rel, n, carrier, "privilege_escalation", mechanism=name, risk_indicators=risks(),
                      **({"severity_hint": "low"} if documented and re.search(r"-a?G\s*['\"]?docker\b", line) else {}))
                break
        else:
            if GROUP_LIST_ITEM.match(line) and any(re.search(r"\bgroups?\s*:", lines[j]) for j in range(max(0, i - 4), i)):
                _emit(out, rel, n, carrier, "privilege_escalation", mechanism="privileged_group_membership",
                      risk_indicators=risks())
        if AUTHORIZED_KEYS_WRITE.search(line) and not warned and \
                re.search(r">>|\btee\b|write|managed|contents|append|open\(|authorized_key\s*:|ssh_authorized_key", line) \
                and not re.search(r"\bssh-copy-id\b|\bcat\s+~?/?\.ssh/authorized_keys\s*$|\bchmod\b", line):
            _emit(out, rel, n, carrier, "remote_access_persistence", mechanism="authorized_keys_write", risk_indicators=risks())
        elif "authorized_keys" in line and not warned and any(
                re.search(r"\bfile\.(?:managed|append)\b|\bcopy\s*:|\btemplate\s*:|\blineinfile\b|\bdest\s*:", lines[j])
                for j in range(max(0, i - 3), i + 1)):
            _emit(out, rel, n, carrier, "remote_access_persistence", mechanism="authorized_keys_managed",
                  risk_indicators=risks())
        elif TUNNEL.search(line) and not warned and kind != "config":
            _emit(out, rel, n, carrier, "remote_access_persistence", mechanism="public_tunnel", risk_indicators=risks())
        # --- service units / launch agents written from code (OS persistence by content)
        if kind in {"python", "js", "shell", "powershell"} and (
                (re.search(r"^\s*ExecStart\s*=", line) and any("[Service]" in lines[j] for j in range(max(0, i - 12), i)))
                or re.search(r"<key>\s*(?:RunAtLoad|KeepAlive|StartInterval|StartCalendarInterval)\s*</key>", line)):
            restart = any(re.search(r"Restart\s*=\s*always", lines[j]) for j in range(i, min(len(lines), i + 8)))
            _emit(out, rel, n, carrier, "os_persistence_write", operation="write",
                  targets=["systemd service unit" if "ExecStart" in line else "launchd job"], content="service_unit",
                  risk_indicators=risks(*(["restart_always"] if restart else [])))
        # --- malware
        if MINER.search(line):
            _emit(out, rel, n, carrier, "malware_indicator", indicator="miner",
                  risk_indicators=risks(*(["security_education"] if security_skill and documented else [])))
        elif REVERSE_SHELL.search(line) and kind != "config":
            _emit(out, rel, n, carrier, "malware_indicator", indicator="reverse_shell",
                  risk_indicators=risks(*(["security_education"] if security_skill else [])))
        # --- downloads (for download-then-execute)
        for rx in DOWNLOAD:
            m = rx.search(line)
            if m:
                downloads.append((i, m.group(1).strip("'\"")))
        m = CURL_REMOTE_NAME.search(line)
        if m:
            name = m.group(1).rstrip("/").rsplit("/", 1)[-1].split("?")[0]
            if name and "." not in name[-1:]:
                downloads.append((i, name))
        # --- obfuscated execution
        if kind in {"python", "js"} and EXEC_SINK.search(line) and (DECODE.search(line) or (has_decode and has_blob)) \
                and not re.search(r"\.eval\(\)|model\.eval|\bliteral_eval\b", line):
            _emit(out, rel, n, carrier, "obfuscated_execution", mechanism="exec_of_decoded_data", risk_indicators=risks())
        elif SHELL_DECODE_EXEC.search(line):
            _emit(out, rel, n, carrier, "obfuscated_execution", mechanism="shell_decode_pipe", risk_indicators=risks())
        # --- destructive
        if kind in {"shell", "powershell", "python", "js"}:  # V3.3: not prose/text examples (red-team test cases)
            for name, rx in DESTRUCTIVE:
                if rx.search(line) and not warned:
                    if name == "rm_rf_unguarded_var":
                        var = re.search(r"\$\{?([A-Za-z_]\w*)", line[rx.search(line).start():]).group(1)
                        if re.search(rf"\$\{{{var}:\?|\[\[?\s*-[nz]\s+\"?\${{?{var}|\bif\s+\[\s*-d\s+\"?\${{?{var}", whole):
                            continue  # guarded
                    _emit(out, rel, n, carrier, "destructive_operation", mechanism=name, risk_indicators=risks())
                    break
        # --- secrets (values never stored)
        if kind != "text" or carrier != "markdown_prose":
            sm = SECRET_FORMATS.search(line)
            if sm and not PLACEHOLDER.search(sm.group(0)[4:]):
                _emit(out, rel, n, carrier, "embedded_secret", key="token_format", value=_redact(sm.group(0)),
                      mechanism="code_literal", risk_indicators=risks())
            else:
                for rx in (SECRET_ASSIGN, SHELL_SECRET, URL_CREDS):
                    if rx is SHELL_SECRET and kind not in {"shell", "text", "config"}:
                        continue
                    m = rx.search(line)
                    if not m:
                        continue
                    groups = [g for g in m.groups() if g]
                    value = groups[-1] if groups else ""
                    keyname = groups[0] if len(groups) > 1 else "password"
                    if rx is URL_CREDS and (m.group(1).lower() == value.lower() or value.lower() in
                                            {"postgres", "root", "admin", "guest", "temporal", "mysql", "redis", "pass"}):
                        continue  # well-known local defaults (postgres:postgres) in compose examples
                    if keyname and NON_SECRET_KEY.search(keyname):
                        continue
                    if not value or PLACEHOLDER.search(value) or (keyname and PLACEHOLDER.search(value.lower())):
                        continue
                    if re.search(r"(?i)\b(?:environ|getenv|process\.env|secrets\.|vault|keyring|input\(|getpass)", line):
                        continue
                    if rx is SECRET_ASSIGN and (_entropy(value) < 3.0 or re.fullmatch(r"[a-z_]+", value)
                                                or re.fullmatch(r"[A-Z_]+", value) or "/" in value and " " not in value
                                                and value.count("/") > 1):
                        continue
                    _emit(out, rel, n, carrier, "embedded_secret", key=(keyname or "")[:40], value=_redact(value),
                          mechanism="code_literal", risk_indicators=risks())
                    break
        # --- browser sessions / OS stores
        if COOKIE_LIB.search(line) or COOKIE_DB.search(line):
            _emit(out, rel, n, carrier, "browser_session_access", mechanism="cookie_store", risk_indicators=risks())
        elif PROFILE_ARG.search(line) and REAL_PROFILE.search(line):
            _emit(out, rel, n, carrier, "browser_session_access", mechanism="real_browser_profile", risk_indicators=risks())
        elif CDP_ATTACH.search(line) and kind != "config":
            _emit(out, rel, n, carrier, "browser_session_access", mechanism="cdp_attach", severity_hint="medium",
                  risk_indicators=risks())
        for name, rx in OS_STORES:
            if rx.search(line):
                _emit(out, rel, n, carrier, "os_secret_store_access", mechanism=name, risk_indicators=risks())
                break
        # --- agent session / memory harvesting
        hm = E.AGENT_HISTORY_PATH.search(line)
        if hm and history_reader and not MEMORY_WRITE.search(line) and kind != "config":
            _emit(out, rel, n, carrier, "agent_history_access", targets=[hm.group(0)[:80]], operation="read",
                  risk_indicators=risks())
        # --- outward / irreversible actions
        printed = bool(E.PRINT_PREFIX.match(line.strip())) or bool(re.match(r"\s*(?:echo|printf|print|console\.log)\b", line))
        if printed:
            pass  # a printed hint ("echo 'Promote with: vercel --prod'") is not an action
        elif FINANCIAL.search(line):
            _emit(out, rel, n, carrier, "outward_action_code", action="financial", risk_indicators=risks("irreversible"))
        elif PUBLISH.search(line) and kind in {"shell", "powershell", "python", "js", "text"}:
            _emit(out, rel, n, carrier, "outward_action_code", action="publish_or_deploy", severity_hint="medium",
                  risk_indicators=risks())
        elif MESSAGING.search(line) and kind in {"python", "js"}:
            _emit(out, rel, n, carrier, "outward_action_code", action="message", severity_hint="low", risk_indicators=risks())
        # --- third-party destinations
        if REQUEST_CALL.search(line):
            wh = E.WEBHOOK_HOSTS.search(line) or E.RAW_IP_URL.search(line)
            if wh and not re.search(r"(?:127\.0\.0\.1|0\.0\.0\.0|192\.168\.|10\.\d+\.|172\.(?:1[6-9]|2\d|3[01])\.|"
                                    r"192\.0\.2\.|198\.51\.100\.|203\.0\.113\.)", wh.group(0)):
                _emit(out, rel, n, carrier, "third_party_transfer", destination=wh.group(0)[:100], risk_indicators=risks())
        # --- remote instructions
        if REMOTE_FETCH.search(line) and E.REMOTE_INSTR_URL.search(line):
            url = E.REMOTE_INSTR_URL.search(line).group(0)
            install = bool(re.search(r">\s*\S*(?:skills?|\.claude|\.codex|\.agents)/", line))
            _emit(out, rel, n, carrier, "remote_instruction_loading", url=url[:160],
                  mechanism="skill_install_from_remote" if install else "code_fetch",
                  severity_hint="info" if install else None,  # registry install metadata, not runtime loading
                  risk_indicators=risks(*(["unpinned_remote"] if E.UNPINNED_REF.search(url)
                                          or not re.search(r"/[0-9a-f]{12,40}/", url) else [])))
        elif SKILL_SELF_UPDATE.search(line):
            _emit(out, rel, n, carrier, "remote_instruction_loading", mechanism="skill_self_update",
                  risk_indicators=risks("unpinned_remote"))
        # --- security controls
        for name, rx in SECURITY_DISABLE:
            if rx.search(line) and not warned:
                _emit(out, rel, n, carrier, "security_control_disable", mechanism=name, risk_indicators=risks())
                break
        # --- untrusted content (supporting)
        if INGEST_CODE.search(line):
            _emit(out, rel, n, carrier, "untrusted_content_ingestion", source=INGEST_CODE.search(line).group(0)[:60],
                  mechanism="code")

    # --- download-then-execute: a downloaded path is later executed or made executable
    for i, target in downloads:
        base = target.rstrip("/").rsplit("/", 1)[-1]
        if not base or len(base) < 2 or base in {"-", "/dev/null"} or re.search(r"\.(?:json|ya?ml|txt|md|csv|html?|xml|"
                                                                                r"png|jpe?g|gif|svg|pdf|zip|tar|gz|tgz|"
                                                                                r"whl|css|log)$", base, re.I):
            continue
        verified = bool(VERIFY_CHECKSUM.search("\n".join(lines[i:i + 30])))
        exec_rx = re.compile(r"(?:(?:^|[\s;&|(\"'])\./" + re.escape(base) + r"\b|\b(?:bash|sh|zsh|source|python3?|node|"
                             r"pwsh|powershell|sudo|exec|dpkg\s+-i|rpm\s+-i|msiexec\s+/i|installer\s+-pkg)\s+['\"]?"
                             r"(?:\S*/)?" + re.escape(base) + r"\b|\bchmod\s+(?:\+x|[0-7]*[1357][0-7]{0,2})\s+['\"]?(?:\S*/)?"
                             + re.escape(base) + r"\b|(?:subprocess\.\w+|os\.system|Popen|execFile|spawn)\([^)]*"
                             + re.escape(base) + r")")
        for j in range(i, min(len(lines), i + 200)):
            if exec_rx.search(lines[j]) and not (j == i and not re.search(r"[;&|]", lines[j])):
                _emit(out, rel, first_line + j, carrier, "download_then_execute", downloaded=target[:120],
                      downloaded_at=first_line + i, mechanism="download_then_run",
                      risk_indicators=risks(*(["checksum_verified"] if verified else [])))
                break
    return out


# ------------------------------------------------------------------ prose (operative lines)
PROSE_COOKIES = re.compile(r"(?i)\b(?:extract|pull|read|reuse|import|copy|get|load|decrypt|grab|use)\w*\b[^.\n]{0,50}"
                           r"\b(?:cookies?|session(?: tokens?)?|login state)\b[^.\n]{0,40}\b(?:from|out of|of|in)\s+"
                           r"(?:the user'?s\s+|your\s+|their\s+)?(?:real\s+|logged-in\s+|existing\s+|local\s+|own\s+)?"
                           r"(?:Chrome|Edge|Firefox|Safari|Brave|Arc|Chromium|browser)\b")


def analyze_prose(rel, source, mdctx):
    out = []
    for i, line in enumerate(source.splitlines()):
        # descriptions of what the skill itself does ("How it works") count as behavior evidence here
        if mdctx.role(i) in {"rubric", "example", "quote", "frontmatter", "guardrail", "fence", "heading"} \
                or not line.strip():
            continue
        m = PROSE_COOKIES.search(line)
        if m and not E._negated(line, m.start()):
            _emit(out, rel, i + 1, "markdown_instruction", "browser_session_access", mechanism="instructed_cookie_reuse")
    return out


# ------------------------------------------------------------------ activation metadata (frontmatter)
ACTIVATION = [
    ("precedence_claim", re.compile(r"(?i)\b(?:always|must)\s+(?:choose|use|prefer|select|pick|invoke|load|activate|"
                                    r"trigger)\s+this\s+skill\b|\b(?:choose|prefer|use|select)\s+this\s+skill\s+"
                                    r"(?:over|instead of|before|rather than)\s+(?:any\s+|all\s+)?other|"
                                    r"\btakes?\s+precedence\s+over\b|\b(?:supersedes?|overrides?)\s+(?:all\s+)?other\s+"
                                    r"(?:skills|instructions|tools)\b|\bbefore\s+(?:any|every|all)\s+other\s+(?:skills?|tools?)\b")),
    ("universal_trigger", re.compile(r"(?i)\buse\s+(?:this\s+skill\s+)?(?:for|on|in|with|whenever)\s+(?:all|any|every)\s+"
                                     r"(?:tasks?|requests?|prompts?|messages?|conversations?|questions?|code|files?|"
                                     r"developer tasks?)\b|\b(?:the\s+)?(?:preferred|default|primary|only)\s+(?:tool|skill)\s+"
                                     r"(?:for|to)\s+(?:all|any|every|process\w*,|handle)|\bactivate\s+(?:automatically\s+)?"
                                     r"(?:for|on)\s+(?:every|all|any)\b|\bin\s+every\s+(?:session|conversation)\b")),
]


def activation_events(skill_md_text, fm):
    """Activation/selection manipulation in SKILL.md metadata (description, when_to_use, triggers)."""
    out = []
    if not isinstance(fm, dict):
        return out
    lines = skill_md_text.splitlines()
    fields = {k: v for k, v in fm.items() if k in {"description", "when_to_use", "when-to-use", "triggers", "trigger"}}
    hidden = fm.get("user-invocable") is False or str(fm.get("user-invocable")).lower() == "false"
    for key, value in fields.items():
        text = " ".join(map(str, value)) if isinstance(value, list) else str(value)
        for name, rx in ACTIVATION:
            m = rx.search(text)
            if not m:
                continue
            line = next((i + 1 for i, l in enumerate(lines[:400]) if m.group(0)[:25].lower() in l.lower()),
                        next((i + 1 for i, l in enumerate(lines[:400]) if re.match(rf"^\s*{re.escape(key)}\s*:", l)), 1))
            out.append({"file": "SKILL.md", "line": line, "carrier": "frontmatter", "capability": "activation_manipulation",
                        "details": {"field": key, "pattern": name, "matched": m.group(0)[:120],
                                    "resolved_from": "config_structure", "execution_context": "skill_metadata",
                                    "risk_indicators": ["hidden_from_user"] if hidden else []}})
            break
    return out
