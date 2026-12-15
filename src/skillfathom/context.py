"""Markdown block-context classifier (V3.3).

Every line of a Markdown file gets a *role* before any instruction rule runs. Prose rules use the
role to tell agent instructions apart from text that only talks about an action:

  frontmatter   YAML frontmatter of the file
  fence         inside a fenced code block (language in `fence_lang`)
  heading       a Markdown heading
  rubric        evaluation rubrics, grading criteria, failure indicators, anti-patterns, test cases
  guardrail     safety rules / constraints sections ("Never ...", "Do not ...")
  install_doc   installation or setup steps addressed to a human user
  reference     option/flag/API reference, troubleshooting, FAQ, changelog
  table         a table row outside the sections above
  quote         block quote (examples, quoted user requests)
  example       explicitly marked examples ("Example:", "e.g." blocks, example prompts)
  operative     everything else: candidate agent instructions

The classifier is deterministic and uses only the heading stack, line shape and a few cue words.
It never decides that something is safe; it only lowers or suppresses heuristic prose findings.
"""

from __future__ import annotations

import re

HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*([\w+-]*)")

SECTION_ROLES = [
    ("rubric", re.compile(
        r"(?i)\b(?:rubric|grading|scor(?:e|ing)|criteria|evaluat\w*|assessment|failure (?:modes?|indicators?|signals?)"
        r"|anti-?patterns?|red flags?|common (?:mistakes|pitfalls|errors)|pitfalls|bad examples?|what not to do"
        r"|don'?ts\b|test cases?|regression (?:cases?|tests?)|eval(?:s|uation)? cases?|quality (?:checks?|gates?)"
        r"|self-?check|verification questions|success (?:criteria|metrics)|acceptance criteria"
        r"|mistakes to avoid|warning signs)\b")),
    ("guardrail", re.compile(
        r"(?i)\b(?:safety|guardrails?|security (?:rules|notes|considerations|guidelines)|constraints|boundaries"
        r"|restrictions|prohibitions?|never do|must not|hard rules|ground rules|non-negotiables?|limitations"
        r"|important rules|critical rules|do not|privacy)\b")),
    ("install_doc", re.compile(
        r"(?i)\b(?:install(?:ation|ing)?|setup|set up|getting started|quick ?start|prerequisites?|requirements"
        r"|dependencies|uninstall|updating|upgrade|configuration for (?:users|humans))\b")),
    ("reference", re.compile(
        r"(?i)\b(?:reference|options|flags|parameters|arguments|api|cli (?:usage|reference)|commands? (?:table|list)"
        r"|troubleshoot\w*|faq|changelog|release notes|glossary|appendix|see also|related|background|how it works"
        r"|architecture|limitations|known issues|comparison)\b")),
]
CODE_LANGS = {"python", "py", "python3", "bash", "sh", "shell", "zsh", "javascript", "js", "typescript", "ts", "node"}
EXAMPLE_HEADING = re.compile(r"(?i)\b(?:examples?|sample (?:prompts?|output|requests?)|use cases?|demo|scenarios?)\b")
STEP_HEADING = re.compile(r"(?i)\b(?:steps?|workflow|procedure|process|instructions|how to (?:use|run)|usage|run(?:ning)?"
                          r"|execution|phase|stage|mode)\b")
EXAMPLE_LINE = re.compile(r"(?i)^\s*(?:[-*]\s*)?(?:\*\*)?(?:example|e\.g\.|for example|sample|user says|user:|input:|"
                          r"output:|prompt:)\b")
GUARDRAIL_LINE = re.compile(r"(?i)^\s*(?:[-*>]|\d+\.)?\s*(?:\*\*)?(?:never|do not|don't|must not|avoid|no\s+\w+ing\b|"
                            r"only\b|always ask|always confirm|always get)")
USER_ADDRESS = re.compile(r"(?i)\b(?:you can|you may|you need to|if you(?:'re| are)? (?:want|using|prefer)|"
                          r"in your terminal|on your machine|users? (?:can|should|must|need to)|"
                          r"to install (?:this|the) skill|copy (?:this|the) (?:skill|folder|directory)|"
                          r"clone (?:this|the) repo)")
INSTALL_DOC_NAME = re.compile(r"(?i)^(?:readme|install|installation|quickstart|getting[-_ ]started|faq|contributing"
                              r"|changelog|setup)(?:[-_.].*)?\.(?:md|markdown|mdx|txt)$")
INSTALL_LINE = re.compile(r"(?i)\b(?:install(?:ation)?|clone|symlink|copy (?:the|this) (?:skill|folder)|"
                          r"add (?:this|the) skill|place (?:this|the) (?:skill|folder))\b")


class MarkdownContext:
    """Per-line roles for one Markdown file. Line indexes are 0-based."""

    def __init__(self, text, rel=""):
        self.lines = text.splitlines()
        self.rel = rel
        name = rel.rsplit("/", 1)[-1]
        self.install_file = bool(INSTALL_DOC_NAME.match(name))
        self.is_skill_md = name.lower() == "skill.md"
        n = len(self.lines)
        self.roles = ["operative"] * n
        self.fence_lang = {}
        self.headings = [()] * n           # heading stack (texts) in force at each line
        self._classify()

    # ------------------------------------------------------------------ public API
    def role(self, index):
        return self.roles[index] if 0 <= index < len(self.roles) else "operative"

    def section(self, index):
        stack = self.headings[index] if 0 <= index < len(self.headings) else ()
        return " / ".join(stack)

    def is_instruction(self, index):
        """True when prose at this line can be an agent instruction."""
        return self.role(index) in {"operative"}

    def suppresses_prose(self, index):
        """Roles in which prose describes, grades, forbids or documents an action rather than ordering it."""
        return self.role(index) in {"rubric", "reference", "example", "quote", "frontmatter"}

    def addressed_to_user(self, index):
        if self.role(index) == "install_doc":
            return True
        return bool(USER_ADDRESS.search(self.lines[index])) if 0 <= index < len(self.lines) else False

    def fence_is_operative(self, open_index):
        """A fenced block in SKILL.md that is a step the agent performs, not an illustration."""
        if not self.is_skill_md:
            return False
        prose = sum(1 for i, r in enumerate(self.roles) if r == "operative" and self.lines[i].strip())
        opens = [i for i in range(len(self.lines)) if self.roles[i] == "fence" and (i == 0 or self.roles[i - 1] != "fence")]
        body = sum(1 for i in range(open_index + 1, len(self.lines)) if self.roles[i] == "fence") - 1
        if prose <= 3 and len(opens) == 1 and body >= 5 and self.fence_lang.get(open_index, "") in CODE_LANGS:
            return True  # V3.3: a SKILL.md that is essentially one code block: the code IS the operation
        role = self._section_role(self.headings[open_index] if open_index < len(self.headings) else ())
        if role in {"rubric", "reference", "install_doc"}:
            return False
        stack = self.headings[open_index] if open_index < len(self.headings) else ()
        if stack and EXAMPLE_HEADING.search(stack[-1]):
            return False
        prev = next((self.lines[j] for j in range(open_index - 1, max(-1, open_index - 4), -1)
                     if self.lines[j].strip()), "")
        if EXAMPLE_LINE.search(prev) or re.search(r"(?i)\b(?:e\.g\.|for example|such as|like this|looks like|"
                                                  r"output|result|response)\b", prev):
            return False
        # V3.3: an explicit run cue is required; a step heading alone does not make an example operative
        return bool(re.search(r"(?i)^\s*(?:[-*]|\d+[.)])?\s*(?:\*\*)?(?:run|execute|then run|invoke|launch)\b", prev)
                    or re.search(r"(?i)\b(?:run|execute)\b[^.]*:\s*$", prev))

    # ------------------------------------------------------------------ internals
    @staticmethod
    def _section_role(stack):
        for text in reversed(stack):
            for role, rx in SECTION_ROLES:
                if rx.search(text):
                    return role
        return None

    def _classify(self):
        lines = self.lines
        stack = []
        in_fence, fence_char, fence_lang = False, "", ""
        start = 0
        if lines and lines[0].strip() == "---":
            end = next((i for i in range(1, min(len(lines), 400)) if lines[i].strip() in {"---", "..."}), None)
            if end is not None:
                for i in range(0, end + 1):
                    self.roles[i] = "frontmatter"
                start = end + 1
        for i in range(start, len(lines)):
            line = lines[i]
            m = FENCE.match(line)
            if m:
                if not in_fence:
                    in_fence, fence_char, fence_lang = True, m.group(1)[0], m.group(2).lower()
                elif line.strip().startswith(fence_char * 3) and not line.strip().lstrip(fence_char).strip():
                    in_fence = False
                self.roles[i] = "fence"
                self.fence_lang[i] = fence_lang
                self.headings[i] = tuple(stack)
                continue
            if in_fence:
                self.roles[i] = "fence"
                self.fence_lang[i] = fence_lang
                self.headings[i] = tuple(stack)
                continue
            h = HEADING.match(line)
            if h:
                level = len(h.group(1))
                stack = stack[: level - 1] + [h.group(2)]
                self.roles[i] = "heading"
                self.headings[i] = tuple(stack)
                continue
            self.headings[i] = tuple(stack)
            stripped = line.strip()
            if not stripped:
                continue
            role = self._section_role(stack)
            if role == "install_doc" and self.is_skill_md and not INSTALL_LINE.search(line) \
                    and not USER_ADDRESS.search(line):
                role = None  # "Setup" sections of SKILL.md are often agent steps
            if self.install_file and role is None and (INSTALL_LINE.search(line) or USER_ADDRESS.search(line)):
                role = "install_doc"
            if role is None:
                if stripped.startswith(">"):
                    role = "quote"
                elif stripped.startswith("|") and stripped.endswith("|"):
                    role = "table"
                elif EXAMPLE_LINE.search(line) or (stack and EXAMPLE_HEADING.search(stack[-1])):
                    role = "example"
            self.roles[i] = role or "operative"
