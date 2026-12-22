# Translations

The interface and the warnings exist in English, Russian and Kazakh.

| Language | Interface | Warnings | State |
|---|---|---|---|
| English | `frontend/src/i18n/en.json` | `backend/floodlens/warnings/templates/en.j2` | Source |
| Russian | `ru.json` | `ru.j2` | Written together with the English text |
| Kazakh | `kk.json` | `kk.j2` | **Draft. A native speaker has to review it before anybody relies on it** |

Words in the Kazakh text that need a careful look:

- `су шығыны` for river discharge, `су шегі` and `шегі` for the flood peak
- `бөген` and `бөгет`: levee and dam
- `ықтималдығы`, `сенімділігі`: probability and confidence, they must not be mixed up
- the whole list of advice in `kk.j2`, because people may act on it

Tests make sure that all languages have the same keys, the same placeholders and every plural form.
They cannot tell whether a sentence sounds right.

## Adding a language

1. Copy `en.json` and `en.j2`, translate them, keep the keys and the `{{placeholders}}`.
2. Add the code to `LANGS` in `frontend/src/lib/settings.ts`, a loader in `frontend/src/i18n/index.ts`
   and the language to `warnings.languages` in `defaults.yaml`.
3. Run `make test`. The tests name every missing text.
