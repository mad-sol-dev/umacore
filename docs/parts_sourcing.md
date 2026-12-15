# Parts sourcing

[← Overview](../README.md) · [Parts availability](parts_availability.md)

Written by Claude from the maintainer's notes. Who did what: see [How this came about](../README.md#how-this-came-about).

Old stock (NOS) bought or on order for the driver board and core board replica. Prices in EUR incl. VAT.

## Stock

| Part | Qty | Status | Order | Note |
|---|---|---|---|---|
| SN75325N | 1 | received | 2026-12 Hamburg | looks new |
| SN7442AN | 2 | received | 2026-12 Hamburg | leads slightly tarnished (dark), otherwise fresh |
| SN7437J | 1 | received | 2026-12 Hamburg | looks new; two-part body glued at the middle, probably ceramic DIP (TI suffix J), same build as the 7475J on the driver board; the driver board itself uses an SN7437N |
| SN75325N | 3 | ordered | 2026-12 eBay | expected by 2026-12-17 |
| SN7524 | 15 | ordered | 2026-12 Madrid | |
| SN74122 | 6 | ordered | 2026-12 Madrid | |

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

Ordered 2026-12-06, listed as "New – open box", no returns.

| Part | Qty | Unit price | Total |
|---|---|---|---|
| SN75325N | 3 | 6.50 | 19.50 |
| Shipping | | | 12.50 |
| **Total** | | | **32.00** |

### 2026-12 Madrid — Electrónica Embajadores

Prices excl. VAT, VAT 21 % on goods and shipping.

| Part | Qty | Unit price | Total |
|---|---|---|---|
| SN7524 | 15 | 1.50 | 22.50 |
| SN74122 | 6 | 1.44 | 8.64 |
| Shipping | | | 18.69 |
| VAT | | | 10.46 |
| **Invoice total** | | | **60.29** |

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
| e44.com (France) | SN55325J, ceramic DIP-16, 4.90 €, 15 pcs in stock (cart limit, 2026-12-10); date code and condition not stated, shop photo shows a plastic DIP |
| DigChip broker listings | DS75325 variants with identical stock figures across all part numbers (e.g. 335 200 pcs); treated as unreliable, high risk of remarked parts |
| radiokomponent.com.ua (Ukraine) | К170АА3, 89 pcs, 10 UAH; shop photo is a generic DIP-14, package not confirmed; no original TI parts |
| Russian shop (К169АА3, flatpack) | not pursued |
| eBay | nothing for SN55325 |

Search paused here.
