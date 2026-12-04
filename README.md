# Russian, One Question at a Time

[Read the book](https://maraalexeev.github.io/russian-book/) · [Compare two nouns](https://maraalexeev.github.io/russian-book/compare.html) · [Research notes and code](analysis/README.md)

A growing collection of investigations and learning materials by Mara Alexeev. The first investigation asks how much of a Russian noun’s stress pattern you can recover from a handful of well-chosen forms.

## Add an investigation

1. Create a new `.qmd` file alongside `stress.qmd`. Begin with a single `#` heading and a question a reader can try.
2. Add the filename under `book.chapters` in [the book configuration](_quarto.yml). For a new subject, copy a whole `part` block and change its name and chapter list.
3. Link to it from [the introduction](index.qmd). Give English meanings, mark Russian stress and show the forms side by side. Use `ё` where appropriate. The book highlights the stressed vowel automatically.
4. Preview with `quarto preview`, or edit directly on GitHub. Every push to `main` renders, checks and publishes the book through [GitHub Actions](https://github.com/MaraAlexeev/russian-book/actions).

The local build uses Quarto 1.9.38 and Python 3. Run `quarto render` followed by `python3 check_book.py` to check the rendered links and tables. Generated pages live in `_book/` and stay out of Git.

## Add a practice noun

Edit [the example data](assets/nouns.js). The key is the dictionary spelling without an accent and with е in place of ё. Keep ё and stress in the displayed forms. Give a singular meaning, plural meaning, short note and twelve forms. List the six singular cases first, then the same cases in plural. The order is nominative, genitive, dative, accusative, instrumental and prepositional.

The practice tables adapt English Wiktionary data under CC BY-SA 4.0. See [the reading guide](reading.qmd) for credits and the distinct terms of the research sources. The full dictionary inputs, personal vocabulary and study files are outside the public book.
