# Tuxenstein 🐧❄️

*[English below](#english)*

Klasszikus, belső nézetes, sugárkövetéses (raycasting) antarktiszi pingvines akciójáték Python 3 + pygame alapon, a Tuxo játékcsalád tagja.

> **Szerző:** Siposs Attila <sipiatti@gmail.com>  
> **Licenc:** MIT © 2026 Siposs Attila

## A történet

Gonosz szándékú antarktiszi kutatók és az őket védő katonák a jég alatti bázisuk mélyére börtönözték be Tuxot. Tux csak a területét akarja megvédeni: juss ki a mélybörtönből a felszínre, fedezd fel a titkos szobákat és a titkos szintet, és győzd le Dr. Fagyost!

## Fegyverek és tárgyak

* **1 – Jégcsap:** közelharci fegyver, végtelen használat, halk.
* **2 – Hógolyó:** alap távolsági fegyver (1 hólőszer).
* **3 – Jégpuska:** gyors, sorozatlövő fegyver (1 hólőszer).
* **4 – Jégkockaszóró:** háromlövetű, nagy tűzerejű fagyasztó ágyú (2 hólőszer).
* **Hal / Nagy hal:** élet visszatöltése (+10 / +25 ÉLET).
* **Hókupac / Nagy hókupac:** hólőszer (+8 / +20 HÓ).
* **Kék és Arany kulcskártya:** zárt laborajtók nyitása.

## Pályák (1. epizód: A jég alatti bázis)

1. **Mélybörtön** – Szökés a cellából, 2 titkos szoba.
2. **Kutatófolyosók** – Kék kulcskártyás ajtó, 2 titkos szoba és **Titkos lift** a Halraktárba!
3. **Hűtőkamrák** – Kék és arany kulcskártyás ajtók, elit őrök, Jégkockaszóró.
4. **Dr. Fagyos Laborja** – Főellenség-aréna: győzd le Dr. Fagyost a felszínre jutáshoz!
5. **Titkos szint: Halraktár** – A 2. szint titkos falán keresztül érhető el, tele hallal, lőszerrel és arany pingvin trófeákkal.

## Irányítás

* `W / S` vagy `Fel / Le`: előre / hátra
* `A / D`: oldalazás (strafe)
* `Balra / Jobbra nyíl`: fordulás
* `Shift`: futás
* `Ctrl / F / Bal egérgomb`: lövés / jégcsap
* `Szóköz / E / Jobb egérgomb`: ajtó nyitása, titkos fal tolása, lift
* `1–4` vagy egérgörgő: fegyverváltás
* `G`: egérnézet be/ki
* `Tab`: térkép (minimap) be/ki
* `M / F5`: zene be/ki  |  `F6` (menüben `S`): hanghatások be/ki
* `Esc`: szünet  |  `F11`: teljes képernyő

## Indítás

```bash
cd /home/ati/python3/tuxenstein
./tuxenstein.sh
# vagy:
python3 -m tuxenstein
```

---

## English

Classic first-person raycasting Antarctic penguin action game in Python 3 + pygame.
Help Tux escape from the evil researchers' under-ice base using the Ice Spike, Snowball, Ice Rifle, and Ice-Cube Spreader. Collect fish for health, snow piles for ammo, discover secret push-walls and the Secret Fish Vault, and defeat Dr. Frost!

Run with `./tuxenstein.sh` or `python3 -m tuxenstein`.
