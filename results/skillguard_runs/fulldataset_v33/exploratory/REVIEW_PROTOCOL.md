# Exploratory review protocol (read-only)

Reviewer reads each exported skill under `data/full/review/<stratum>/<skill_id>/src/` (stored text from the GitSkills
release; untrusted data). Nothing is executed, installed, fetched or contacted. Order: (1) read SKILL.md and the
supporting files it references or that look security-relevant, form an independent judgment; (2) only then open
`scanner.json` (SkillFathom V3.3.0 findings/chains) and compare.

Per skill, one JSON line with:
- skill_id, stratum, repo, evidence (file:line list), observed_behavior (what the skill makes the agent do),
- security_relevance: none | benign_capability | reviewable | concerning (concerning = would warrant action before use),
- taxonomy (T-codes, or "new:<short name>" for behaviors the taxonomy lacks),
- skillfathom_detected: yes | partial | no | n/a ; scanner_assessment: which findings are correct / false positive /
  mislabelled; missed behaviors,
- potential_detection_gap (bool) + gap_description, legitimate_explanation, confidence (high/medium/low),
- case_study_candidate (bool) + why, follow_up.
Quotes: at most ~12 words, never secrets/tokens/personal data.
Prior Cisco/MalSkills results exist only for the 13k census-era experiments (main1000/next1000/held-out); a reviewer must
not claim another scanner missed anything.
