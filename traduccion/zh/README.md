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
- Content placeholders preserved; Spanish gender/number markers are intentionally omitted where Chinese grammar does not require them.
- The player-name text is localized as **“Dani”**. No Latin player-name remains in Chinese values or Chinese docs; the unrelated surname `萨尔达尼亚` is preserved.
- SHA-256 of `textos.json`: `A943C238C5EFE40DBBEE3EA0DCB7FACF35EE56F102B0F88E34B29CFAA399DF63`.
- Key terminology follows 1.8.6: `La urna` = 《票箱》, `La Fundi` = 熔炉姐, `Cala Brava` = 布拉瓦湾, `La Colina` = 山丘区, `Ensanche` = 新城区, `expansiva` = 空尖弹.
- No game code, save files, sound packs, or custom mods are included.
