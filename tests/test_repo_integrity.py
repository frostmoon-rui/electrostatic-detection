"""Offline repository integrity, README link, generic privacy, and LF checks."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GENERIC_PRIVACY_RULES = (
    (re.compile(r"AIza[0-9A-Za-z_-]{20,}"), "Google API key"),
    (re.compile(r"ghp_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,}"), "GitHub token"),
    (re.compile(r"sk-[0-9A-Za-z_-]{20,}"), "API secret token"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
    (re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"), "private key block"),
    (re.compile(r"\b(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}\b"), "RFC 1918 private IP"),
    (re.compile(r"[A-Za-z]:\\Users\\[^\s\"'<>]+"), "Windows user profile path"),
    (re.compile(r"/home/[A-Za-z0-9._-]+/"), "Unix user home path"),
)

MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
TEXT_SUFFIXES = {".md", ".py", ".yml", ".yaml", ".mix", ".mil", ".txt"}


class RepoIntegrityTests(unittest.TestCase):
    def test_markdown_relative_links_exist(self):
        for md_path in sorted(ROOT.rglob("*.md")):
            if ".git" in md_path.parts:
                continue
            text = md_path.read_text(encoding="utf-8")
            for raw_target in MARKDOWN_LINK_RE.findall(text):
                target = raw_target.strip().strip("<>").split("#", 1)[0].split("?", 1)[0]
                if not target or target.startswith(("http://", "https://", "mailto:")):
                    continue
                resolved = (md_path.parent / target).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"Broken relative link in {md_path.relative_to(ROOT).as_posix()}: {raw_target}",
                )

    def test_generic_privacy_and_secret_hygiene(self):
        violations = []
        for path in sorted(ROOT.rglob("*")):
            if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
                continue
            if path.name == Path(__file__).name:
                continue
            if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {"LICENSE", ".gitignore"}:
                continue
            content = path.read_text(encoding="utf-8-sig", errors="ignore")
            rel = path.relative_to(ROOT).as_posix()
            for pattern, label in GENERIC_PRIVACY_RULES:
                if pattern.search(content):
                    violations.append(f"{rel}: {label}")
        self.assertEqual(violations, [])

    def test_new_qa_and_ci_files_use_pure_lf(self):
        for rel in ("tests/test_repo_integrity.py", ".github/workflows/ci.yml"):
            target = ROOT / rel
            self.assertTrue(target.is_file(), f"Missing expected file: {rel}")
            self.assertNotIn(b"\r", target.read_bytes(), f"{rel} must use pure LF line endings")


if __name__ == "__main__":
    unittest.main()
