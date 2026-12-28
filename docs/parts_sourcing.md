# Parts sourcing

[← Overview](../README.md) · [Parts availability](parts_availability.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

Old stock (NOS) bought or on order for the replica of the driver board, and spares. The core board is not to be rebuilt: threading 10 240 cores by hand is not realistic. The SN7524N are spares for it. Prices in EUR incl. VAT.

## Stock

| Part | Qty | Status | Order | Note |
|---|---|---|---|---|
| SN75325N | 3 | received | 2026-12 Hamburg / eBay | *read:* TI logo, date codes 7329, 7329, 7338 |
| SN75325N | 1 | received | 2026-12 Hamburg / eBay | *read:* TI logo, top painted silver, code read as "631B" (not certain). *Assumed:* not a date code, the type did not exist in 1963; a painted top is a common sign of a remarked part, so test this one before use |
| SN7442AN | 1 | received | 2026-12 Hamburg | *read:* TI logo, "X", 7906A |
| 7442APC | 1 | received | 2026-12 Hamburg | *read:* "F7442APC", 7905, "Indonesia" (not certain). *Assumed:* Fairchild (F logo, PC suffix), sold as SN7442AN |
| 7437J | 1 | received | 2026-12 Hamburg | *read:* ITT, 7437J, 7303. Sold as SN7437J; two-part body glued at the middle, probably ceramic DIP, same build as the 7475J on the driver board; the driver board itself uses an SN7437N |
| SN7524N | 5 | received | 2026-12 Madrid | *read:* TI logo, marking 7349A; *assumed:* date code, 1973 week 49 |
| SN7524N | 10 | received | 2026-12 Madrid | *read:* TI logo, marking P 7415; *assumed:* date code, 1974 week 15 |
| SN74122 | 3 | received | 2026-12 Madrid | *read:* TI logo, date code 7312, all three with the same marking style. *Assumed:* 1973 week 12 |
| SN74122 | 1 | received | 2026-12 Madrid | *read:* TI logo, date code 7305; marking style as on the S7402 part below, but a different package build. *Assumed:* 1973 week 5 |
| SN74122 | 1 | received | 2026-12 Madrid | *read:* TI logo, marking S7402. *Assumed:* date code 1974 week 2 |
| SN74122 | 1 | received | 2026-12 Madrid | *read:* TI logo, date code 7518, clearly different marking from the other five. *Assumed:* 1975 week 18 |

The SN75325N from Hamburg and from eBay were not kept apart on arrival, so their rows name both orders.

Condition, as seen by the maintainer on 2026-12-18: all parts new old stock, never soldered, pins clean; the leads of both 7442 slightly tarnished (dark, noted on 2026-12-10). On the SN7524N the leads are straight except slightly bent on two parts; the back carries a second stamp, for example "7524AP" or "75862P" (*read*; meaning not known).

## Orders

### 2026-12 Hamburg — Radio Kölsch, online shop

Received 2026-12-10.

| Part | Qty | Unit price | Total |
|---|---|---|---|
| SN75325N | 1 | 4.95 | 4.95 |
| SN7442AN | 2 | 2.95 | 5.90 |
| SN7437J | 1 | 6.95 | 6.95 |
| Shipping | | | 5.95 |
| **Invoice total** | | | **23.75** |

### 2026-12 eBay — electtrovintage

Ordered 2026-12-06, listed as "New – open box", no returns. Received by 2026-12-18.

| Part | Qty | Unit price | Total |
|---|---|---|---|
| SN75325N | 3 | 6.50 | 19.50 |
| Shipping | | | 12.50 |
| **Total** | | | **32.00** |

### 2026-12 Madrid — Electrónica Embajadores

Received by 2026-12-18.

Prices excl. VAT, VAT 21 % on goods and shipping.

| Part | Qty | Unit price | Total |
|---|---|---|---|
| SN7524 | 15 | 1.50 | 22.50 |
| SN74122 | 6 | 1.44 | 8.64 |
| Shipping | | | 18.69 |
| VAT | | | 10.46 |
| **Invoice total** | | | **60.29** |

### Quote requested: E44 Électronique, Nantes (2026-12)

The online shop delivers only to France, Belgium, Switzerland and the French overseas territories (shop FAQ); other countries on request. Quote with shipping to Germany requested on 2026-12-18 through the shop's contact form; no answer by 2026-12-27 (Christmas holidays). Shop prices, shipping not known yet. Also asked: whether the SN55325 comes in the ceramic J package as described or in plastic as in the shop photo, and its date code.

| Part | Qty | Unit price | Total | For |
|---|---|---|---|---|
| SN55325 | 15 | 4.90 | 73.50 | SN75325 |
| 74H11 | 4 | 2.90 | 11.60 | IC33 |
| SN75453 | 12 | 1.00 | 12.00 | SN75453BP |
| 74S04 | 6 | 0.55 | 3.30 | 74H04 |
| 74S74 | 5 | 0.60 | 3.00 | 74H74 |
| 7442 | 3 | 0.70 | 2.10 | SN7442AN |
| 7450 | 4 | 0.50 | 2.00 | 74H50 |
| 7475 | 4 | 0.50 | 2.00 | 7475 |
| 74S00 | 4 | 0.50 | 2.00 | 74H00 |
| 74S10 | 2 | 1.00 | 2.00 | 74H10 |
| 74S03 | 4 | 0.40 | 1.60 | 74H01 |
| 74LS37 | 2 | 0.50 | 1.00 | 7437 |
| **Total without shipping** | | | **116.10** | |

## Search: SN75325 alternatives (2026-12-10)

Compiled by Claude from the TI data books (Memory Interface Data Book 1977, Interface Circuits Data Book 1981), the Orosz cross reference and shop pages found by the maintainer.

### Family

TI never released an improved SN75325; the 1981 book still lists the same memory drivers as 1977. The siblings split the same circuit and are not drop-in:

| Type | Function | Drop-in for SN75325 |
|---|---|---|
| SN75324 | predecessor: 2 source/sink pairs, 400 mA, decode on 4 address + 3 timing inputs, single 14 V supply | no |
| SN75325 / SN55325 | 2 sources + 2 sinks, 600 mA, VCC2 up to 24 V, source strobe S1, sink strobe S2; 16-pin DIP (J or N) | original / yes |
| SN75326 / SN55326 | 4 sinks, 600 mA, one strobe, 5 V | no (sink half only) |
| SN75327 / SN55327 | 4 sources, 600 mA, VCC2 up to 24 V | no (source half only) |
| SN75328 / SN75330 | 4 switches like the 327, no strobe, separate collectors | no |

A 326 + 327 pair on an adapter could replace a 325 that only sources or only sinks; decoding differs, so not a direct swap.

### Same circuit, other names

| Part | Note |
|---|---|
| SN55325J | military range, ceramic only, same pinout as SN75325 (TI data sheet) |
| DS75325 (National), MC75325 (Motorola), AM75325 (AMD), 75325C (Fairchild), Signetics 75325 | second sources per TI cross reference; National data sheet says N14A (14-pin), unverified, brokers list DIP-16 |
| К170АА3, К146КТ2 | Soviet equivalents of SN75325 per Orosz cross reference; package and pinout not verified |
| 169АА3 | Soviet equivalent of SN55325 |

### Sources checked

| Source | Result |
|---|---|
| Segor (Berlin) | no SN75325/SN7524/74H types; SN75326N 0.40 €; 74LS37N 0.35 €, 74LS42N 1.80 €, 74LS122N 0.60 € in stock; 74LS51N and 7451 order-only (min. 10 / 25 pcs) |
| e44.com (France) | SN55325J, ceramic DIP-16, 4.90 €, 15 pcs in stock (cart limit, 2026-12-10); date code and condition not stated, shop photo shows a plastic DIP. Other types: see [the e44 search](#search-e44com-catalogue-2026-12-18) |
| DigChip broker listings | DS75325 variants with identical stock figures across all part numbers (e.g. 335 200 pcs); treated as unreliable, high risk of remarked parts |
| radiokomponent.com.ua (Ukraine) | К170АА3, 89 pcs, 10 UAH; shop photo is a generic DIP-14, package not confirmed; no original TI parts |
| Russian shop (К169АА3, flatpack) | not pursued |
| eBay | nothing for SN55325 |

Search paused here.

## Search: e44.com catalogue (2026-12-18)

Claude searched e44.com for every type in [parts availability](parts_availability.md), plus the shop's full "série 74" and "autres" TTL categories. Prices incl. VAT. *Assumed:* the stock figure is a number in a hidden field of the search page, not shown to the buyer; for the SN55325 it matches the cart limit of 15 found on 2026-12-10.

| e44 reference | For | Price | Stock |
|---|---|---|---|
| 74H11 | IC33, the fast original series | 2.90 | 20 |
| 7411 | IC33, standard TTL | 1.50 | 34 |
| 7450 | 74H50 (IC29), same pinout | 0.50 | 184 |
| 7451 | 74H50, fits as well (see parts availability) | 0.70 | 301 |
| 7403 | 74H01 (core board), same pinout | 0.50 | 147 |
| 74S03 | 74H01, same pinout | 0.40 | 25 |
| 74S00 | 74H00 | 0.50 | 257 |
| 74S04 | 74H04 | 0.55 | 124 |
| 74S10 | 74H10 | 1.00 | 68 |
| 74S74 | 74H74 | 0.60 | 93 |
| 7400 / 7410 | 74H00 / 74H10, standard TTL | 1.90 / 0.50 | 5 / 167 |
| 7442 | SN7442AN | 0.70 | 115 |
| 7475 | 7475 | 0.50 | 152 |
| 74122 | SN74122N | 0.50 | 73 |
| SN74121 | 74121 | 6.90 | 7 |
| SN75453 | SN75453BP | 1.00 | 73 |
| 74LS37, 74LS42, 74LS75, 74LS122 | LS replacements | 0.50–0.80 | 46–149 |
| 7401, 74LS01 | not for the 74H01: different pinout | 0.50 / 0.40 | 89 / 425 |
| 74LS51 | not for the 74H50: different pinout | 0.45 | 862 |

Not found at e44: SN75325 (only the SN55325), SN7524, SN75326/75327, 7437 and 7404 in standard TTL, any 74H type other than 74H11 and 74H61, 2N1132 (only 2N1131 and 2N1136), 1N4150.

## Search: loose cores (2026-12-27)

Only looked at, nothing bought; the core board is not to be rebuilt.

| Source | Offer |
|---|---|
| [eBay 256080421469](https://www.ebay.de/itm/256080421469), seller in the USA | bag of 2000 ferrite memory cores, US $23.80, more than 10 bags available; shipping to Germany not certain. A buyer's review gives 0.46 mm outside, 0.3 mm inside, 0.11 mm thick and about 10 % broken on arrival. Type and magnetic data not given |

0.46 / 0.3 / 0.11 mm is the size of the 18 mil cores in the [table of small cores](core_plane.md#size-of-the-cores). If they are of that kind, the driver board gives too little current to switch them (*assumed*).
