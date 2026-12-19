"""Verification tests for Tram's Week 9 Data Storytelling deliverables (vi & en)."""

from __future__ import annotations

import hashlib
from pathlib import Path
import unittest

import pandas as pd

STORY_DIR = Path("reports/storytelling")
FIG_DIR = STORY_DIR / "figures"
EXPECTED_FIGS = {
    "fig1_scale_and_coverage.png",
    "fig2_baselines_and_ablation.png",
    "fig3_cross_cohort_lr_vs_hgb.png",
    "fig4_history_rule_check.png",
    "fig5_rare_class_dissolve_errors.png",
}


class TestStorytellingArtifacts(unittest.TestCase):
    def test_storytelling_documents_and_figures_exist(self):
        self.assertTrue((STORY_DIR / "storytelling_vi.md").exists())
        self.assertTrue((STORY_DIR / "storytelling_vi.pdf").exists())
        self.assertTrue((STORY_DIR / "storytelling_vi.docx").exists())
        self.assertTrue((STORY_DIR / "storytelling_en.md").exists())
        self.assertTrue((STORY_DIR / "storytelling_en.pdf").exists())
        self.assertTrue((STORY_DIR / "storytelling_en.docx").exists())
        self.assertTrue((STORY_DIR / "message_evidence_table.csv").exists())
        self.assertFalse((STORY_DIR / "DATA_STORYTELLING_TRAM.md").exists())
        self.assertEqual(list((STORY_DIR / "figures").glob("fig*.png")), [])

        for lang in ("vi", "en"):
            lang_dir = FIG_DIR / lang
            self.assertTrue((lang_dir / "SHA256SUMS.txt").exists(), f"Missing SHA256SUMS.txt in {lang}")
            actual_figs = {p.name for p in lang_dir.glob("*.png")}
            self.assertEqual(actual_figs, EXPECTED_FIGS, f"Figure mismatch in {lang}")

    def test_figure_checksums_match_for_both_languages(self):
        for lang in ("vi", "en"):
            lang_dir = FIG_DIR / lang
            for line in (lang_dir / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                expected, fname = line.split("  ", 1)
                actual = hashlib.sha256((lang_dir / fname).read_bytes()).hexdigest().lower()
                self.assertEqual(actual, expected.lower(), f"SHA-256 mismatch for {lang}/{fname}")

    def test_message_evidence_provenance_paths_exist(self):
        df = pd.read_csv(STORY_DIR / "message_evidence_table.csv")
        self.assertEqual(len(df), 6)
        for _, row in df.iterrows():
            fig = str(row["figure_ref"]).strip()
            for lang in ("vi", "en"):
                self.assertTrue((FIG_DIR / lang / fig).exists(), f"Missing figure {lang}/{fig}")
            for raw_src in str(row["source_file"]).split(";"):
                src = raw_src.strip()
                self.assertTrue(src.startswith(("reports/", "docs/")), f"Unrooted source path {src}")
                self.assertTrue(Path(src).exists(), f"Missing source path {src}")

    def test_vi_and_en_storytelling_parity_and_numbers(self):
        overall = pd.read_csv("reports/tables/report-evidence-closure/overall.csv")
        contrasts = pd.read_csv("reports/tables/report-evidence-closure/cohort_contrasts.csv")
        full = contrasts[contrasts["cohort"] == "full-study"].set_index("reference")

        for lang, fname in (("vi", "storytelling_vi.md"), ("en", "storytelling_en.md")):
            text = (STORY_DIR / fname).read_text(encoding="utf-8")
            self.assertNotIn("file://", text, f"Local file URI found in {fname}")
            self.assertNotIn("d:/", text.lower(), f"Absolute local path found in {fname}")
            for model in ("hier_lr_dynamic", "hier_hgb_dynamic", "flat_lr_dynamic", "A_flat_matched"):
                score = overall.loc[overall["model"] == model, "macro_f1"].mean()
                dot = f"{score:.4f}"
                self.assertTrue(dot in text or dot.replace(".", ",") in text, f"Missing {dot} in {fname}")
            for ref in ("A_flat_matched", "hier_hgb_static", "A_no_dynamics_matched", "hier_hgb_dynamic"):
                delta = abs(float(full.loc[ref, "delta"]))
                dot = f"{delta:.4f}"
                self.assertTrue(dot in text or dot.replace(".", ",") in text, f"Missing {dot} in {fname}")
            for fig_name in sorted(EXPECTED_FIGS):
                self.assertIn(f"figures/{lang}/{fig_name}", text, f"Missing figures/{lang}/{fig_name} in {fname}")


if __name__ == "__main__":
    unittest.main()
