# 20. Out-of-scope findings

Date: 23 November 2026.

These items appeared while the 16 questions were checked. They are not resolved. No knowledge-base or code file was changed.

1. `src/interpreter.py` F5 Leiden alert tells the reader that hormonal contraceptives are not recommended and includes `RR=34.7`. Question 16 covers the F2 alert only. The F5 figure was not checked against a guideline.

2. `data/group4_lipids.txt` says carriers of F2 rs5896 T should have a warfarin dose reduction, with a level-3 association. That sentence is not the contraceptive alert in Question 16.

3. `data/group7_folate.txt` interaction table says `MTHFR TT + F2 / F5` is a critical increase in thrombotic risk and that prophylactic anticoagulation is strongly recommended in risk groups. Question 1 covers the group introduction and the MTHFR methylfolate bullets. This anticoagulation sentence was not given a status.

4. The CPIC 2017 warfarin PDF contains an optional CYP4F2 effect, about a 5–10% dose increase in non-African ancestry. `data/group9_VKORC1.txt` does not state it. Question 12 does not add it.

5. The FDA snapshot change log lists flucytosine. `data/group9_DPYD.txt` does not. Question 13 does not add it.

6. CPIC’s retrieved actionable NAT2 pair is hydralazine, with milligram guidance. Question 14 blocks the isoniazid bullet. Hydralazine is not approved as a substitute sentence, and FDA section 3 still lists hydralazine under nonspecific NAT.

7. `data/group5_pharmaco.txt` has no `*9/*9` row. None was created. PharmVar remained HTTP 401, so no allele definition was supplied.

8. The ACMG column header is reused on genes other than MTHFR. Question 2 withdraws the MTHFR TT Pathogenic attribution only. Other cells were not reclassified.
