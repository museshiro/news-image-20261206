# THE SUNDAY GLOBE — Sunday 6 December 2026 in One Page

[![Today's News in One Image](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![Rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/museshiro/news-image-20261206/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![Reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/museshiro/news-image-20261206/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

[Today's News in One Image: sum up Sunday 6 December 2026 in a single page](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

A program that writes one newspaper front page — **1024×1024 PNG, under 1 MiB** —
summing up the world news of Sunday 6 December 2026 (UTC): one lead story plus
12 more drawn scenes, 16 briefs, a numbers strip, a world map with pins, and a
"The Day in UTC" timeline. Every story names its source and its date;
the footer reads **EVENT DATE, NOT DATELINE**.

## The page

- **Lead:** Bondi's "We Are One" concert — 15,000 gather a year on from the
  14 Dec 2025 attack (AAP).
- **13 scenes, drawn procedurally:** Gambia's marble-ballot count, Chess
  World Championship Game 10, Bangkok's Grand Palace rehearsal, Manchester
  Airport station's 29-hour closure, Modi at the police chiefs' conference,
  the North London derby, NFL Sunday, the Syed Mushtaq Ali Trophy final,
  the Australian Open golf final round, a two-continent heatwave, Modi's
  Canada visit, and SpiceJet's uncertain flights.
- **16 briefs, numbers strip, world map, UTC timeline.** Two weekend
  stories still developing (Pakistan hostages, the Hormuz F-16) are carried
  in a strip clearly labelled **FROM SAT 5 DEC**, not presented as today's news.

## How it runs

```sh
python3 main.py   # writes /output/entry.png
```

Python 3 standard library only — no dependencies, no network. The PNG is
encoded with `zlib`/`struct`, and all text is rendered from embedded bitmap
fonts (`font_data.py`, generated from DejaVu OFL fonts), so the program runs
identically anywhere Python 3 runs. Output is deterministic: repeated runs
produce the same file byte-for-byte.

## Verification (local)

- `1024×1024`, RGB PNG, **74,431 bytes** (cap 1,048,576)
- Exit code 0, ~1 s
- sha256 `e1204e05730073fa586a33ffbc509db995d91b988f89b325e1604be6436b0c5f`
- Visual check: every headline, caption, brief and source line reads at full
  size with no overlap; all 13 scenes, the map, the timeline and the footer
  verified by rendering and inspecting the image.

## Sources

AAP, Reuters, Chess.com / FIDE, Thai Government, Network Rail, PTI,
Premier League, NFL, ABC Australia, Sydney Morning Herald, The Florida Press,
Daily Jagran, Hindustan Times, UNESCO, NSW Government — each named on its card.

## Research note

Built on the evening of 5 Dec 2026 UTC, ahead of the 15:35 UTC deadline on
6 Dec. Every main story is an event taking place on Sunday 6 December 2026
or a development first reported for that day (Bondi concert, Gambia results,
Chess Game 10, Bangkok rehearsal, Manchester closure, and the rest), checked
against live web sources. Stories first reported on earlier days (the
Pakistan mine hostages, the Hormuz F-16, the US jobs report) appear only in
the strip labelled **FROM SAT 5 DEC — STILL DEVELOPING**, never as 6 Dec news.
