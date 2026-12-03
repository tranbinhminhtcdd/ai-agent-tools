#!/usr/bin/env python3
"""Regression tests for the public-hygiene gate that every tool in this repository ships.

WHY THESE TESTS EXIST
---------------------
The gate had none, and that is how a real defect stayed invisible: institution-3 is
"Hue " + "University", and references/academic-vietnamese-standard.md contains that name split
across a line break, so the pattern never matched and the gate printed PASS on the exact text it
exists to catch. A gate that a line wrap can beat is worse than no gate, because its PASS is
believed -- and without a test, any future edit could reopen that hole silently.

Each test pins one property that was MEASURED on real repository content, not assumed:

  wrapped tokens are caught    a mention split by a newline is found (the original defect), and so
                               is a secret key split the same way
  the allowlist is narrow      the two scholarly citations pass only in their own files and only
                               while the citation framing sits on the same line
  the allowlist is per-line    an unframed mention appended to an allowed file still fails, so the
                               allowance never degraded into "anything in this file"
  the counts are hand-checked  one fixture trips two patterns; asserting one finding there would
                               have made a correct gate look broken
  byte-code litter is ignored  a test suite run before the gate cannot fail it
  the copies are identical     a drifted gate makes PASS mean something different per tool
  every tool is covered        a tool with no gate is a tool CI never inspects

FORBIDDEN LITERALS ARE CONCATENATED IN THIS FILE TOO. It lives inside a tool directory that the
gate scans, exactly like the gate itself, so an unsplit literal here would fail the very check this
suite is testing. Runtime values are unchanged by the splits.
"""
from __future__ import annotations

import hashlib
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOL_DIR = TESTS_DIR.parent
REPO_ROOT = TOOL_DIR.parents[2]
TOOLS_DIR = REPO_ROOT / "tools"
GATE_NAME = "public_hygiene_check.py"
GATE = TOOL_DIR / "scripts" / GATE_NAME


def _discover_tool_dirs(tools_root: Path) -> list[Path]:
    """Return every package/tool root under tools_root (supporting domain-grouped layouts)."""
    found: list[Path] = []
    for entry in sorted(tools_root.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        if (
            (entry / "SKILL.md").is_file()
            or (entry / "README.md").is_file()
            or (entry / "scripts" / GATE_NAME).is_file()
        ):
            found.append(entry)
        else:
            for sub in sorted(entry.iterdir()):
                if sub.is_dir() and not sub.name.startswith("."):
                    found.append(sub)
    return found

# Concatenated for the reason given in the module docstring.
INSTITUTION_1 = "ĐH" + "SP"
INSTITUTION_3 = "Hue " + "University"
PERSONAL_NAME = "anh " + "Văn"
HOST_USERNAME = "hito" + "kiri"
CODENAME = "ECM-" + "TQAG"
SECRET_KEY = "BEGIN " + "RSA PRIVATE KEY"
FRAMING = "Decision 1418"
# Domains, concatenated for the same reason: this file sits inside a scanned tool
# directory, and the gate now has patterns for both of these hostnames.
SCHOOL_DOMAIN = "dhsphue" + ".edu.vn"
VENUE_DOMAIN = "jos." + "hueuni" + ".edu.vn"
VENUE_DOMAIN_BARE = "hueuni" + ".edu.vn"

CITATION_FILE = "references/academic-vietnamese-standard.md"
WORD_LIMIT_FILE = "references/word-budget-and-rendered-artifact-compliance.md"

# THE GATE IS CANONICAL-ONLY INFRASTRUCTURE, AND tests/ IS NOT.
# ---------------------------------------------------------------------------
# Every tool directory of this repository ships a copy of the gate, but the runtime tree
# (~/.hermes/skills/academic-prose/) ships none, and has no sibling tools/ directory either --
# evidence-first-research and system-one-work-loop have no runtime copy at all. The tests/ folder,
# however, IS part of the runtime tree, so this file can legitimately be executed from a place
# where nothing it inspects exists. Measured rather than assumed: copied into a runtime-shaped
# tree it produced 2 failures and 12 errors out of 14, because REPO_ROOT resolved to the tree's
# grandparent and both GATE and TOOLS_DIR were missing.
#
# So skip, with the reason stated, when the gate is not here. A red runtime suite would be a false
# alarm about content that was never supposed to be there, and a failure everyone learns to ignore
# is worse than a skip. Inside the repository HAS_REPO_GATE is true, so all 14 tests really run --
# which CI proves on every push.
HAS_REPO_GATE = GATE.is_file() and TOOLS_DIR.is_dir()
SKIP_REASON = ("the public-hygiene gate is canonical-only infrastructure: no %s and no %s/ here, "
               "so this suite only runs inside the monorepo" % (GATE_NAME, TOOLS_DIR.name))


def run_gate(tool_dir: Path) -> tuple[int, str]:
    """Run the tool's own copy of the gate as a subprocess, the way CI does."""
    proc = subprocess.run(
        [sys.executable, str(tool_dir / "scripts" / GATE_NAME)],
        capture_output=True,
        text=True,
        timeout=600,
    )
    return proc.returncode, proc.stdout + proc.stderr


def finding_count(output: str) -> int:
    match = re.search(r"FAIL: (\d+) finding", output)
    return int(match.group(1)) if match else 0


def build_tool(files: dict[str, str]) -> str:
    """Create a throwaway tool directory holding a copy of the gate plus the given files.

    Returns the directory path; the caller is inside a TemporaryDirectory context, so nothing is
    left in the repository. Writing fixtures into the repo instead would make the gate scan its own
    test input and the result would depend on file ordering.
    """
    tmp = tempfile.mkdtemp(prefix="hygiene_gate_test_")
    root = Path(tmp)
    (root / "scripts").mkdir()
    shutil.copy2(GATE, root / "scripts" / GATE_NAME)
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return tmp


@unittest.skipUnless(HAS_REPO_GATE, SKIP_REASON)
class TestWrappedTokensAreCaught(unittest.TestCase):
    """The defect that motivated this suite: a line break used to defeat every literal pattern."""

    def test_institution_name_split_by_newline_is_caught(self) -> None:
        tmp = build_tool({"notes.md": "Written at " + INSTITUTION_3.replace(" ", "\n") + " by us.\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("institution-3", out)
            self.assertGreaterEqual(finding_count(out), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_secret_key_split_by_newline_is_caught(self) -> None:
        tmp = build_tool({"notes.md": SECRET_KEY.replace(" ", "\n", 1) + "\nabc\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("secret-key", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_unwrapped_tokens_are_still_caught(self) -> None:
        """Normalisation must not weaken the ordinary case."""
        tmp = build_tool({
            "a.md": "gửi " + PERSONAL_NAME + " nhé\n",
            "b.md": "path /home/" + HOST_USERNAME + "/x\n",
            "c.md": "repo " + CODENAME + "\n",
        })
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            for label in ("personal-name", "host-username", "codename-4"):
                self.assertIn(label, out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_clean_content_still_passes(self) -> None:
        tmp = build_tool({"a.md": "mọi thứ sạch sẽ, không có gì riêng tư\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, out)
            self.assertIn("PASS", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(HAS_REPO_GATE, SKIP_REASON)
class TestAllowlistIsNarrow(unittest.TestCase):
    """The two scholarly citations are kept as evidence; the allowance must not grow beyond them."""

    def setUp(self) -> None:
        self.real = (TOOL_DIR / CITATION_FILE).read_text(encoding="utf-8")
        # Guard against the suite going vacuous: if the reference is ever reworded so the citation
        # disappears, these tests would pass while asserting nothing. Fail loudly instead.
        self.assertIn(FRAMING, self.real,
                      "citation framing gone from %s -- update this suite" % CITATION_FILE)
        self.assertIn(INSTITUTION_1, self.real)

    def test_real_tool_directory_passes_with_both_citations_present(self) -> None:
        rc, out = run_gate(TOOL_DIR)
        self.assertEqual(rc, 0, out)
        # The second allowlisted citation moved out with the artifact-side reference it belonged
        # to; guard instead that the surviving one is still present, so the suite cannot go vacuous.
        standard = (TOOL_DIR / CITATION_FILE).read_text(encoding="utf-8")
        self.assertIn(INSTITUTION_1, standard,
                      "citation gone from %s -- update this suite" % CITATION_FILE)

    def test_removing_the_citation_framing_makes_the_real_file_fail(self) -> None:
        mutated = self.real.replace(FRAMING + "/", "Decision /", 1)
        self.assertNotIn(FRAMING, mutated)
        tmp = build_tool({CITATION_FILE: mutated})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("institution-1", out)
            # Both institution patterns sit in that one sentence, so both must fire: counted by
            # hand. Asserting 1 here would make a correct gate look broken.
            self.assertGreaterEqual(finding_count(out), 2)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_unframed_mention_appended_to_an_allowed_file_still_fails(self) -> None:
        """Proves the context check is per LINE, not per file."""
        mutated = self.real.rstrip("\n") + (
            "\n\nA separate note: the " + INSTITUTION_1 + " committee reviewed this draft.\n"
        )
        tmp = build_tool({CITATION_FILE: mutated})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("institution-1", out)
            self.assertIn("committee reviewed this draft", out)
            # The framed citation on its own line is still allowed, so exactly the appended one
            # is reported.
            self.assertEqual(finding_count(out), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_same_text_in_a_different_file_fails(self) -> None:
        """The allowance is bound to the file the citation actually lives in."""
        content = FRAMING + "/QĐ-" + INSTITUTION_1 + " at " + INSTITUTION_3 + ".\n"
        tmp = build_tool({"references/other.md": content})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("institution-1", out)
            self.assertIn("institution-3", out)
            self.assertEqual(finding_count(out), 2)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(HAS_REPO_GATE, SKIP_REASON)
class TestByteCodeLitterIsIgnored(unittest.TestCase):
    """README's validation block runs test suites before the gate; their caches must not fail it."""

    def test_pycache_and_pyc_are_skipped(self) -> None:
        tmp = build_tool({"a.md": "sạch\n"})
        try:
            root = Path(tmp)
            cache = root / "scripts" / "__pycache__"
            cache.mkdir(parents=True, exist_ok=True)
            (cache / "mod.cpython-312.pyc").write_bytes(b"\x00\x01\x02\x03undecodable")
            (root / "loose.cpython-312.pyc").write_bytes(b"\x00\xffundecodable")
            rc, out = run_gate(root)
            self.assertEqual(rc, 0, out)
            self.assertNotIn("binary-file", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_a_real_binary_is_still_reported(self) -> None:
        """Skipping caches must not disable the binary check for anything else."""
        tmp = build_tool({"a.md": "sạch\n"})
        try:
            root = Path(tmp)
            (root / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x01")
            rc, out = run_gate(root)
            self.assertEqual(rc, 1, out)
            self.assertIn("binary-file", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(HAS_REPO_GATE, SKIP_REASON)
class TestGateCoverageAcrossTheRepository(unittest.TestCase):
    def test_every_tool_ships_a_gate(self) -> None:
        tools = _discover_tool_dirs(TOOLS_DIR)
        self.assertTrue(tools, "no tool directories found at %s" % TOOLS_DIR)
        missing = [
            t.relative_to(TOOLS_DIR).as_posix()
            for t in tools
            if not (t / "scripts" / GATE_NAME).is_file()
        ]
        self.assertEqual(missing, [],
                         "a tool with no gate is a tool CI never inspects: %s" % missing)

    def test_all_copies_are_byte_identical(self) -> None:
        gates = sorted(
            p for p in TOOLS_DIR.rglob("scripts/" + GATE_NAME)
            if "__pycache__" not in p.parts
        )
        digests = {
            p.relative_to(TOOLS_DIR).parent.parent.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in gates
        }
        self.assertGreaterEqual(len(digests), 2)
        self.assertEqual(len(set(digests.values())), 1,
                         "gate copies drifted; PASS would mean something different per tool: %s"
                         % {k: v[:12] for k, v in digests.items()})

    def test_gate_does_not_flag_itself(self) -> None:
        tmp = build_tool({})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_gate_leaves_no_litter_in_the_repository(self) -> None:
        """Running the whole suite must not dirty the tree it is testing."""
        before = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "status", "--porcelain", "-uall"],
            capture_output=True, text=True, check=True,
        ).stdout
        run_gate(TOOL_DIR)
        after = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "status", "--porcelain", "-uall"],
            capture_output=True, text=True, check=True,
        ).stdout
        self.assertEqual(before, after, "running the gate changed the working tree")


@unittest.skipUnless(HAS_REPO_GATE, SKIP_REASON)
class TestDomainPatternsAreCaught(unittest.TestCase):
    """Hostnames identify an employer or a submission target as precisely as names do.

    A name-only pattern list left the strongest identifier uncovered: six domain
    occurrences shipped across two tools while every gate printed PASS. These tests
    pin both domain patterns, including the bare-journal form and the realistic
    hard-wrap case, plus the one wrap shape that CANNOT be caught -- recorded as a
    known limit so it is documented rather than discovered again as a false alarm.
    """

    def test_school_domain_is_caught(self) -> None:
        tmp = build_tool({"notes.md": "Tra cứu tại " + SCHOOL_DOMAIN + "/huong-dan.\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("institution-7", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_journal_domain_with_subdomain_is_caught(self) -> None:
        tmp = build_tool({"notes.md": "Search " + VENUE_DOMAIN + " for each term.\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("venue-1", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_journal_domain_without_subdomain_is_caught(self) -> None:
        """The optional (?:jos\\.)? group must not narrow the pattern to one host."""
        tmp = build_tool({"notes.md": "Portal cấp trên (" + VENUE_DOMAIN_BARE + ") cho HTML tĩnh.\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("venue-1", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_journal_domain_split_at_the_subdomain_dot_is_caught(self) -> None:
        """Hard-wrapped prose can break a URL at a dot; the pattern must survive it.

        normalise() collapses the newline to one space, so this case passes only
        because the subdomain group is optional: the bare domain still matches on
        the second line. Measured, and the reason that group exists.
        """
        tmp = build_tool({"notes.md": "Search jos.\n" + VENUE_DOMAIN_BARE + " for terms.\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, out)
            self.assertIn("venue-1", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_domain_split_mid_token_is_a_known_limit(self) -> None:
        """Pinned as a limit, NOT as a pass: do not "fix" this by relaxing normalise.

        normalise() collapses whitespace to a single space; it never deletes it. A
        domain has no internal space, so a break inside the hostname leaves
        "dhsph ue.edu.vn" in the normalised text and a spaceless pattern cannot match.
        No wrapping convention produces this shape -- markdown and hand wrapping break
        at whitespace -- so the gate stays correct and the expectation would be
        impossible. A mutation suite that asserted a catch here reported a false
        failure; the assertion is inverted on purpose so that anyone who later
        deletes whitespace in normalise() sees this test change meaning.
        """
        split = SCHOOL_DOMAIN[:5] + "\n" + SCHOOL_DOMAIN[5:]
        tmp = build_tool({"notes.md": "Tra cứu tại " + split + "/mau.\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, out)
            self.assertIn("PASS", out)
            self.assertNotIn("institution-7", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_a_generic_descriptor_is_not_caught(self) -> None:
        """The sanitised replacement used in the references must stay legal."""
        tmp = build_tool({"notes.md": "<venue-site> search \"thực nghiệm\" -> 20 articles\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, out)
            self.assertIn("PASS", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(HAS_REPO_GATE, SKIP_REASON)
class TestSeparatorVariantsAndDescriptorCollisions(unittest.TestCase):
    """Two properties that pull in opposite directions, both measured on real content.

    A token whose canonical form carries a hyphen also ships with an en dash, an
    underscore or no separator at all -- 15 of 69 identifier occurrences in one tool
    used U+2013 and were invisible to every hyphen-built pattern. So separator
    flexibility is required.

    It also cannot be applied blindly. One project's codename and its APPROVED
    descriptor used to be the same string modulo case and separator, so a
    separator-flexible pattern for that token flagged 36 occurrences of legitimate
    prose -- measured. The resolution was NOT a cleverer pattern, because none exists:
    two strings differing only by case and separator cannot be told apart by a boundary
    or a case rule. The descriptor was renamed, and only then was the pattern
    strengthened. This suite pins both halves of that outcome: every variant of the
    codename must now be caught, and every approved descriptor must stay legal.
    """

    # Concatenated for the reason given in the module docstring.
    CODENAME_A = "CAW" + "-" + "VoU"
    CODENAME_B = "RA" + "BS"
    CODENAME_C_GLUED = "Probe" + "Transmit"
    CODENAME_C_LEFT = "Probe"                           # halves, for separator variants
    CODENAME_C_RIGHT = "Transmit"
    CODENAME_C_OLD_DESCRIPTOR = "probe" + "-transmit"   # renamed away; must now be caught
    CODENAME_C_DESCRIPTOR = "IoT" + "-scheduling"       # the approved descriptor today
    CODENAME_D = "ECM" + "-" + "TQAG"
    CODENAME_E = "ST" + "AIS"
    ABBREV_FUNDER = "DH" + "H"
    ABBREV_INSTITUTE = "HO" + "EIT"

    EN_DASH = "\u2013"
    EM_DASH = "\u2014"

    def test_every_separator_variant_of_a_hyphenated_codename_is_caught(self) -> None:
        left, right = self.CODENAME_D.split("-")
        for sep_name, sep in [("hyphen", "-"), ("en dash", self.EN_DASH),
                              ("em dash", self.EM_DASH), ("underscore", "_"),
                              ("space", " "), ("none", "")]:
            with self.subTest(separator=sep_name):
                tmp = build_tool({"notes.md": f"the {left}{sep}{right} protocol\n"})
                try:
                    rc, out = run_gate(Path(tmp))
                    self.assertEqual(rc, 1, f"{sep_name} variant not caught: {out}")
                    self.assertIn("codename-4", out)
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)

    def test_underscore_joined_path_forms_are_caught(self) -> None:
        """`\\b` does not bound an underscore, which is why these used to pass."""
        cases = {
            "codename-2": [f"{self.CODENAME_B}_summary.csv",
                           f"run_{self.CODENAME_B}_adaptive_bandwidth.py",
                           f"/tmp/{self.CODENAME_B.lower()}_venv"],
            "codename-5": [f"bài bandwidth-scheduling_{self.CODENAME_E}_clean/"],
            "codename-1": [f"{self.CODENAME_A.replace('-', '_')}_main.pdf"],
        }
        for label, texts in cases.items():
            for t in texts:
                with self.subTest(label=label, text=t):
                    tmp = build_tool({"notes.md": f"path {t}\n"})
                    try:
                        rc, out = run_gate(Path(tmp))
                        self.assertEqual(rc, 1, out)
                        self.assertIn(label, out)
                    finally:
                        shutil.rmtree(tmp, ignore_errors=True)

    def test_lowercase_and_compound_forms_of_an_abbreviation_are_caught(self) -> None:
        """A boundary assertion cannot see these, which is why they are substrings."""
        for text in (f"project code {self.ABBREV_FUNDER}2026",
                     f"TM{self.ABBREV_FUNDER}",
                     f"\\logo{self.ABBREV_FUNDER}" + "{0.6cm}",
                     f"\\definecolor{{{self.ABBREV_INSTITUTE}Blue}}"):
            with self.subTest(text=text):
                tmp = build_tool({"notes.md": text + "\n"})
                try:
                    rc, out = run_gate(Path(tmp))
                    self.assertEqual(rc, 1, out)
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)

    def test_ordinary_words_containing_a_codename_are_not_caught(self) -> None:
        """A plain substring pattern would flag all of these forever."""
        clean = ["He grabs the cable", "the crabs were boiled", "drabs of paint",
                 "arabs and arabic text", "The subrabs module",
                 "the dhh gene in zebrafish", "cdhh protocol variant"]
        tmp = build_tool({f"n{i}.md": s + "\n" for i, s in enumerate(clean)})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, out)
            self.assertIn("PASS", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_vietnamese_words_ending_in_the_vocative_are_not_caught(self) -> None:
        """`\\b` and LETTER_BOUNDARY are both wrong for a Vietnamese token.

        Measured regression: the personal-name pattern matched INSIDE ordinary legal
        terms such as định danh văn bản quy phạm (identify the governing document) and
        thành danh văn hiến, because once case is folded the tail of those words reads
        exactly like the vocative. A reference file quoting the term failed the gate
        forever, and the only way to pass was to delete correct prose. The pattern now
        carries a boundary that also excludes precomposed Latin letters with
        diacritics. These literals are deliberately written out, not concatenated: this
        file sits inside the scanned tool directory, so the suite is self-guarding — if
        the boundary is ever dropped, the real-directory test fails too. Any prose here
        must keep the token glued inside a longer word, or the gate flags this file.
        """
        clean = [
            "không định danh văn bản quy phạm và khai báo chuẩn đầu ra",
            "hồ sơ thiếu định danh văn bản quy phạm kèm vị trí trích nguồn",
            "đoạn nguồn không định danh văn bản quy phạm",
            "một văn bản thành danh văn hiến của triều Nguyễn",
            "yêu cầu định danh văn bản áp dụng",
        ]
        tmp = build_tool({f"vn{i}.md": s + "\n" for i, s in enumerate(clean)})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, out)
            self.assertIn("PASS", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

        # the real vocative must still be caught, in both cases and across a line break
        for leak in ("đã nhờ " + PERSONAL_NAME + " soát lại",
                     "gửi " + PERSONAL_NAME.upper() + " giúp em",
                     "nhờ anh\n" + "Văn xem lại"):
            with self.subTest(leak=leak.replace("\n", " ")):
                tmp = build_tool({"leak.md": leak + "\n"})
                try:
                    rc, out = run_gate(Path(tmp))
                    self.assertEqual(rc, 1, out)
                    self.assertIn("personal-name", out)
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)

    def test_the_old_colliding_descriptor_is_now_caught_and_the_new_one_is_legal(self) -> None:
        """The collision was resolved by RENAMING, then the pattern was strengthened.

        Pinned so neither half can silently regress. This project's descriptor used to
        be the codename modulo case+separator, so codename-3 had to stay glued and
        case-sensitive and 36 prose occurrences went unguarded. The descriptor was
        renamed to the wording the project's own reference file already used, and only
        then was the pattern made separator-flexible. So: the OLD descriptor is now just
        another surface form of the codename and must be caught; the NEW descriptor must
        stay legal; and every separator variant of the codename must be caught.
        """
        # the OLD descriptor must now be caught -- it is the codename in hyphen form
        tmp = build_tool({"notes.md": f"dùng lại venv của bài {self.CODENAME_C_OLD_DESCRIPTOR}\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 1, f"old descriptor must now be caught: {out}")
            self.assertIn("codename-3", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        # every separator variant of the codename, both the glued form and split forms
        for sep in ("-", "_", " ", "", self.EN_DASH, self.EM_DASH):
            with self.subTest(separator=sep or "none"):
                tmp = build_tool({"notes.md":
                                  f"pipeline {self.CODENAME_C_LEFT}{sep}{self.CODENAME_C_RIGHT}\n"})
                try:
                    rc, out = run_gate(Path(tmp))
                    self.assertEqual(rc, 1, f"{sep!r} variant not caught: {out}")
                    self.assertIn("codename-3", out)
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
        # the NEW approved descriptor must stay legal
        tmp = build_tool({"notes.md": f"dùng lại venv của bài {self.CODENAME_C_DESCRIPTOR}\n"})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, out)
            self.assertIn("PASS", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_ordinary_iot_prose_with_probe_and_transmit_is_not_caught(self) -> None:
        """Why codename-3 is the ONE joined token that needs a letter boundary.

        `Probe` and `Transmit` are both common English words, and this project's domain
        is IoT sensing, so "probe transmitter", "probe transmits", "probe transmitted",
        "probe transmitting" and "subprobe" are ordinary technical prose. A bare
        SEP-joined pattern -- the form used for codename-1/-4/-6, whose tokens are not
        English words -- flagged 5 of these, measured. The boundary at the end rejects
        the inflected and compound forms; at the start it rejects "subprobe". The other
        codenames need no boundary because no ordinary English word contains them.
        """
        clean = ["the probe transmitter was recalibrated",
                 "each probe transmits once per second",
                 "the probe transmitted a burst",
                 "a probe transmitting at 30 Hz",
                 "subprobe transmit path",
                 "we probe transmission losses"]
        tmp = build_tool({f"iot{i}.md": s + "\n" for i, s in enumerate(clean)})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, f"ordinary IoT prose flagged: {out}")
            self.assertIn("PASS", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_the_three_non_colliding_descriptors_are_not_caught(self) -> None:
        """These projects' descriptors are different strings from their codenames,
        so separator flexibility is safe for them and must not regress."""
        clean = ["bài bandwidth-scheduling", "bài AoI-greenhouse", "bài TQA-generation",
                 "<project>_summary.csv", "https://<conf>.vn",
                 "\\logo<inst>{0.6cm}", "<funder>2025-19-07", "<inst>Blue"]
        tmp = build_tool({f"d{i}.md": s + "\n" for i, s in enumerate(clean)})
        try:
            rc, out = run_gate(Path(tmp))
            self.assertEqual(rc, 0, out)
            self.assertIn("PASS", out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def load_gate_module():
    """Import the gate in-process to inspect FORBIDDEN itself, not just its verdict."""
    spec = importlib.util.spec_from_file_location("phc_under_test", GATE)
    assert spec is not None and spec.loader is not None, "gate did not load"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(HAS_REPO_GATE, SKIP_REASON)
class TestEveryPatternIsAlive(unittest.TestCase):
    """A dead pattern prints PASS on the exact leak it exists to catch.

    Measured defect: five FORBIDDEN entries concatenated a NON-raw string half
    ("BS\\b" is backspace 0x08, not a word boundary), so the compiled pattern
    could never match anything -- including two codenames and an institution
    pattern whose real leaks were sitting in shipped files while the gate
    reported PASS. The wrapped-token suite proved a line break cannot defeat a
    LIVE pattern; this suite proves every pattern is live in the first place.
    One probe per label makes the whole inventory self-checking: a pattern that
    stops matching its canonical token fails here instead of failing silently.
    """

    def setUp(self) -> None:
        self.patterns = dict(load_gate_module().FORBIDDEN)

    def test_no_compiled_pattern_contains_a_backspace(self) -> None:
        for label, pat in self.patterns.items():
            with self.subTest(label=label):
                self.assertNotIn(
                    chr(8), pat.pattern,
                    "compiled pattern contains literal backspace 0x08: a non-raw "
                    "string half turned \\b into a control character, so this "
                    "pattern can never match and its gate verdict is worthless",
                )

    def test_every_pattern_matches_its_canonical_probe(self) -> None:
        # Probes are concatenated for the reason given in the module docstring:
        # this file lives inside the scanned tool directory.
        probes = {
            "personal-name": "đã nhờ " + PERSONAL_NAME + " soát lại",
            "host-username": "clone vào /home/" + HOST_USERNAME + "/repos",
            "old-skill-name": "xem skill anh-van-" + "research-workflow",
            "internal-path": "dữ liệu nằm ở /media/" + "SAS/Research",
            "codename-1": "bản " + "CAW-" + "VoU chưa công bố",
            "codename-2": "trong phiên " + "RA" + "BS trước",
            "codename-3": "pipeline " + "Probe" + "Transmit",
            "codename-4": "bài " + CODENAME,
            "codename-5": "thư mục " + "ST" + "AIS đang chạy",
            "codename-6": "dự án " + "Mekong-" + "Trace",
            "codename-7": "bộ dữ liệu " + "HO" + "EIT-" + "LegalQA",
            "institution-1": "trường " + INSTITUTION_1,
            "institution-2": "Đại học " + "Huế thông báo",
            "institution-3": INSTITUTION_3 + " press",
            "institution-4": "mã tài trợ DH" + "H",
            "institution-5": "viện " + "HO" + "EIT",
            "institution-6": "campus " + "Thu " + "Dau Mot",
            # domain probes are split the same way the gate splits its patterns:
            # this file sits inside a scanned tool directory.
            "institution-7": "tệp hướng dẫn ở " + "dhsphue" + ".edu.vn",
            "venue-1": "tra cứu tại " + "jos." + "hueuni" + ".edu.vn",
            "secret-token": "token " + "ghp_" + "A1b2C3d4E5f6G7h8I9j0",
            "secret-key": SECRET_KEY,
            "placeholder": "kết quả\x00cũ",
        }
        self.assertEqual(
            set(probes), set(self.patterns),
            "probe inventory and FORBIDDEN diverged: every label needs a probe, "
            "and a probe without a label tests nothing",
        )
        for label, probe in probes.items():
            with self.subTest(label=label):
                self.assertIsNotNone(
                    self.patterns[label].search(probe),
                    f"{label} does not match its canonical probe -- the pattern is "
                    "dead and the gate would print PASS over this leak",
                )


@unittest.skipUnless(HAS_REPO_GATE, SKIP_REASON)
class TestInternalPointersResolve(unittest.TestCase):
    """Every path a SKILL.md uses to point at its own files must exist.

    WHY THIS LIVES HERE RATHER THAN IN A GATE-SIDE CHECK: the gate reads file CONTENT
    for identity leaks; a broken pointer is a structural defect, a different concern.
    And it must run for tools CI does not otherwise test -- measured, CI runs
    ``unittest discover`` only for this tool and for ppt-master-officecli, while five
    tools get a gate run and a py_compile and nothing else. This suite is the only
    permanent check those five get, so a cross-tool assertion placed here is enforced
    and the same assertion placed in an untested tool would not be.

    WHY THE DISTINCTION BETWEEN POINTER AND QUOTED PATH MATTERS: a SKILL.md names its
    own references (``references/x.md``) AND quotes paths from the user's project as
    illustration (``Libs/settings.tex``, a glob like ``sections/*.tex``,
    ``docs/negative_result_*.md``). The second kind was never expected to resolve here.
    A first version of this check resolved every path-like token against the tool
    directory and reported six missing paths -- all six were quotes or globs, i.e.
    false positives. The mechanical separator is the first path segment: a pointer to a
    file this skill ships necessarily starts with a directory the skill has.

    The trigger was real, not hypothetical: 17 reference files were renamed by ``git
    mv`` in evidence-first-research, and five cross-references in its SKILL.md were
    updated in the same commit. A stale pointer there fails silently at read time, and
    nothing in that tool's CI path would have noticed.
    """

    MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
    CODE_PATH = re.compile(r"`([^`\n]+)`")
    SUFFIXES = (".md", ".py", ".json", ".yaml", ".yml", ".csv", ".txt", ".sh",
                ".tex", ".docx", ".pdf", ".toml", ".ipynb")
    # '#' is an in-page anchor, never a file. '*' is a glob: no single entry can
    # satisfy it, so treating it as missing is a defect in the checker.
    NOT_A_PATH = ("http://", "https://", "mailto:", "git@", "<", ">", "$(", "${",
                  "|", "&&", " ", "->", "..", "#", "*")

    def _is_internal(self, tool: Path, token: str) -> bool:
        head = token.split("/", 1)[0]
        return bool(head) and (tool / head).exists()

    def _internal_pointers(self, tool: Path, text: str) -> set[str]:
        tokens = [m.group(1) for m in self.MD_LINK.finditer(text)]
        tokens += [m.group(1).strip() for m in self.CODE_PATH.finditer(text)]
        out = set()
        for tok in tokens:
            if tok.startswith(("/", "~")):
                continue
            if any(s in tok for s in self.NOT_A_PATH):
                continue
            if "/" not in tok or not tok.endswith(self.SUFFIXES):
                continue
            if self._is_internal(tool, tok):
                out.add(tok)
        return out

    def test_every_internal_pointer_in_every_skill_resolves(self) -> None:
        skills = sorted(
            p for p in TOOLS_DIR.rglob("SKILL.md")
            if not any(part in p.parts for part in ("tests", "evals", "fixtures"))
        )
        self.assertGreaterEqual(len(skills), 2, "expected several tools to check")
        checked = 0
        for sk in skills:
            tool = sk.parent
            text = sk.read_text(encoding="utf-8")
            pointers = self._internal_pointers(tool, text)
            checked += len(pointers)
            missing = sorted(t for t in pointers if not (tool / t).exists())
            with self.subTest(tool=tool.relative_to(TOOLS_DIR).as_posix()):
                self.assertEqual(
                    missing, [],
                    f"{tool.relative_to(TOOLS_DIR).as_posix()}/SKILL.md points at files that do not exist; a stale "
                    "pointer fails silently at read time and CI does not otherwise "
                    "check this tool",
                )
        self.assertGreater(checked, 100,
                           f"only {checked} pointers examined -- the extractor is not "
                           "finding the references, so this test would pass vacuously")

    def test_the_extractor_would_notice_a_broken_pointer(self) -> None:
        """Prove the check above is not vacuous: break one pointer and see it reported."""
        sk = sorted(
            p for p in TOOLS_DIR.rglob("SKILL.md")
            if not any(part in p.parts for part in ("tests", "evals", "fixtures"))
        )[0]
        tool = sk.parent
        pointers = sorted(self._internal_pointers(tool, sk.read_text(encoding="utf-8")))
        self.assertTrue(pointers, f"no pointers found in {tool.name}/SKILL.md to mutate")
        victim = pointers[0]
        broken = victim.replace(".md", "-DOES-NOT-EXIST.md")
        text = sk.read_text(encoding="utf-8").replace(victim, broken, 1)
        found = self._internal_pointers(tool, text)
        self.assertIn(broken, found,
                      "the extractor did not even see the mutated pointer, so the "
                      "resolve test above could not have caught it")
        self.assertFalse((tool / broken).exists(), "fixture assumption violated")


if __name__ == "__main__":
    unittest.main(verbosity=2)
