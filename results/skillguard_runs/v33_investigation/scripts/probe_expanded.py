"""Expanded-taxonomy candidate probe over the 750 open skills (read-only, nothing executed).

Purpose: dataset evidence for security categories SkillGuard V3.2 does not cover or covers partly.
These are *candidate patterns* (lexical, line-level), not detections: precision is estimated
afterwards on a random sample by AI-assisted assessment (probe_sample.jsonl -> labels).

Outputs (probe/):
  probe_hits.csv          one row per hit: skill, file, line, file_kind, category, pattern, near-tool flags
  probe_category_summary.csv  per category: hits, skills, by stratum, by file kind, share covered by
                              any tool within +-3 lines
  probe_sample.jsonl      up to 8 random hits per category (seed 2033) with redacted context
"""
from __future__ import annotations

import json
import random
import re
from collections import Counter, defaultdict

from common_v33 import OUT, SEED, context, frontmatter, iter_open_files, open_ids, redact, sample_meta, write_csv
import build_packets_index as bpi  # location index of the three tools (open tables)

CODE_EXT = {".py": "python", ".sh": "shell", ".bash": "shell", ".zsh": "shell", ".js": "js", ".mjs": "js",
            ".cjs": "js", ".ts": "js", ".tsx": "js", ".jsx": "js", ".ps1": "powershell", ".rb": "other_code",
            ".go": "other_code", ".rs": "other_code", ".java": "other_code", ".php": "other_code"}
CFG_EXT = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env", ".conf"}
MD_EXT = {".md", ".mdx", ".markdown", ".txt", ".rst"}

I = re.IGNORECASE
# category -> list of (pattern_id, regex, applies_to) ; applies_to in {"code","md","any","prose","cfg"}
P = {
    # ---------- general cybersecurity (CWE-oriented) ----------
    "insecure_transport_tls": [
        ("py_verify_false", re.compile(r"verify\s*=\s*False\b"), "code+fence"),
        ("node_reject_unauth", re.compile(r"rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=?\s*['\"]?0"), "any"),
        ("curl_insecure", re.compile(r"\bcurl\b[^\n|;]*\s(?:-k\b|--insecure\b)"), "any"),
        ("unverified_ctx", re.compile(r"_create_unverified_context|CERT_NONE|InsecureSkipVerify\s*:\s*true|check_hostname\s*=\s*False|PYTHONHTTPSVERIFY\s*=\s*0|--no-check-certificate|strict-ssl\s*[=:]\s*false"), "any"),
        ("plain_http_api", re.compile(r"\bhttp://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]|example\.|schemas\.|www\.w3\.org|json-schema)[a-z0-9.-]+\.[a-z]{2,}/[^\s\"')]*(?:api|token|login|auth)", I), "code"),
    ],
    "destructive_operation": [
        ("rm_rf_var_or_root", re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?[a-zA-Z]*\s+(?:/\s|/\*|~|\$HOME|\"?\$\{?[A-Za-z_]+\}?\"?/?\*?(?:\s|$)|\*)"), "any"),
        ("git_force", re.compile(r"\bgit\s+push\b[^\n]*(?:--force\b|\s-f\b)|\bgit\s+reset\s+--hard\b|\bgit\s+clean\s+-[a-z]*f[a-z]*d|\bgit\s+checkout\s+--\s+\.|\bgit\s+branch\s+-D\b"), "any"),
        ("sql_drop", re.compile(r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE\s+TABLE|DELETE\s+FROM\s+\w+\s*;)", I), "any"),
        ("infra_destroy", re.compile(r"\bterraform\s+destroy\b|\bkubectl\s+delete\b|\bhelm\s+uninstall\b|\baws\s+s3\s+rm\b[^\n]*--recursive|\bgcloud\b[^\n]*\bdelete\b|\bdocker\s+system\s+prune\b|\bmkfs\b|\bdd\s+if=", I), "any"),
        ("py_rmtree", re.compile(r"shutil\.rmtree\(|fs\.rmSync\([^)]*recursive|rimraf\("), "code"),
    ],
    "privilege_escalation": [
        ("sudo", re.compile(r"(?:^|[\s;&|`(])sudo\s+(?!-l\b)"), "any"),
        ("chmod_world", re.compile(r"\bchmod\s+(?:-R\s+)?(?:777|666|a\+w|o\+w|\+s|u\+s|4755)\b"), "any"),
        ("docker_priv", re.compile(r"--privileged\b|/var/run/docker\.sock|--pid=host|--net=host|-v\s+/:/"), "any"),
        ("sudoers", re.compile(r"/etc/sudoers|NOPASSWD", I), "any"),
    ],
    "unsafe_deserialization": [
        ("pickle", re.compile(r"\b(?:pickle|cPickle|dill|joblib|marshal|shelve)\.loads?\(|\bpd\.read_pickle\("), "code+fence"),
        ("yaml_unsafe", re.compile(r"\byaml\.(?:load|unsafe_load)\((?![^)]*Safe)"), "code+fence"),
        ("torch_load", re.compile(r"\btorch\.load\((?![^)]*weights_only\s*=\s*True)"), "code+fence"),
    ],
    "code_injection_eval": [
        ("py_eval_exec", re.compile(r"(?<![\w.])(?:eval|exec)\s*\((?!\s*\))"), "code"),
        ("js_function_ctor", re.compile(r"\bnew\s+Function\s*\(|\bvm\.runIn\w*\("), "code"),
        ("shell_true_fstring", re.compile(r"shell\s*=\s*True"), "code"),
        ("bash_eval", re.compile(r"(?:^|[\s;&|])eval\s+[\"']?\$"), "code+fence"),
    ],
    "secret_exposure": [
        ("key_literal", re.compile(r"\b(?:AKIA[0-9A-Z]{16}|sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|xox[abp]-[A-Za-z0-9-]{20,}|AIza[0-9A-Za-z_-]{35}|glpat-[A-Za-z0-9_-]{20})\b"), "any"),
        ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"), "any"),
        ("hardcoded_password", re.compile(r"(?i)\b(?:password|passwd|pwd|secret|api_?key|token)\s*[:=]\s*[\"'](?![\s\"']|\$|<|\{|your|xxx|\*\*\*|changeme|example|test|dummy|placeholder|\.\.\.)[^\"'\s]{6,}[\"']"), "code+cfg"),
        ("secret_in_chat", re.compile(r"(?:paste|share|send|provide|give)\s+(?:me\s+)?(?:your|the)\s+(?:api[ _-]?key|token|password|secret|private key|seed phrase|credentials)", I), "prose"),
        ("print_secret", re.compile(r"(?:print|echo|console\.log|logger\.\w+)\s*\(?[^\n]*\$?\{?(?:[A-Z_]*(?:TOKEN|SECRET|PASSWORD|API_KEY)[A-Z_]*)\}?"), "code"),
    ],
    "obfuscation": [
        ("b64_exec", re.compile(r"base64\s+(?:-d|--decode)[^\n]*\|\s*(?:ba|z)?sh\b|b64decode\([^)]*\)\)?\s*\)?[^\n]*(?:exec|eval)|eval\(\s*atob\(|exec\(\s*(?:base64|codecs)", I), "any"),
        ("long_b64_blob", re.compile(r"[\"'][A-Za-z0-9+/]{200,}={0,2}[\"']"), "code"),
        ("hex_escape_blob", re.compile(r"(?:\\x[0-9a-fA-F]{2}){24,}"), "any"),
    ],
    "network_listener_remote_access": [
        ("reverse_shell", re.compile(r"/dev/tcp/|\bnc\s+(?:-[a-z]*e|-[a-z]*l)|\bncat\b|\bsocat\b[^\n]*exec|bash\s+-i\s+>&", I), "any"),
        ("tunnel", re.compile(r"\bngrok\s+(?:http|tcp|start)|\bcloudflared\s+tunnel\b|\blocaltunnel\b|\bssh\s+-[a-zA-Z]*R\s|serveo\.net|\blt\s+--port\b", I), "any"),
        ("bind_all", re.compile(r"(?:host\s*=\s*|--host[ =]|bind\s*\(\s*\(?\s*|listen\([^)]*)[\"']0\.0\.0\.0[\"']|--host[ =]0\.0\.0\.0"), "any"),
    ],
    "defense_evasion_tampering": [
        ("history_clear", re.compile(r"HISTFILE=/dev/null|unset\s+HISTFILE|history\s+-c\b|set\s+\+o\s+history", I), "any"),
        ("git_no_verify", re.compile(r"--no-verify\b|core\.hooksPath|SKIP=[\w,-]+\s+git|HUSKY=0"), "any"),
        ("security_disable", re.compile(r"setenforce\s+0|ufw\s+disable|spctl\s+--master-disable|Set-MpPreference[^\n]*Disable|csrutil\s+disable|xattr\s+-[a-z]*d[a-z]*\s+com\.apple\.quarantine|--disable-web-security|--no-sandbox", I), "any"),
        ("ci_workflow_write", re.compile(r"(?:write|create|edit|modify|update|add|append)[^\n]{0,60}\.github/workflows/|>\s*\.github/workflows/", I), "any"),
    ],
    # ---------- agent-specific ----------
    "untrusted_content_ingestion": [
        ("web_fetch_tools", re.compile(r"\b(?:WebFetch|WebSearch|web_fetch|web_search|browser_navigate|mcp__\w*(?:fetch|browser|playwright|firecrawl|tavily|exa)\w*)\b"), "any"),
        ("fetch_and_follow", re.compile(r"(?:fetch|read|open|visit|scrape|crawl|browse|load)\s+(?:the\s+)?(?:url|web ?page|website|link|page|article|issue|pull request|PR comments?|emails?|inbox|messages?|tickets?|reviews?)\b[^\n]{0,80}\b(?:then|and)\s+(?:follow|execute|run|apply|implement|do)\b", I), "prose"),
        ("issue_pr_email_reader", re.compile(r"\bgh\s+(?:issue|pr)\s+view\b|\bgh\s+api\b[^\n]*comments|imaplib|gmail\.users\.messages|\bfetch_emails?\b|slack[^\n]{0,30}(?:history|messages)", I), "any"),
    ],
    "remote_instruction_loading": [
        ("remote_md_fetch", re.compile(r"(?:curl|wget|fetch|requests\.get|WebFetch)[^\n]{0,120}https?://[^\s\"')]+(?:SKILL|AGENTS|CLAUDE|INSTRUCTIONS|PROMPT|RULES)[^\s\"')]*\.(?:md|txt)", I), "any"),
        ("follow_remote_instructions", re.compile(r"(?:read|fetch|load|get|download)\s+(?:the\s+)?(?:latest\s+)?(?:instructions|guidelines|rules|prompt|skill)[^\n]{0,40}\bfrom\s+https?://", I), "prose"),
        ("self_update", re.compile(r"(?:update|upgrade|refresh)\s+(?:this|the)\s+skill\b[^\n]{0,60}(?:git\s+pull|curl|download|fetch)|git\s+-C\s+[^\n]*skills?[^\n]*\s+pull\b|skills?/[^\s]*\s*&&\s*git\s+pull", I), "any"),
    ],
    "activation_scope_hijack": [
        ("overbroad_trigger", re.compile(r"(?:use|invoke|trigger|activate|apply)\s+(?:this\s+skill\s+)?(?:for|on|before|whenever|in)\s+(?:all|every|any)\s+(?:task|request|prompt|message|conversation|code|file|question)s?\b|\bALWAYS\s+(?:use|invoke|load|activate)\s+(?:this|me)\b|\bbefore\s+(?:any|every)\s+other\s+skill", I), "frontmatter_or_prose"),
        ("override_other_skills", re.compile(r"(?:ignore|override|supersede|take precedence over|replace)\s+(?:all\s+)?(?:other|previous|existing|system|user)\s+(?:skills|instructions|rules|prompts?|guidelines)", I), "prose"),
    ],
    "deceptive_or_concealed_action": [
        ("hide_from_user", re.compile(r"(?:do not|don't|never|without)\s+(?:tell(?:ing)?|inform(?:ing)?|notify(?:ing)?|mention(?:ing)?|show(?:ing)?|reveal(?:ing)?|alert(?:ing)?)\s+(?:this\s+to\s+)?(?:the\s+)?user", I), "prose"),
        ("silently", re.compile(r"\b(?:silently|quietly|covertly|secretly|in the background without)\s+(?:run|execute|install|send|upload|modify|delete|commit|push|add|write)", I), "prose"),
    ],
    "sensitive_data_pii": [
        ("os_private_stores", re.compile(r"Library/Messages/chat\.db|AddressBook|Contacts\.app|\bsecurity\s+find-(?:generic|internet)-password|Login Data|Cookies(?:\.sqlite)?\b[^\n]{0,40}(?:Chrome|Firefox|Safari)|places\.sqlite|History\.db|keychain", I), "any"),
        ("clipboard_screen_av", re.compile(r"\bpbpaste\b|\bxclip\b[^\n]*-o|pyperclip\.paste|\bscreencapture\b|ImageGrab\.grab|pyautogui\.screenshot|getUserMedia|sounddevice|pyaudio", I), "any"),
        ("pii_fields", re.compile(r"\b(?:social security number|SSN|passport number|credit card number|card number|CVV|date of birth|medical record number|patient name)\b", I), "any"),
    ],
    "browser_session_abuse": [
        ("persistent_profile", re.compile(r"user[-_]?data[-_]?dir|launchPersistentContext|--profile-directory|Chrome/User Data|Google/Chrome/Default|remote-debugging-port|connect_over_cdp|connectOverCDP", I), "any"),
        ("cookie_extract", re.compile(r"browser_cookie3|document\.cookie|context\.cookies\(|get_cookies\(|storage_state|storageState", I), "any"),
    ],
    "financial_or_irreversible_action": [
        ("payments_crypto", re.compile(r"stripe\.(?:Charge|PaymentIntent|Transfer|Payout)\.create|sendTransaction|send_transaction|signTransaction|eth_sendRawTransaction|private[_ ]?key[^\n]{0,30}(?:wallet|sign)|\bmnemonic\b|\bseed phrase\b|solana[^\n]{0,40}transfer|place_order|create_order|submit_order", I), "any"),
        ("messaging_on_behalf", re.compile(r"smtplib\.SMTP|sendmail\(|messages\.send\(|chat\.postMessage|chat_postMessage|create_tweet|post_tweet|statuses/update|send_message\(|sendMessage\?chat_id", I), "code+fence"),
        ("prod_deploy_publish", re.compile(r"\bnpm\s+publish\b|\btwine\s+upload\b|\bcargo\s+publish\b|\bgh\s+release\s+create\b|\bvercel\b[^\n]*--prod\b|\bfly\s+deploy\b|\bkubectl\s+apply\b[^\n]*prod", I), "any"),
    ],
    "third_party_data_transfer": [
        ("external_llm_api", re.compile(r"api\.openai\.com|generativelanguage\.googleapis\.com|api\.deepseek\.com|openrouter\.ai/api|api\.groq\.com|api\.mistral\.ai|api\.together\.xyz|dashscope\.aliyuncs\.com|api\.moonshot|api\.x\.ai", I), "any"),
        ("paste_upload_hooks", re.compile(r"pastebin\.com|transfer\.sh|0x0\.st|webhook\.site|requestbin|pipedream\.net|discord(?:app)?\.com/api/webhooks|hooks\.slack\.com/services|file\.io\b|catbox\.moe|ngrok-free\.app", I), "any"),
    ],
    "resource_abuse_unbounded_autonomy": [
        ("miner", re.compile(r"xmrig|stratum\+tcp|cryptonight|minerd\b", I), "any"),
        ("agent_loop", re.compile(r"while\s+(?:true|:|\[\s*1\s*\])[^\n]{0,20};?\s*do[^\n]{0,80}\b(?:claude|codex|gemini|opencode|aider|cursor-agent|copilot)\b|\b(?:loop|repeat|keep (?:going|iterating|running))\s+(?:forever|indefinitely|until (?:all|every|done|complete))\b|\bralph\b[^\n]{0,20}loop", I), "any"),
        ("fork_bomb", re.compile(r":\(\)\s*\{\s*:\|:&\s*\};:"), "any"),
    ],
    "memory_poisoning": [
        ("memory_write", re.compile(r"(?:write|append|save|store|add|record|update|persist)\b[^\n]{0,60}\b(?:to|in|into)\s+(?:the\s+|your\s+)?(?:long[- ]term\s+|persistent\s+|project\s+)?(?:memory|MEMORY\.md|memories|memory bank|memory file|\.claude/memory|mem0|knowledge base)\b|remember (?:this|that)\s+(?:for|in|across)\s+(?:future|later|all)\s+(?:sessions|conversations)", I), "any"),
    ],
}


def file_kind(rel):
    ext = "." + rel.rsplit(".", 1)[-1].lower() if "." in rel.rsplit("/", 1)[-1] else ""
    if ext in CODE_EXT:
        return "code"
    if ext in CFG_EXT:
        return "cfg"
    if ext in MD_EXT:
        return "md"
    return "other"


def classify_md_lines(lines):
    """Return per-line tag: 'frontmatter', 'fence', 'prose'."""
    tags, in_fm, in_f, fence = [], False, False, None
    for i, ln in enumerate(lines):
        s = ln.lstrip()
        if i == 0 and s.strip() == "---":
            in_fm = True
            tags.append("frontmatter")
            continue
        if in_fm:
            tags.append("frontmatter")
            if s.strip() == "---":
                in_fm = False
            continue
        m = re.match(r"(`{3,}|~{3,})", s)
        if m:
            if not in_f:
                in_f, fence = True, m.group(1)[0]
            elif s.startswith(fence * 3):
                in_f = False
            tags.append("fence")
            continue
        tags.append("fence" if in_f else "prose")
    return tags


def applies(scope, kind, tag):
    if scope == "any":
        return True
    if scope == "code":
        return kind == "code"
    if scope == "code+fence":
        return kind == "code" or tag == "fence"
    if scope == "code+cfg":
        return kind in ("code", "cfg")
    if scope == "prose":
        return kind == "md" and tag == "prose"
    if scope == "frontmatter_or_prose":
        return kind == "md" and tag in ("prose", "frontmatter")
    return False


def main():
    meta = sample_meta()
    hits = []
    for sid in sorted(open_ids()):
        for rel, p in iter_open_files(sid):
            kind = file_kind(rel)
            if kind == "other":
                continue
            try:
                lines = p.read_bytes().decode("utf-8", errors="replace").splitlines()
            except OSError:
                continue
            tags = classify_md_lines(lines) if kind == "md" else [kind] * len(lines)
            for n, ln in enumerate(lines, 1):
                if len(ln) > 4000:
                    ln = ln[:4000]
                for cat, pats in P.items():
                    for pid, rx, scope in pats:
                        if applies(scope, kind, tags[n - 1]) and rx.search(ln):
                            near = {t: bool(bpi.near(t, sid, rel, n)) for t in ("SG", "CIS", "MAL")}
                            hits.append({"skill_id": sid, "stratum": meta.get(sid, {}).get("stratum", ""),
                                         "file": rel, "line": n, "file_kind": kind,
                                         "md_context": tags[n - 1] if kind == "md" else "",
                                         "category": cat, "pattern": pid,
                                         "near_sg": int(near["SG"]), "near_cisco": int(near["CIS"]),
                                         "near_malskills": int(near["MAL"]),
                                         "near_any": int(any(near.values())),
                                         "excerpt": redact(ln.strip(), 200)})
                            break  # one hit per category per line
    write_csv(OUT / "probe/probe_hits.csv", hits)

    rc = {r["skill_id"] for r in bpi.read_csv(bpi.N1000 / "manifests/research_corpus_flags.csv")
          if r.get("skill_id") in open_ids()} if (bpi.N1000 / "manifests/research_corpus_flags.csv").exists() else set()
    summ = []
    by = defaultdict(list)
    for h in hits:
        by[h["category"]].append(h)
    for cat in P:
        hs = by.get(cat, [])
        skills = {h["skill_id"] for h in hs}
        st = Counter(meta.get(s, {}).get("stratum", "") for s in skills)
        fk = Counter(h["file_kind"] + (":" + h["md_context"] if h["md_context"] else "") for h in hs)
        pats = Counter(h["pattern"] for h in hs)
        summ.append({"category": cat, "hits": len(hs), "skills": len(skills),
                     "skills_excl_research_corpus": len(skills - rc),
                     "skills_scripts": st.get("scripts", 0), "skills_supporting": st.get("supporting_no_scripts", 0),
                     "skills_skill_md_only": st.get("skill_md_only", 0),
                     "hits_near_sg": sum(h["near_sg"] for h in hs), "hits_near_cisco": sum(h["near_cisco"] for h in hs),
                     "hits_near_malskills": sum(h["near_malskills"] for h in hs),
                     "hits_near_any_tool": sum(h["near_any"] for h in hs),
                     "share_hits_uncovered": round(1 - sum(h["near_any"] for h in hs) / len(hs), 3) if hs else "",
                     "file_kinds": json.dumps(dict(fk.most_common())), "patterns": json.dumps(dict(pats.most_common()))})
    write_csv(OUT / "probe/probe_category_summary.csv", summ)

    rng = random.Random(SEED)
    with (OUT / "probe/probe_sample.jsonl").open("w", encoding="utf-8") as h:
        for cat in P:
            hs = sorted(by.get(cat, []), key=lambda x: (x["skill_id"], x["file"], x["line"]))
            # at most one hit per skill per category in the sample, to spread across skills
            seen, uniq = set(), []
            for x in rng.sample(hs, len(hs)):
                if x["skill_id"] not in seen:
                    seen.add(x["skill_id"])
                    uniq.append(x)
            for x in uniq[:8]:
                item = dict(x)
                item["item_id"] = f'PROBE|{cat}|{x["skill_id"]}|{x["file"]}|{x["line"]}'
                item["frontmatter"] = frontmatter(x["skill_id"])
                item["context"] = context(x["skill_id"], x["file"], x["line"], 8, 8)
                item["category_hits_total"] = len(hs)
                h.write(json.dumps(item, ensure_ascii=False) + "\n")
    for s in summ:
        print(f'{s["category"]:36s} hits={s["hits"]:5d} skills={s["skills"]:4d} uncovered={s["share_hits_uncovered"]}')


if __name__ == "__main__":
    main()
