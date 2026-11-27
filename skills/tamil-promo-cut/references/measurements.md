# Measurements (42 official uploads, analysed frame by frame)

Method: every native frame scanned with `scripts/analyze.py` (HSV-histogram + pixel-difference cut detector with an
adaptive threshold; luma for black/flash; letterbox rows; 30 fps audio RMS + 4-band spectral-flux onsets), every
shot looked at on `contact.py` sheets, title cards inspected frame by frame with `contact.py strip`. Song beat grids
with librosa (hop 128 = 5.8 ms), cut-vs-accent timing with `anticipation.py` against 200 random shuffles.
All sources are 24 fps; every time is given on a 30 fps timeline (f30). Channels: Sun TV, Sony Music South,
Raaj Kamal Films International, Saregama Tamil, T-Series, Wunderbar Films, Prime Video India.

Caveats (stated honestly):
- The cut detector can merge a cut between two very dark shots and can split a shot on a 1-2 f light pop; every
  number below was cross-checked on the contact sheets, and the sheets are the ground truth.
- The Kanguva glimpse upload starts with a 120 f sponsor ad (excluded from the reading).
- Sample sizes for short promos are small (3-30 cuts); treat their ratios as tendencies, not laws.
- "Chance" = share of the timeline within the same tolerance of an onset/beat; a ratio is only meaningful above it.

### A. Trailers, teasers, title teasers, glimpses, first song promos (17)

| video | channel | id | dur s | cuts | cuts/min | aspect | median f30 | p10 | p90 | cut-on-onset / chance |
|---|---|---|---|---|---|---|---|---|---|---|
| Master - Official Trailer | Prime Video India | 1_iUFT3nWHk | 166.6 | 109 | 39.2 | 2.35 | 38.0 | 14 | 68 | 0.22 / 0.209 |
| COOLIE - #Thalaivar171 Title Teaser | Sun TV | 6xqNk5Sf5jo | 196.1 | 45 | 13.8 | 2.39 | 84.0 | 34 | 299 | 0.244 / 0.224 |
| Vikram | Raaj Kamal Films International | 7aj8p-QzYQU | 15.1 | 17 | 67.7 | 2.15 | 21.0 | 8 | 36 | 0.118 / 0.097 |
| Jolly O Gymkhana - Fun dance promo | Sun TV | AvDrTyXNOxg | 68.8 | 28 | 24.4 | 2.35 | 46.0 | 25 | 156 | 0.179 / 0.252 |
| #COOLIE - 100 Days to Go | Sun TV | EptnMYijPjc | 27.1 | 6 | 13.3 | 2.39 | 85.0 | 68 | 203 | 0.167 / 0.182 |
| JAILER | Sun TV | EtXQqufHoAk | 57.6 | 6 | 6.3 | 1.78 | 86.0 | 66 | 557 | 0.167 / 0.17 |
| VIKRAM - Official Title Teaser | Raaj Kamal Films International | NXSigiaZ0W0 | 142.1 | 62 | 26.2 | 2.39 | 36.0 | 13 | 120 | 0.306 / 0.235 |
| VIKRAM - Official Trailer | Sony Music South | OKBMCL-frPU | 158.1 | 136 | 51.6 | 2.35 | 30.0 | 8 | 55 | 0.257 / 0.18 |
| LEO - Official Trailer | Sun TV | Po3jStA673E | 161.3 | 145 | 53.9 | 2.39 | 33.5 | 9 | 58 | 0.283 / 0.216 |
| Kanguva - Title Announcement | Saregama Tamil | QYveXoqd-zY | 72.8 | 29 | 23.9 | 2.35 | 23.5 | 3 | 208 | 0.276 / 0.179 |
| Master - Official Teaser | Sun TV | UTiXQcrLlv4 | 90.9 | 82 | 54.1 | 2.39 | 32.5 | 12 | 64 | 0.341 / 0.227 |
| VIKRAM - The First Glance | Sony Music South | Uw17HJkrGR0 | 48.1 | 30 | 37.4 | 2.35 | 39.0 | 21 | 121 | 0.2 / 0.207 |
| JAILER - Official ShowCase | Sun TV | Y5BeWdODPqo | 135.4 | 109 | 48.3 | 2.35 | 25.0 | 3 | 72 | 0.165 / 0.169 |
| Kanguva - Glimpse | Saregama Tamil | oBlxdr1KbEA | 141.1 | 70 | 29.8 | 2.39 | 19.5 | 3 | 160 | 0.186 / 0.176 |
| LEO - Bloody Sweet Promo | Sony Music South | qN3wfuPYTI4 | 168.6 | 66 | 23.5 | 2.39 | 60.0 | 12 | 127 | 0.288 / 0.176 |
| Coolie - Official Trailer | Sun TV | qeVfT2iLiu0 | 182.1 | 147 | 48.4 | 2.39 | 33.0 | 10 | 60 | 0.177 / 0.197 |
| Hukum - Jailer Second Single PROMO | Sun TV | sKdHm-VOqww | 47.2 | 11 | 14.0 | 1.9 | 68.0 | 4 | 171 | 0.091 / 0.184 |

### B. Song promos, lyric videos, video songs (25)

| video | channel | id | dur s | cuts/min | aspect | median f30 | p10 | p90 | BPM | beat conf | median shot (beats) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Arabic Kuthu - Beast First Single Promo | Sun TV | -aVdxDDrcTc | 379 | 25.0 | 1.78 | 46.0 | 29 | 153 | 124.53 | 3.74 | 3.28 |
| Kaavaalaa - Jailer First Single PROMO | Sun TV | 7qzRkFqVl3k | 142 | 28.0 | 1.84 | 50.0 | 14 | 127 | 132.51 | 3.95 | 3.72 |
| Arabic Kuthu | Sun TV | 8FAUEv_E_xQ | 283 | 28.2 | 1.78 | 53.5 | 4 | 134 | 124.53 | 4.57 | 3.67 |
| Don - Jalabulajangu Promo | Sony Music South | EyOADOzeRIk | 43 | 40.7 | 1.78 | 33.5 | 3 | 72 | 149.8 | 3.85 | 2.81 |
| Master - Vaathi Coming Video Song Promo | Sony Music South | LIC9owkUF4A | 33 | 43.6 | 1.93 | 37.0 | 25 | 48 | 82.69 | 5.38 | 1.9 |
| #COOLIE - Chikitu Vibe | Sun TV | V7BAEURmPvA | 56 | 10.7 | 2.39 | 180.0 | 51 | 324 | 147.66 | 4.84 | 9.33 |
| Don - Jalabulajangu Video Promo | Sony Music South | fAZMxYP25Xc | 66 | 13.6 | 2.39 | 101.0 | 32 | 277 | 149.8 | 3.87 | 7.76 |
| LEO - Badass Glimpse | Sony Music South | iQrXB0DBZsY | 25 | 7.2 | 1.78 | 88.0 | 82 | 450 | 93.12 | 7.73 | 4.33 |
| LEO - Naa Ready Promo | Sony Music South | iq5MaiXAUog | 33 | 45.4 | 1.78 | 4.5 | 2 | 161 | 88.34 | 6.59 | 0.12 |
| JAILER - Kaavaalaa Video Song | Sun TV | lM8h5Mm6ODo | 174 | 24.8 | 1.89 | 53.0 | 26 | 158 | 132.51 | 4.82 | 3.77 |
| Chikitu Music Video - Promo | Sun TV | qIZsGtTYxJ4 | 70 | 45.6 | 1.78 | 42.0 | 4 | 73 | - | - | - |
| Maari 2 - Rowdy Baby (Video Promo) | Wunderbar Films | sn2IQ4AwsTs | 22 | 37.5 | 2.35 | 33.0 | 15 | 77 | - | - | - |
| Ranjithame - Varisu Song Promo (Tamil) | T-Series | t0hPzfc1pLU | 31 | 17.6 | 2.32 | 83.0 | 34 | 126 | - | - | - |
| Monica Song - Promo | Sun TV | tza4toZcExA | 21 | 29.2 | 2.35 | 40.5 | 13 | 108 | - | - | - |
| JAILER - Hukum Lyric Video | Sun TV | 1F3hm6MfR1k | 207 | 26.1 | 2.35 | 62.0 | 16 | 134 | 102.34 | 4.09 | 3.48 |
| Don - Jalabulajangu Lyric | Sony Music South | 2VOL-VWXMnQ | 203 | 35.8 | 1.78 | 44.0 | 3 | 99 | 149.8 | 2.96 | 3.49 |
| Monica - Lyric Video | Sun TV | 2qCpY38ompo | 214 | 34.1 | 1.82 | 48.0 | 20 | 104 | 139.67 | 4.89 | 3.69 |
| LEO - Naa Ready Song Video | Sony Music South | 3wDiqlTNlfQ | 262 | 6.6 | 2.39 | 91.5 | 36 | 828 | 88.34 | 3.95 | 4.48 |
| Don - Jalabulajangu Video | SonyMusicSouthVEVO | 6KzeuDstzOY | 221 | 14.4 | 2.35 | 47.5 | 24 | 358 | 149.8 | 3.43 | 4.01 |
| LEO - Badass Lyric | Sony Music South | IqwIOlhfCak | 236 | 18.6 | 1.78 | 63.5 | 3 | 174 | 93.12 | 4.39 | 2.72 |
| JAILER - Kaavaalaa Lyric Video | Sun TV | RVLNBVK8auM | 193 | 42.3 | 1.78 | 29.5 | 11 | 93 | 132.51 | 5.1 | 2.12 |
| Leo - Badass Video | SonyMusicSouthVEVO | ZdMZ40GSVmc | 232 | 38.4 | 2.39 | 38.0 | 14 | 88 | 93.12 | 3.82 | 1.94 |
| Monica - Video Song | Sun TV | neOasLBWoy0 | 186 | 29.7 | 2.39 | 48.0 | 26 | 102 | 139.67 | 5.16 | 3.69 |
| LEO - Naa Ready Lyric Video | Sony Music South | szvt1vD0Uug | 254 | 50.7 | 1.78 | 34.0 | 2 | 87 | 88.34 | 4.08 | 0.18 |
| Master - Vaathi Coming Lyric | Sony Music South | vxzfsBDx590 | 234 | 19.5 | 2.39 | 55.0 | 21 | 178 | 164.06 | 3.68 | 5.13 |

## C. Derived findings (used by the skill)

| finding | evidence |
| --- | --- |
| Trailer median shot 25-38 f, 39-54 cuts/min | table A, 5 trailers |
| Trailer cuts are NOT beat-driven | cut-on-onset 0.16-0.28 vs chance 0.17-0.22; big hits land on a cut no more than chance (hits.py: 6-11 % vs 7-9 %) |
| Big hits sit inside shots; near a cut the picture leads by 1-3 f | hits.py lag histogram (cut minus hit): -3:34, -2:25, -1:29, 0:28, +1:25, +2:9, +3:21 |
| Title starts at 84-92 % of runtime | Master 83.7 % (excl. Prime end slate), Vikram 88.4, Leo 88.6, Jailer 90.9, Coolie 91.5 |
| No silence before the title | dip before title: Vikram 0 f, Leo 3 f (-14 dB), Coolie 0 f, Jailer 3 f, Master 1 f; title peak +3.6 to +12.5 dB (median +7.6) over the 5 s before (8 promos: Vikram +4.4, Leo +5.4, Coolie +3.6, Jailer +10.1, Master +7.2, Vikram first glance +8.5, Coolie title teaser +8.0, Bloody Sweet +12.5) |
| Song cuts anticipate the accent by 1-3 f | anticipation.py, real vs random: Monica promo 0.40/0.10, Vaathi Coming promo 0.33/0.10, Naa Ready video 0.28/0.15, Monica lyric 0.24/0.15, Ranjithame promo 0.22/0.14, Jalabulajangu promo 0.21/0.13 |
| Some editors cut 1-3 f AFTER the hit (reaction cut) | Kaavaalaa video 0.21/0.15, Kaavaalaa promo 0.18/0.12 (Nelson films) |
| Dead-on beat cuts are the minority | only Chikitu Vibe 0.40/0.16, Rowdy Baby 0.21/0.10, Naa Ready promo 0.20/0.09, Monica lyric 0.20/0.13 clear chance |
| Phase-locked editing exists per piece, not per industry | Rayleigh R of cut phase within the beat: Vaathi Coming 0.57, Chikitu 0.43, Jalabulajangu video promo 0.41, Kaavaalaa video 0.18, Arabic Kuthu promo 0.01 |
| Video song shot ~ 1 bar | median shot in beats: Kaavaalaa 3.77, Monica 3.69, Jalabulajangu 4.01, Naa Ready 4.48 (oners), Badass 1.94 (half bar, aggressive) |
| Lyric line ~ 1 bar | Hukum 3.48, Jalabulajangu 3.49, Arabic Kuthu 3.67, Monica 3.69, Kaavaalaa 2.12 |
| Lyric videos mostly full 16:9, video songs scope | lyric aspect 1.78 in 6/8; video songs 2.35-2.39 in 4/5 |
| Lokesh video songs use oners | Naa Ready: 811, 983, 1588, 1638 f takes (27-55 s) |
