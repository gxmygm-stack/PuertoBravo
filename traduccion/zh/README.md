# Simplified Chinese (zh) — Puerto Bravo 1.8.6

Simplified Chinese language package for **Puerto Bravo: Ley del Asfalto 1.8.6**.

## Download

Latest release: https://github.com/gxmygm-stack/PuertoBravo-zh-CN-Localization/releases/latest

## Contents

- `data/idiomas/zh/textos.json` — main catalog, 59,871 entries
- `data/idiomas/zh/palabras.json` — word list
- `data/idiomas/zh/mando_teclas.json` — key binding names
- `data/idiomas/zh/idioma.json` — language metadata
- `data/docs/*_zh.html` — six Chinese guides
- `traduccion/zh/mods/*.json` — four mod override catalogs

## Installation

Copy `data` into the game root, preserving paths, then select **简体中文** in the language menu.

## Validation

- Key-for-key parity with the English catalog: 59,871 / 59,871; 0 missing, 0 extra, 0 empty values.
- The 1.8.5 reviewed package (52,851 entries) is the sole baseline: of the 52,806 shared keys, 52,188 are byte-identical, 550 differ only in boundary whitespace, and 68 are intentionally changed — 64 restore the engine-recognizable Latin token `Dani`, and 4 unify the character `La Fundi` as “熔炉姐”; the other 45 keys were removed in 1.8.6, and 7,065 entries are new.
- Content placeholders preserved; Spanish gender/number markers are intentionally omitted where Chinese grammar does not require them.
- The player name is kept as **`Dani`** (and `Dani Roca`), not transliterated. The game substitutes custom player names with `\bDani\b`; translating the token breaks that replacement. Chinese guides use the same form for consistency.
- SHA-256 of `textos.json` as stored in the repository (LF): `2E1AFA57CEA320685A22201C4C2FA20CFB7BBD46FD93A15CA4C553389969D8A7`.
- Key terminology follows 1.8.6: `La urna` = 《票箱》, `La Fundi` = 熔炉姐, `Cala Brava` = 布拉瓦湾, `La Colina` = 山丘区, `Ensanche` = 新城区, `expansiva` = 空尖弹.
- No game code, save files, sound packs, or custom mods are included.
