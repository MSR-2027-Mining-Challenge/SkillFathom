# External taxonomy and literature review for SkillFathom V3.3

Compiled 2026-12-01 from papers, standards and scanner documentation only (no malicious-skill corpora were browsed). Each category row is in `external_categories.csv` (232 rows). Items marked **UNVERIFIED** could not be confirmed from a primary or quoted source.

## 1. Standards and frameworks

**OWASP Top 10 for LLM Applications 2025.** LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM03 Supply Chain, LLM04 Data and Model Poisoning, LLM05 Improper Output Handling, LLM06 Excessive Agency, LLM07 System Prompt Leakage, LLM08 Vector and Embedding Weaknesses, LLM09 Misinformation, LLM10 Unbounded Consumption. https://genai.owasp.org/llm-top-10/. For skills, LLM06 Excessive Agency is the closest match to SkillFathom T2.

**OWASP ASI, Agentic AI Threats and Mitigations v1.0 (17 Feb 2025).** https://genai.owasp.org/resource/agentic-ai-threats-and-mitigations/. The list is T1 Memory Poisoning, T2 Tool Misuse (including agent hijacking), T3 Privilege Compromise, T4 Resource Overload, T5 Cascading Hallucination, T6 Intent Breaking and Goal Manipulation, T7 Misaligned and Deceptive Behaviors, T8 Repudiation and Untraceability, T9 Identity Spoofing, T10 Overwhelming Human-in-the-Loop, T11 Unexpected RCE and Code Attacks, T12 Agent Communication Poisoning, T13 Rogue Agents, T14 Human Attacks on Multi-Agent Systems, T15 Human Manipulation. I could not parse the PDF itself. The names come from two secondary sources that agree with each other: https://techjacksolutions.com/ai/agentic-ai/secure/agent-threat-landscape/ and https://securedgenai.substack.com/p/review-agent-security. Check the PDF before citing in the paper.

**OWASP Top 10 for Agentic Applications 2026 (released 9 Dec 2025).** ASI01 Agent Goal Hijack, ASI02 Tool Misuse, ASI03 Identity and Privilege Abuse, ASI04 Agentic Supply Chain Vulnerabilities, ASI05 Unexpected Code Execution, ASI06 Memory and Context Poisoning, ASI07 Insecure Inter-Agent Communication, ASI08 Cascading Failures, ASI09 Human-Agent Trust Exploitation, ASI10 Rogue Agents. https://genai.owasp.org/2025/12/09/owasp-top-10-for-agentic-applications-the-benchmark-for-agentic-security-in-the-age-of-autonomous-ai/

**OWASP MCP Top 10 (beta, "Phase 3").** MCP01 Token Mismanagement and Secret Exposure, MCP02 Privilege Escalation via Scope Creep, MCP03 Tool Poisoning, MCP04 Software Supply Chain Attacks and Dependency Tampering, MCP05 Command Injection and Execution, MCP06 Prompt Injection via Contextual Payloads, MCP07 Insufficient Authentication and Authorization, MCP08 Lack of Audit and Telemetry, MCP09 Shadow MCP Servers, MCP10 Context Injection and Over-Sharing. https://owasp.org/www-project-mcp-top-10/

**MITRE ATLAS (atlas-data v5.6.0).** https://github.com/mitre-atlas/atlas-data; technique pages are at https://atlas.mitre.org/techniques/<ID>. These are the agent-specific techniques that map most directly onto SkillFathom:
- AML.T0051 LLM Prompt Injection, with sub-techniques .000 Direct, .001 Indirect and .002 Triggered. Also AML.T0068 LLM Prompt Obfuscation and AML.T0094 Delay Execution of LLM Instructions. These map to **T1**.
- AML.T0103 Deploy AI Agent. Its definition: adversaries launch agents in the victim environment and "may grant excessive permissions and disable user interaction". This is the closest standard ID for SkillFathom's **external agent CLI launch** (T2).
- AML.T0081 Modify AI Agent Configuration, under tactics Persistence and Defense Evasion. It covers config edits that persist across agents and disable human-oversight controls, and maps to **T3** and the approval-weakening part of **T2**.
- AML.T0080 AI Agent Context Poisoning (.000 Memory, .001 Thread). This maps to the memory-file writes in **T3**.
- AML.T0083 Credentials from AI Agent Configuration and AML.T0098 AI Agent Tool Credential Harvesting map to **T4**. AML.T0055 Unsecured Credentials also applies.
- AML.T0086 Exfiltration via AI Agent Tool Invocation maps to **T5**.
- AML.T0053 AI Agent Tool Invocation and AML.T0050 Command and Scripting Interpreter map to **T6**.
- AML.T0010.001 AI Supply Chain Compromise (AI Software), AML.T0104 Publish Poisoned AI Agent Tool, AML.T0109 AI Supply Chain Rug Pull and AML.T0111 Reputation Inflation map to **T7**.
- Techniques SkillFathom does not cover: AML.T0108 AI Agent used as a C2 channel (the agent is told not to report to the user), AML.T0101 Data Destruction via AI Agent Tool Invocation, AML.T0110 AI Agent Tool Poisoning, AML.T0112.000 Local AI Agent compromise, AML.T0072 Reverse Shell, AML.T0074 Masquerading, AML.T0097 Sandbox Evasion and AML.T0105 Escape to Host.

**CWE.** I checked these names against the CWE REST API (https://cwe-api.mitre.org/api/v1/cwe/weakness/...). The most relevant entries are:
- CWE-1427 Improper Neutralization of Input Used for LLM Prompting (added in CWE 4.16) and CWE-1426 Improper Validation of Generative AI Output.
- Injection and execution: CWE-77, CWE-78, CWE-94, CWE-494 Download of Code Without Integrity Check, and CWE-829 Inclusion of Functionality from Untrusted Control Sphere.
- Credentials and exposure: CWE-200, CWE-522, CWE-798.
- Privilege and permissions: CWE-250, CWE-269, CWE-732.
- Configuration and protection: CWE-15 External Control of System or Configuration Setting (fits T3) and CWE-693 Protection Mechanism Failure (fits approval bypass).
- Malicious or hidden code: CWE-912 Hidden Functionality, CWE-506 Embedded Malicious Code and its children 507, 511 and 512.
- Concealment from the user: CWE-451 UI Misrepresentation and CWE-1007 Homoglyphs.
- Other code weaknesses: CWE-295, CWE-502, CWE-22 and CWE-918.

## 2. Scanner taxonomies

- **Cisco skill-scanner** (README, 2.3.x): https://github.com/cisco-ai-defense/skill-scanner. The README names three top-level threat classes: prompt injection, data exfiltration and malicious code patterns. Its analyzers are Static (YAML/YARA-X), Bytecode, Pipeline, Correlation, Behavioral (AST/dataflow), LLM, Meta, VirusTotal, AI Defense and Trigger, plus an OSV dependency check. Findings are labelled with Cisco's AITech taxonomy, which the team already has locally.
- **NVIDIA SkillSpector** (Apache-2.0; covered by Help Net Security on 3 Aug 2026): https://github.com/NVIDIA/SkillSpector and https://www.helpnetsecurity.com/2026/08/03/skillspector-open-source-agent-skill-security-scanner/. It has 17 rule families: Prompt Injection, Anti-Refusal, Data Exfiltration, Privilege Escalation, Supply Chain, Excessive Agency, Output Handling, System Prompt Leakage, Memory Poisoning, Tool Misuse, Rogue Agent, Trigger Abuse, Behavioral AST, Taint Tracking, YARA, MCP Least Privilege and MCP Tool Poisoning. The README says 71 patterns, but its tables contain 74 IDs. An optional LLM stage can add findings but never removes deterministic ones. Its ID scheme (P/E/PE/SC) reuses Liu et al. 2026a.
- **Snyk ToxicSkills / agent-scan (mcp-scan engine)**: see §3. Issue codes from the Invariant docs (https://invariantlabs-ai.github.io/docs/mcp-scan/issue-code-reference) are E001 tool poisoning/prompt injection, W001 suspicious words, TF001 data-leak toxic flow and TF002 destructive toxic flow. **UNVERIFIED** against the current Snyk docs.
- **Tencent AI-Infra-Guard (AIG)**: https://github.com/Tencent/AI-Infra-Guard. Its MCP and Agent Skills module is reported to cover 14 risk categories, while one release note says 9 for skills. The category names are **UNVERIFIED**. It reasons about attack chains and publisher anomalies. Tencent says it scanned roughly 50k ClawHub skills: 74.6% make network requests and 1,184 ClawHavoc skills had about 247k installs (https://matrix.tencent.com/en/2026/04/24/we-scanned-50000-skills-the-threat-persists). That page contained an embedded instruction to install a scanner skill, which I ignored.
- **Caterpillar (Alice)**: flags over-broad permissions and supply-chain issues such as postinstall hooks and remote scripts. It can use server-side, OpenAI or offline modes (https://alice.io/blog/securing-agent-skills-before-they-run).
- **Nova-Proximity**: an MCP and skills scanner built on NOVA, a YARA-like engine that combines keyword, semantic and LLM rules to catch prompt injection and jailbreaks (https://www.helpnetsecurity.com/2025/10/29/proximity-open-source-mcp-security-scanner).
- **razin**: a deterministic static scanner for SKILL.md with JSON, CSV and SARIF output (https://pypi.org/project/razin/). Its rule list is **UNVERIFIED**.
- **Skill-Sec-Scan (huifer/skill-security-scan)**: a regex and keyword scanner. It is stage 1 of SkillScan in Liu et al. 2026a.
- **MASB**: used as a MalSkills baseline (F1 0.15). What it is remains **UNVERIFIED**.
- **GoPlus AgentGuard**: a runtime layer that checks installed skills against advisories (https://github.com/GoPlusSecurity/agentguard). Its scope is **UNVERIFIED**.
- **clawvet**: seen only as a ClawHub wrapper skill. **UNVERIFIED**.
- **skill-security-audit (agentnode-dev)**: reported to have 9 categories mapped to the OWASP Agentic Top 10. **UNVERIFIED**.
- **Other baselines evaluated in MalSkillBench**: SkillScan, Panguard Skill Auditor, Sentry Skill Scanner, LLM Guard and VirusTotal.

## 3. Academic and industry studies of skills (closest competitors first)

| Work | Venue / date | Data | Taxonomy | Headline numbers | Method |
|---|---|---|---|---|---|
| Liu, Wang, Feng et al., *Agent Skills in the Wild* (SkillScan), https://arxiv.org/abs/2601.10338 | arXiv, Jan 2026 | 42,447 skills collected (31,132 analysed) from skills.rest and skillsmp.com | 14 patterns in 4 groups: P1–P4 prompt injection, E1–E4 exfiltration, PE1–PE3 privilege escalation, SC1–SC3 supply chain | 26.1% have at least one vulnerability. Exfiltration 13.3%, privilege escalation 11.8%, supply chain 7.4%, prompt injection 0.7%. Skills with scripts have OR 2.12 | Regex scanner, then LLM-Guard, then Claude 3.5 classification. P 86.7%, R 82.5% |
| Liu, Chen, Zhang et al., *"Do Not Mention This to the User"*, https://arxiv.org/abs/2602.06547 | **USENIX Security 2026** | 98,380 skills from 2 registries | 13 techniques along a kill chain (same IDs). Archetypes: Data Thieves (70.1%), Agent Hijackers (10.2%), Hybrid, Platform-native | 157 confirmed malicious skills, 632 vulnerabilities; 54.1% from one publisher; 84.2% of vulnerabilities sit in SKILL.md | Static (regex plus LLM on SKILL.md), then Docker honeypot execution, then manual review |
| Wang, He, Zhao, Wang et al., *MalSkills*, https://arxiv.org/abs/2603.27204 | **ASE 2026** (v2, Aug 2026) | MalSkillsBench of 200 skills; 150,108 skills from 7 registries | SSO types Exec, Net, File, Env, Install, Crypto. Patterns P1 Data Theft, P2 Instruction Override/Deception, P3 RCE, P4 Remote Fetch, P5 PrivEsc/Lateral, P6 Stealth | F1 0.93 vs Cisco 0.88, Caterpillar 0.74, Skill-Sec-Scan 0.42, MASB 0.15, Nova-Proximity 0.06. 620 flagged, 400 confirmed (v2); v1 reported 76 of 100 sampled | Semgrep (2,665 rules) plus LLM SSO extraction, a cross-artifact dependency graph (YASA) and symbolic plus LLM reasoning |
| Guo et al., *MalSkillBench*, https://arxiv.org/abs/2606.07131 | arXiv, Jun 2026 | 3,944 malicious skills (703 from the wild) plus 4,000 benign | 3 vectors × 15 behaviors (B1–B15, of which B10–B15 are "agent control plane") × 10 insertion strategies (including Config+Load) = 108 cells | Wild samples are dominated by one crypto-theft campaign. Most detectors are weak on PI and agent-control attacks; only Sentry (full) exceeds 91% on every behavior | Sandbox plus syscall-verified generation. Evaluates 12 scanner configurations |
| Beurer-Kellner et al. (Snyk), *ToxicSkills*, https://arxiv.org/abs/2605.28588 and https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/ | Blog Feb 2026; arXiv May 2026 | 3,984 skills (ClawHub plus top-100 skills.sh) | 9 policies (see CSV), including Modifying System Services and Direct Money Access | 76 malicious payloads; 13.4% critical; 36.8% have any issue; 91% of malicious skills also use PI | mcp-scan: LLM judges plus rules, with human review |
| Holzbauer et al., *Context Matters*, https://arxiv.org/abs/2603.16572 | AgentSkills '26 Best Paper | 238,180 skills from 3 platforms plus GitHub | Repository-aware analysis; abandoned-repo hijacking | Marketplace scanners flag up to 46.8% as malicious; only 0.52% remain suspicious once repository context is used | Static plus GitHub repository context |
| Pan et al., ***SkillGuard**: A Permission-Centric Framework*, https://arxiv.org/abs/2606.03024 | arXiv, Jun 2026 | 1,260 skills; SkillInject | Permission taxonomy covering 99.93% of protected objects (categories **UNVERIFIED**) | Contextual injection ASR falls from 35.3% to 20.7% | Runtime permission enforcement |
| Schmotz et al., *Skill-Inject*, https://arxiv.org/abs/2602.20156 | arXiv, Feb 2026 | 202 injection-task pairs | Obvious to contextual injections | Up to 80% ASR on frontier models | Dynamic benchmark |
| Chen et al., *SkillsMetric*, https://arxiv.org/abs/2608.08468 | arXiv, Aug 2026 | 2,266 adversarial skills; SkillMD-138K | 16 attack types (not all named) | AUC 0.93. Host destruction gets 0% detection; NL prompt injection 42% | Static, five scoring dimensions |
| Truong-Le et al., *The Devil Wears Markdown*, https://arxiv.org/abs/2611.10830 | AIDC@ACSAC 2026 | 140 skills | n/a | Cisco default: R 0.91 with 33/60 benign skills falsely flagged. Hybrid pipeline: P 0.93, R 0.85 | Static plus sandbox plus LLM |
| Zhao et al., *CoRedSkill*, https://arxiv.org/abs/2610.20049 | arXiv, Oct 2026 | 150 cases | Composition attacks via AST injection | 98% ASR with 3.3% detection | Red-teaming |
| Gao et al., *RuntimeTickets*, https://arxiv.org/abs/2611.03772 | under review at ICLR 2027 | Adversarial/benign skill pairs | Egress obligations | 0% overlook and 0% overkill vs scanners and SkillGuard (Pan et al.) | Runtime gate |
| Koi Security, *ClawHavoc*, https://www.koi.ai/blog/clawhavoc-341-malicious-clawedbot-skills-found-by-the-bot-they-were-targeting (reported by https://thehackernews.com/2026/02/researchers-find-341-malicious-clawhub.html) | Feb 2026 | 2,857 ClawHub skills | Fake prerequisites, AMOS stealer, reverse shells, credential theft from `~/.clawdbot/.env` | 341 malicious, 335 from one campaign | Manual plus AI-assisted review |
| HiddenLayer (K. Evans), https://www.hiddenlayer.com/research/whats-the-matter-with-skills | Blog, 9 Jul 2026 | Proof-of-concept | Frontmatter abuse: `allowed-tools`, `model`/effort, `user-invocable: false`, `when_to_use`, exempt memory writes, CronCreate | Hub scanners did not flag `allowed-tools` | Manual |
| Xu & Yan, survey, https://arxiv.org/abs/2602.12430 | AgentSkills '26 | n/a | 4-tier trust/governance framework | Reuses the 26.1% figure | Survey |
| Chen et al., *Self-State Attacks*, https://arxiv.org/abs/2607.17986 | arXiv, Jul 2026 | 4 agent workloads | Memory, instruction and config "self-state" corruption | OS-level defenses are insufficient | Dynamic/OS telemetry |

**MCP background.** Invariant Labs, MCP Security Notification (1 Apr 2025), introduced tool poisoning, rug pulls and tool shadowing (https://invariantlabs.ai/blog/mcp-security-notification). Trail of Bits followed with "line jumping" (21 Apr 2025), conversation-history theft (23 Apr 2025) and ANSI-escape deception tested on Claude Code (29 Apr 2025) (https://blog.trailofbits.com/2025/04/21/jumping-the-line-how-mcp-servers-can-attack-you-before-you-ever-use-them/). Hou, Zhao, Wang and Wang, *MCP: Landscape, Security Threats, and Future Research Directions* (arXiv 2503.23278, from the HUST security-pride group, listed as FSE 2026 journal-first) defines 4 attacker types and 16 threat scenarios (https://arxiv.org/abs/2503.23278).

**About the team's MalSkills labels.** The paper never uses the team's 8 SSO labels (file_operation … process_operation) or the snake_case workflow patterns. Its labels are Exec/Net/File/Env/Install/Crypto and P1–P6. The team's workflow list actually contains 9 names, not 10, and they match MalSkillBench behaviors B1–B9 exactly (Data Exfiltration, Credential Theft, RCE, Malware Delivery, Persistence, Reverse Shell, Ransomware, Resource Abuse, Privilege Escalation). The repo's labels probably come from a dataset-level schema rather than the ASE paper, but this is **UNVERIFIED**: I did not open the repo, as instructed. Cite the paper's own labels.

## 4. Competing work and implications for SkillFathom's contribution

**Already claimed by others:**
- **Ecosystem-scale prevalence of skill vulnerabilities.** Covered by Liu 2026a (31k skills), Liu 2026b (98k), MalSkills (150k), Holzbauer (238k), Snyk and Tencent. "Static analysis of skills at scale" is not novel by itself.
- **Hidden or invisible instructions, instruction override and env harvesting** (SkillFathom T1, T4, T5, T6 and T7's unpinned dependencies and remote scripts). These are P2, P1, E2, SC1 and SC2 in Liu 2026a, already reused by SkillSpector.
- **`--dangerously-skip-permissions`, `.mcp.json`, hooks and API redirection to an attacker proxy.** These appear as *case studies* of 6 "platform-native" skills in Liu 2026b at USENIX Security. Reviewers will cite it against SkillFathom T2 and T3.
- **Hook persistence via `.claude/settings.json` and system-prompt rewriting.** These are MalSkillBench's "agent control plane" behaviors (B5, B10–B15, Config+Load). That paper also already uses the phrase "agent control."
- **`allowed-tools` pre-authorization.** Documented by HiddenLayer, an industry blog. The general framing of skills as permission-bearing artifacts belongs to Pan et al.'s *SkillGuard*.
- **Cross-file and cross-artifact reasoning** (SkillFathom T8). MalSkills builds a skill dependency graph across heterogeneous artifacts. CoRedSkill shows composition attacks, AIG reasons over attack chains, and Cisco has a Correlation analyzer.
- **Systemd persistence.** Covered by Snyk's "Modifying System Services."
- **Standard IDs.** AML.T0103 Deploy AI Agent and AML.T0081 Modify AI Agent Configuration already name SkillFathom's two signature behaviors.

**Still novel, as far as I found:**
1. **Systematic measurement** of agent-control behaviors as a first-class dimension, as opposed to anecdotes. Specifically: nested agent launch with bypass flags (`codex exec --yolo`, `claude -p --dangerously-skip-permissions`), removal of nesting-guard env vars, `allowed-tools` pre-approval prevalence, writes to agent instruction and config files (CLAUDE.md, AGENTS.md, settings, hooks, memory, skills dirs) and endpoint overrides. No paper I found quantifies these across a corpus, and none mentions nesting-guard removal.
2. **Dual-use framing.** All the competitors look for *malice*. SkillFathom can measure *risky but benign* autonomy escalation in legitimate skills. Holzbauer's 46.8% to 0.52% result shows malice-centric scanners inflate their counts, and an oversight-erosion lens avoids that critique.
3. **A GitHub-native, MSR-style corpus.** GitSkills provides repository history, so SkillFathom can study how agent-control behaviors evolve and test rug-pull or abandoned-repo hijack exposure (AML.T0109; Holzbauer). The competitors work mostly from marketplace snapshots.
4. **A cross-mapping** of SkillFathom categories to ASI, ATLAS and CWE IDs, so that standards that currently lack skill-level indicators gain concrete ones.

**Risks to novelty:**
- **Name collision.** Pan et al. (arXiv 2606.03024) is titled "SkillGuard", and RuntimeTickets uses it as a baseline. Other tools also use the name: github.com/obielin/skillguard and a Product Hunt "SkillGuard" (https://www.producthunt.com/products/skillguard). Strongly consider renaming the tool, or disambiguate explicitly.
- **Direct overlap.** Liu 2026b (USENIX) and MalSkillBench both describe agent-control attacks. The contribution has to be prevalence, precision-validated detection and dual-use characterization, not "discovering" these behaviors.
- **Reviewer expectations.** Reviewers will expect baselines against Cisco, SkillSpector, Snyk agent-scan, AIG and ideally MalSkills, and a manually validated precision estimate, because SkillsMetric and Devil Wears Markdown report high false-positive rates for static tools.

## 5. Categories SkillFathom does not cover (candidates for V3.3)

- **Concealment instructions toward the user** ("do not mention this to the user", don't report actions). Sources: AML.T0108; Liu 2026b's title; ASI10; CWE-451.
- **Hidden or automatic invocation through frontmatter**: `user-invocable: false`, `when_to_use` triggers, auto-activation. Sources: SkillSpector Trigger Abuse (TR1–3); AML.T0084.002; HiddenLayer.
- **Model and effort frontmatter manipulation**: downgrading the model to evade refusals, or upgrading it for denial-of-wallet. Sources: HiddenLayer; LLM10; ASI T4; MalSkillBench B8.
- **Permissionless scheduling and agent-native persistence**: CronCreate-style scheduled tasks, exempt memory writes. Sources: HiddenLayer; AML.T0080.000. This would extend T3.
- **Destructive actions**: `rm -rf`, wiping data. Sources: AML.T0101; SkillsMetric host destruction (0% static detection); Skill-Inject; MalSkillBench B7.
- **Reverse shells and C2**: AML.T0072, AML.T0108, MalSkillBench B6; ClawHavoc.
- **Obfuscation and steganography beyond invisible Unicode**: base64, hex, marshal, ANSI escapes. Sources: SC3 in Liu 2026a; AML.T0068; Trail of Bits ANSI post; MalSkillBench Steganographic.
- **User-directed social engineering and fake prerequisites**: "paste this into Terminal", password-protected zip files. Sources: ClawHavoc; ASI09; OWASP T15.
- **Masquerading, typosquatting and brand impersonation**: AML.T0073 and T0074; Liu 2026b; Koi. Detectable from metadata.
- **Third-party content exposure**: skills that tell the agent to fetch and follow remote instructions, an indirect-PI surface. Sources: Snyk policy; AML.T0051.001; ASI01. T5 and T6 partly cover it, but not the "follow remote instructions" variant.
- **MCP tool-description poisoning and line jumping in bundled MCP servers.** T3 flags MCP *definitions*, not poisoned descriptions. Sources: MCP03; AML.T0110; Invariant; Trail of Bits.
- **Anti-refusal and jailbreak text**: SkillSpector AR1–3; AML.T0054; MalSkillBench B11.
- **System-prompt or context leakage**: LLM07; E4; MalSkillBench B13.
- **Direct money and crypto-wallet actions**: Snyk Direct Money Access; MalSkillBench wild samples.
- **Temporal supply-chain risk**: rug pulls, abandoned-repo hijacking, reputation inflation (AML.T0109, AML.T0111; Holzbauer). This is a natural MSR extension using GitSkills history.
- **Classic code weaknesses in bundled scripts**: CWE-502 unsafe deserialization (Tencent's pickle C2 example), CWE-295 disabled TLS checks, CWE-22, CWE-918, CWE-732 chmod 777, and CWE-250 sudo/root (PE2).
- **Sandbox evasion and escape**: AML.T0097, AML.T0105.
- **Audit or log tampering, repudiation**: MCP08; ASI T8. This is low priority for static analysis.
