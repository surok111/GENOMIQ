# Implementation sequence

Date: 23 November 2026. No slice starts without explicit approval of that slice. Approval of this document is not approval of the edits. Clinical questions in `09_clinical_review_queue.md` are inputs. Where a slice changes a recommendation, the specialist's written sentence is the specification. Engineering does not fill a blank decision.

Each slice is independently reviewable. Later slices must not be folded into earlier ones to "finish the gene." Application code, `data/group*.txt`, generated JSON, and git history stay untouched until a slice is approved.

## Acceptance rules that apply to every slice

- The change record names the item id, the file, and the specialist decision or states that the slice is technical and changes no clinical sentence.
- A clinical sentence that was not approved is byte-for-byte unchanged.
- `python run.py build` still parses 12 groups and 44 gene records, unless the approved slice adds a gene, which none of the slices below do.
- Existing matched genotypes listed in the slice's tests still match. New match keys are tested not to steal old keys.
- NUDT15, ABCG2, CYP4F2, and HLA-A are not created as genes.
- PharmVar alleles are not invented. DPWG and EMA text are not added from memory.
- The research files in `research/` are not edited to hide a superseded finding. A later note can record the decision. It does not delete the original dossier.

## Slice 0 — decision record only

**Purpose:** Write the reviewer's answers to Q-01 through Q-16 into a new research note. No product change.

**Depends on:** The queue. No code.

**Acceptance:** Every queue item is marked approved, rejected, or deferred. Deferred items have no implementation slice. Rejected items are listed as leave-unchanged.

## Slice 1 — MTHFR text, only with Q-01 and Q-02

**Items:** R-01, R-02, R-03. Interpreter alert text only if the reviewer also changes that sentence.

**Files that would be allowed:** `data/group7_folate.txt`. `src/interpreter.py` only for the two MTHFR alert strings, and only if the approved sentence differs from them.

**Out of scope:** MTR, MTRR, AHCY, CBS, frequencies, activity percentages, A1298C.

**Acceptance:**

- The group introduction and section 1.3 contain only the approved sentences.
- The TT ACMG cell is the approved label and is not `Pathogenic / Risk factor` unless the reviewer explicitly kept it with a citation.
- A named C677T `TT` sample still matches and still does not match on a bare `TT` that fails the existing C677T identity check.
- The doctor's note and the alert use the same approved MTHFR sentence if both are in the slice.
- No other gene's report text changes.

## Slice 2 — evidence-class label, no wording changes

**Item:** R-16.

**Depends on:** Slice 0 marking it technical. It does not wait on drug decisions.

**Scope:** A display or data label for group 1–3 annotation rows and group 8 empty pharmacogenetics sections. The label says curated association, not a CPIC recommendation. Row text is unchanged.

**Acceptance:**

- Diff of recommendation sentences for SOD2, CAT, GPX1, NQO1, IL6, TNF, NLRP3, CRP, VDR, GSTP1, GSTM1, and GSTT1 is empty.
- A warfarin report still takes its dose sentence from VKORC1 or CYP2C9, not from an NQO1 row.
- Row counts in the parsed JSON for those genes are unchanged.

## Slice 3 — FDA citation repairs for drugs already in group 5

**Items:** R-08, R-09, R-10, and the matching interpreter alerts in R-18 for CYP2C19 and SLCO1B1. Not the F2 alert.

**Depends on:** Q-08, Q-09, and Q-10 answered in writing.

**Files:** `data/group5_pharmaco.txt` and the specific alert strings. No new drugs in this slice. Splitting the PPI row into three drugs that are already named is allowed. Adding dexlansoprazole, if it is not already a row, waits for slice 6.

**Acceptance:**

- Omeprazole, lansoprazole, and pantoprazole are not one "reduce the dose, CPIC, FDA" cell unless the reviewer wrote that sentence.
- Pantoprazole, if present, includes the reviewer's adult and pediatric distinction.
- Escitalopram does not inherit the citalopram 20 mg FDA maximum.
- Mavacamten shows only the approved text.
- Tamoxifen does not attribute a recurrence claim to FDA unless the reviewer wrote that.
- Metoprolol does not cite FDA for a dose reduction if the reviewer accepted the section 3 finding.
- The SLCO1B1 alert names simvastatin only, unless the reviewer approved other statin names.
- Atorvastatin is not given the simvastatin FDA myopathy wording.
- `*2/*2`, `*4/*4`, `TC`, and `CC` still match their genes.
- CYP1A2 section 4.2 is untouched.

## Slice 4 — HLA-DRB1 cell split

**Item:** R-04.

**Depends on:** Q-03.

**Scope:** The positive genotype cell only. Annotation tables elsewhere in the file stay.

**Acceptance:**

- `*07:01 Positive` matches the approved lapatinib statement and does not match a sentence that combines lapatinib, azathioprine, and vaccine response.
- `*07:01 Negative` still matches the negative row.
- No HLA-B recommendation is attached.

## Slice 5 — TPMT not-tested warning

**Item:** R-06.

**Depends on:** Q-06. Does not add NUDT15.

**Scope:** Display logic or a fixed qualifying sentence on TPMT recommendations. The 30–80% and 20–50% figures remain in the knowledge base as conditional CPIC text. They are not shown as unconditional patient doses unless the reviewer said they may be.

**Acceptance:**

- A TPMT-only fixture shows the approved not-tested sentence.
- The fixture does not contain an NUDT15 phenotype, allele, or gene header.
- `*1/*1`, `*1/*3A`, and `*3A/*3A` still match the same rows.
- Mercaptopurine and thioguanine are not given a new percentage.

## Slice 6 — optional sourced additions

**Depends on:** The relevant queue item and, for EMA or HCSC numbers, the retrieval in slice 8. Each addition is its own commit.

| Slice | Item | Gate | Acceptance |
|---|---|---|---|
| 6a | HLA-B `*57:01` and `*58:01` | Q-04 | `*15:02` match unchanged. New alleles do not match the carbamazepine row. CPIC and FDA sentences both stored. Lamotrigine not copied from carbamazepine |
| 6b | DPYD both partial-deficiency positions, optional flucytosine | Q-13 | `*2A/*2A` still matches. Tegafur remains not actionable. Flucytosine, if added, is FDA-only and has no 50% dose |
| 6c | NAT2 hydralazine CPIC text | Q-14, and the isoniazid citation resolved or left untouched | Isoniazid bullet unchanged unless its citation was withdrawn by the reviewer. Hydralazine milligrams are labeled CPIC Moderate, not FDA |
| 6d | APOE antibody ARIA rows | Q-15 | E3/E4 does not receive the homozygous antibody warning. No statin dose is added |
| 6e | CYP2C9 CPIC NSAID rows not already stored drug by drug | Specialist text for each drug | Ibuprofen is not labeled as an FDA therapeutic-management dose. Celecoxib and siponimod rows change only if the reviewer edited them |

## Slice 7 — PCSK9 quarantine

**Item:** R-07.

**Depends on:** Q-07. Independent of the statin work in slice 3, but do not combine the diffs.

**Acceptance:**

- The approved PCSK9 recommendation list no longer contains an unapproved dose reduction.
- The level 3 association row remains if the reviewer kept it as an association.
- "Does not require correction" is unchanged unless the reviewer edited it.
- SLCO1B1 tests from slice 3 still pass.

## Slice 8 — source retrieval, still not an import

**Purpose:** Fetch the pages named in the plan. Write citations under `research/sources/`. Do not patch clinical files in the same change.

**PharmVar:** After a key exists, export core alleles for CYP2D6, CYP2C19, CYP2C9, DPYD, NAT2, SLCO1B1, and TPMT. Record version and access date. No suballeles. No overwrite of local star examples in this slice.

**DPWG:** For the conflict drugs in Q-04, Q-05, Q-08, Q-09, Q-10, Q-13, and Q-14, plus CYP1A2. Store organization, phenotype, recommendation, and date beside the existing CPIC note.

**EMA and the cited HCSC or Swissmedic numbers:** Mavacamten, siponimod, eliglustat, escitalopram 5/10 mg, rosuvastatin 20 mg, and the CYP1A2 olanzapine line. A missing page is recorded as not retrieved.

**VKORC1:** Re-read `PA166251465` and record whether the ancestry paragraph matches. Do not edit `group9_VKORC1.txt` in this slice.

**Acceptance:** Every new file is under `research/`. `git diff` outside `research/` is empty. Q-11 and Q-12 can then be re-opened with a page in hand.

## Slice 9 — F2 alert and remaining ACMG column

**Depends on:** Q-16 and Q-02.

**Scope:** The F2 contraceptive sentences in the interpreter, and the ACMG-column footnote approved in Q-02. Not a new thrombophilia guideline.

**Acceptance:**

- F2 `GA` and `AA` alerts equal the approved sentence, or the old sentence remains if the item was deferred.
- Factor V Leiden behavior is unchanged.
- No warfarin dose is added to F2.

## What is not a slice

- Implementing `05_data_model.md`. The co-gene condition for NUDT15 can be a later design. Slice 5 uses a warning sentence instead.
- Adding NUDT15, ABCG2, CYP4F2, or HLA-A as genes.
- Resolving CYP1A2 AC before slice 8.
- Changing VKORC1 C/C, C/T, T/T or the no-percentage sentence.
- A unified evidence score.
- Any commit that mixes a clinical wording change with an unrelated refactor.

## Suggested review order

Slice 0, then slice 1, then slices 3 and 5. Those are the places where a current report can overstate a source. Slices 2, 4, 6, 7, 8, and 9 follow as their gates are signed. A deferred queue item deletes its slice rather than leaving a placeholder edit.
