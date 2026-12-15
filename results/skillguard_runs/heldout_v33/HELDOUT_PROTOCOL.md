# Held-out (lockbox) evaluation protocol

*Written and committed before any lockbox output or lockbox skill content was opened for this evaluation (LOCKBOX_POLICY.md rule 4).*

**Frozen tools** (hashes verified by `run_heldout.py freeze`):
- SkillFathom V3.1 `eebc59e7…`;
- SkillFathom V3.2 `c15e43c3…`;
- SkillFathom V3.3.0 `e40dc4dd…`;
- Cisco skill-scanner 2.3.1 and MalSkills static, with outputs produced on 2026-11-23 and sealed.

**V3.3 tuning rule:** V3.3 is not changed after this point. Anything learned from the lockbox goes into a later version and is reported as such.

## Exposure and contamination (reported with every result)

- **Public exposure:** item-level lockbox outputs of V3.1, V3.2, Cisco and MalSkills were publicly readable for about 18 hours on 2026-11-23, and nobody on the team opened them (LOCKBOX_POLICY.md). V3.3 had no lockbox output before this evaluation.
- **Development-data contamination:** `run_heldout.py contam` computes, for every lockbox skill, the maximum SKILL.md 5-gram Jaccard similarity to the 750 open development skills and to all earlier samples. It also flags research-corpus skills. Results are reported for all 250 skills and, as a sensitivity analysis, without near-duplicates (Jaccard ≥ 0.6).

## Units and sampling

| Tool | Alert unit | Sample |
|---|---|---|
| SkillFathom V3.1 / V3.2 / V3.3 | reviewable behavior (V3.1: review priority ≠ none) and, for V3.2/V3.3, chain | census |
| Cisco 2.3.1, full folder + behavioral | security finding (deduplicated on skill, rule, file, line) | census of CRITICAL/HIGH; ≤ 4 per rule otherwise (weights = rule size / sampled) |
| MalSkills static | security-sensitive operation (SSO) | every SSO in skills with a malicious verdict; ≤ 8 per category otherwise (weights) |

- **Identical claims:** the same claim from several SkillFathom versions (same skill, file, line, capability) is one item, credited to each version that makes it.
- **Recall audit:** 45 lockbox skills (18 scripts / 14 supporting / 13 SKILL.md-only), chosen by the sha256 order of `skill_id + 2035`. Each is reviewed in full, independently of any tool output.

## Raters

- **Who:** independent AI raters.
- **What they see:** only the claim text and a redacted source context. Tool names, versions and other raters' labels are hidden; the item→tool key is in `packets_key/` and is never given to raters.
- **Labels:** `detection`, `context_label`, `security_relevance`, `error_type`, `expanded_category`, `evidence_quote`, `reasoning`, `confidence`, as defined in `v33_investigation/assessments/ASSESSMENT_PROTOCOL.md`.
- **Recall-audit raters:** for each audited skill, they list every security-relevant behavior. Each behavior gets `location` (file:line), `description`, `expanded_category` (same list), `security_relevance` (concerning/reviewable/benign), `active_context` (code/instruction/documented_example/metadata/config) and `confidence`. Behaviors are then matched to every tool's alerts within ±3 lines.
- **Status:** all labels are AI-assisted and provisional. A second rater re-labels a stratified 40-item subset for agreement.

## Metrics

- **Per tool:** sampling-weighted share of alerts that are correct; correct with accurate labels; security-relevant; number concerning.
- **Exclusive vs shared:** the same measures for alerts no other tool makes.
- **Recall:** share of audited security-relevant behaviors with a tool alert within ±3 lines, overall and by category.
- **Coverage:** skills flagged out of 250.
- **Runtime:** SkillFathom measured now; Cisco and MalSkills from their run records.
