# How the noun stress study was run

[Read the findings](https://maraalexeev.github.io/russian-book/evidence.html) or inspect [selected counts](results.json). The book builds independently of these scripts. The public example tool uses a small, curated selection of forms. The full study uses separately downloaded sources.

## Reproduce the study

Work from the repository root. Use Python 3.12 and NumPy 2.3.5. Put the following files in `.cache/stress/`. See [inputs.json](inputs.json) for the exact hashes. Live downloads can change. The checks target the original snapshot and may flag differences with newer data.

- [Freq2011.zip](https://dict.ruslang.ru/Freq2011.zip) from O. N. Lyashevskaya and S. A. Sharov, *Frequency Dictionary of Modern Russian*, 2009, electronic data 2011. © the authors.
- [Zaliznyak’s Grammatical Dictionary, 2010](https://github.com/gramdict/zalizniak-2010/tree/c39322cb50aec024dd46aa182796520f77bf3dab). Save its repository ZIP as `zal.zip`. The original archive used the branch name at that commit. A renamed archive may hash differently. Supplied by Anna Zaliznyak through Gramdict, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
- [Kaikki Russian JSONL](https://kaikki.org/dictionary/Russian/kaikki.org-dictionary-Russian.jsonl.gz) as `ru.gz`. The study used the October 30, 2026 extraction of the October 1 English Wiktionary dump. Credit English Wiktionary contributors and Tatu Ylonen’s Wiktextract. Adapted tables retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- [OpenRussian noun export](https://raw.githubusercontent.com/Badestrand/russian-dictionary/master/nouns.csv) as `nouns.csv`. Older backup used only to check agreement, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

```sh
python3 analysis/extract.py
python3 analysis/study.py
python3 analysis/oddballs.py
python3 analysis/verify.py
```

Full local results go to `output/noun-stress/`. They include source-derived data. Keep the applicable attributions and reuse terms separate. The static JSON in this folder is a small selection of the original summary counts.

## Reading the code

- `extract.py` orders noun spellings, merges е/ё and breaks frequency ties alphabetically. `data.py` matches forms, filters marked variants and constructs the samples. Distinct senses can share a rank. A complete table can still contain a rare or questionable form.
- `model.py` implements ten simplified patterns, counting stressed vowels from the left. The worksheet test sees every bare spelling, gender, frequency band and the stress of the requested forms. Agreement among all surviving patterns is stronger than getting the right answer on a tie. The flexible rule starts with the dative plural when informative. It skips questions that cannot separate surviving patterns.
- `study.py` tests all 231 fixed sets of one to three extra forms, alternative question orders and wider samples. Five folds group spellings by their first four normalized letters. This only approximates families. Inner folds select fixed sets in a separate comparison. The study also resamples spelling groups and compares a common set of seven hidden cases. `crosscheck.py` checks a second dictionary.
- `labels.py` predicts the dictionary letter without seeing unrequested spellings. Its 8,207 entries and 301 alternating entries differ from the 8,430 whole tables and 671 with changing vowel number. The wider headword-only test in `study.py` uses 9,040.
- `oddballs.py` keeps the original predictions and tests revisions after examining errors. It also applies them to first-listed readings of 622 additional entries, training only on main entries outside the fold. For meaning, the script adds counts from similarly tagged training words to ten times the headword probabilities. The tags, weight and follow-up rules are exploratory.
- `verify.py` reconstructs scores, checks the original questions with unrequested answers masked, and repeats the follow-up with hidden accents removed. These checks test the implementation. Independent speech and learner trials remain open questions.
