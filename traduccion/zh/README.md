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
- The 1.8.5 reviewed package (52,851 entries) is the sole baseline: of the 52,806 shared keys, 51,843 are byte-identical, 545 differ only in boundary whitespace, and 418 are intentionally changed by the second review — terminology normalization (`GPS` → 导航, `DJ` → 打碟师, `NPC` → 非玩家角色, `ATM` → 自动取款机, `OOC` → 出戏, `AI` → 人工智能, with brand names preserved), name normalization (`Dani` → 丹尼, `Dani Roca` → 丹尼·罗卡, `Roca` → 罗卡, `Lara` → 拉拉, `Rubén Saldaña` → 鲁本·萨尔达尼亚), and the correction of upstream machine-translated wording. The other 45 keys were removed in 1.8.6, and 7,065 entries are new.
- Content placeholders preserved; Spanish gender/number markers are intentionally omitted where Chinese grammar does not require them.
- The player name is localized as **丹尼** (full name **丹尼·罗卡**). The engine keeps compatibility with the old Latin token: `juego/vida.py`, `juego/voces.py` and `juego/vozgen.py` accept both `Dani`/`丹尼` when substituting a custom player name, and `pruebas/test_184_chino.py` checks the localized form.
- SHA-256 of `textos.json` as stored in the repository (LF): `12879B9B5E24D4ECDBF811AC8799A82B96C785B443F11043CA4B218462027626`.
- Key terminology follows 1.8.6: `La urna` = 《票箱》, `La Fundi` = 熔炉姐, `Cala Brava` = 布拉瓦湾, `La Colina` = 山丘区, `Ensanche` = 新城区, `expansiva` = 空尖弹.
- Runtime identifiers that the engine must recognize remain in their source form: file paths, config field names, sound IDs, gang IDs, keyboard/controller identifiers, brand names, and file extensions. They are not player-facing prose and are documented as such in `data/docs/*_zh.html`.
- The package includes three small engine compatibility edits (`juego/vida.py`, `juego/voces.py`, `juego/vozgen.py`) and one test update (`pruebas/test_184_chino.py`) required by the localized player name. No save files, sound packs, or custom mods are included.
