# Jackson Hole airport, 16 winters: mornings after snow (check C, 24 Dec 2026)

Working files were session-only. Summary in CLAUDE.md (Teton check C). Key outputs below.

```
VARIANT loose16 winters 2010 - 2025
days Dec-Jan with data: 978  dry days: 455  D1: 184  D2: 49  same-day clearing: 105  prefrontal: 99  prefrontal tight: 67
in 15 Dec-10 Jan: D1 77  D2 20  pre 41
D1 per season: {2010: 16, 2011: 10, 2012: 10, 2013: 12, 2014: 13, 2015: 14, 2016: 10, 2017: 11, 2018: 14, 2019: 13, 2020: 12, 2021: 7, 2022: 13, 2023: 10, 2024: 9, 2025: 10}

--- FIRST dry day after snow (3+ h of snow the day before or pre-dawn) (n days = 184) : % of days, by local hour ---
        n  lowfog  fogmist  c3  hid7  ceil7-12  noceil12  clr12
hour                                                           
7     180      14        2  14    52         6        42     32
8     179      13        2  13    48         8        44     31
9     181      13        3  12    48         5        49     32
10    178      13        2  12    43         4        53     37
11    179      13        2  12    37         4        60     38
12    180       9        1   8    39         2        59     39
13    181       4        0   4    37         6        57     43
14    181       6        2   6    37         3        60     44
15    184       4        1   4    34         5        61     46
16    182       2        1   2    35         7        59     44
17    180       2        0   2    36        10        54     42

FIRST dry day after snow (3+ h of snow the d   n=184 | 8-9AM not hidden  46% (40-52) no fog/low  84% | 1-4PM hours not hidden  64%  all four  52% (46-58)  any  76% | 1-4PM hours no ceiling<12k  59%
  of which 15 Dec-10 Jan                       n= 77 | 8-9AM not hidden  51% (41-60) no fog/low  90% | 1-4PM hours not hidden  62%  all four  52% (43-61)  any  71% | 1-4PM hours no ceiling<12k  56%
  dawn <0F                                     n= 47 | 8-9AM not hidden  81% (70-89) no fog/low  89% | 1-4PM hours not hidden  88%  all four  83% (72-90)  any  91% | 1-4PM hours no ceiling<12k  85%
  dawn 0-10F                                   n= 34 | 8-9AM not hidden  56% (42-69) no fog/low  88% | 1-4PM hours not hidden  72%  all four  68% (54-79)  any  79% | 1-4PM hours no ceiling<12k  69%
  dawn 10-20F                                  n= 46 | 8-9AM not hidden  39% (28-51) no fog/low  91% | 1-4PM hours not hidden  63%  all four  48% (36-60)  any  74% | 1-4PM hours no ceiling<12k  56%
  dawn >20F                                    n= 57 | 8-9AM not hidden  18% (11-27) no fog/low  72% | 1-4PM hours not hidden  41%  all four  21% (14-31)  any  61% | 1-4PM hours no ceiling<12k  34%
  calm <3 kt                                   n= 31 | 8-9AM not hidden  32% (20-47) no fog/low  61% | 1-4PM hours not hidden  70%  all four  45% (31-60)  any  84% | 1-4PM hours no ceiling<12k  60%
  wind 3+ kt                                   n=153 | 8-9AM not hidden  49% (42-56) no fog/low  89% | 1-4PM hours not hidden  63%  all four  54% (47-60)  any  74% | 1-4PM hours no ceiling<12k  59%
  T-Td <=3F                                    n= 69 | 8-9AM not hidden  45% (35-55) no fog/low  80% | 1-4PM hours not hidden  67%  all four  54% (44-63)  any  77% | 1-4PM hours no ceiling<12k  62%
  T-Td 4-5F                                    n= 59 | 8-9AM not hidden  53% (42-63) no fog/low  83% | 1-4PM hours not hidden  72%  all four  61% (50-71)  any  85% | 1-4PM hours no ceiling<12k  64%
  T-Td >5F                                     n= 53 | 8-9AM not hidden  40% (29-51) no fog/low  92% | 1-4PM hours not hidden  52%  all four  40% (29-51)  any  64% | 1-4PM hours no ceiling<12k  49%
  dawn <10F & calm <3 kt                       n= 12 | 8-9AM not hidden  50% (29-71) no fog/low  75% | 1-4PM hours not hidden  72%  all four  67% (43-84)  any  75% | 1-4PM hours no ceiling<12k  70%
  dawn <10F & wind 3+ kt                       n= 69 | 8-9AM not hidden  74% (64-82) no fog/low  91% | 1-4PM hours not hidden  83%  all four  78% (69-85)  any  88% | 1-4PM hours no ceiling<12k  80%
  dawn 10-20F & calm <3 kt                     n=  8 | 8-9AM not hidden  12% (3-41) no fog/low  75% | 1-4PM hours not hidden  81%  all four  38% (16-65)  any 100% | 1-4PM hours no ceiling<12k  59%
  dawn 10-20F & wind 3+ kt                     n= 38 | 8-9AM not hidden  45% (32-58) no fog/low  95% | 1-4PM hours not hidden  59%  all four  50% (37-63)  any  68% | 1-4PM hours no ceiling<12k  55%
  dawn >20F & calm <3 kt                       n= 11 | 8-9AM not hidden  27% (11-52) no fog/low  36% | 1-4PM hours not hidden  60%  all four  27% (11-52)  any  82% | 1-4PM hours no ceiling<12k  51%
  dawn >20F & wind 3+ kt                       n= 46 | 8-9AM not hidden  15% (8-26) no fog/low  80% | 1-4PM hours not hidden  36%  all four  20% (12-31)  any  57% | 1-4PM hours no ceiling<12k  30%
  snow ended 6 PM-midnight                     n= 45 | 8-9AM not hidden  53% (41-65) no fog/low  91% | 1-4PM hours not hidden  69%  all four  58% (46-69)  any  78% | 1-4PM hours no ceiling<12k  66%
  snow ended after midnight                    n= 54 | 8-9AM not hidden  30% (21-41) no fog/low  80% | 1-4PM hours not hidden  56%  all four  43% (32-54)  any  72% | 1-4PM hours no ceiling<12k  52%
  snow ended before 6 PM the day before        n= 85 | 8-9AM not hidden  53% (44-62) no fog/low  84% | 1-4PM hours not hidden  67%  all four  55% (46-64)  any  76% | 1-4PM hours no ceiling<12k  60%
  3-5 h of snow                                n= 56 | 8-9AM not hidden  52% (41-62) no fog/low  82% | 1-4PM hours not hidden  68%  all four  59% (48-69)  any  79% | 1-4PM hours no ceiling<12k  60%
  6-11 h                                       n= 79 | 8-9AM not hidden  48% (39-57) no fog/low  84% | 1-4PM hours not hidden  63%  all four  49% (40-58)  any  75% | 1-4PM hours no ceiling<12k  59%
  12+ h                                        n= 49 | 8-9AM not hidden  37% (26-48) no fog/low  88% | 1-4PM hours not hidden  61%  all four  49% (38-60)  any  73% | 1-4PM hours no ceiling<12k  57%

--- SECOND dry day after snow (n days = 49) : % of days, by local hour ---
       n  lowfog  fogmist  c3  hid7  ceil7-12  noceil12  clr12
hour                                                          
7     49      16        2  16    31         4        65     59
8     47      23        2  23    36         6        57     51
9     49      20        4  18    33         4        65     49
10    48      17        0  17    31         2        67     54
11    47      15        2  15    23         0        77     49
12    49      16        2  16    22         6        71     55
13    47       9        0   9    21         6        72     57
14    48       6        2   6    19         6        75     60
15    47       2        0   2    13         6        81     66
16    47       2        2   2    13         6        81     66
17    47       2        2   2    15         2        83     70

SECOND dry day after snow                      n= 49 | 8-9AM not hidden  57% (45-68) no fog/low  76% | 1-4PM hours not hidden  84%  all four  76% (64-84)  any  90% | 1-4PM hours no ceiling<12k  77%
  of which 15 Dec-10 Jan                       n= 20 | 8-9AM not hidden  55% (37-72) no fog/low  65% | 1-4PM hours not hidden  86%  all four  80% (62-91)  any  90% | 1-4PM hours no ceiling<12k  77%
  dawn <0F                                     n= 21 | 8-9AM not hidden  81% (64-91) no fog/low  86% | 1-4PM hours not hidden  95%  all four  86% (69-94)  any 100% | 1-4PM hours no ceiling<12k  90%
  dawn 0-10F                                   n= 11 | 8-9AM not hidden  55% (32-76) no fog/low  64% | 1-4PM hours not hidden  98%  all four  91% (68-98)  any 100% | 1-4PM hours no ceiling<12k  90%
  dawn 10-20F                                  n=  4 | 8-9AM not hidden  50% (18-82) no fog/low  50% | 1-4PM hours not hidden 100%  all four 100% (60-100)  any 100% | 1-4PM hours no ceiling<12k  94%
  dawn >20F                                    n= 13 | 8-9AM not hidden  23% (10-46) no fog/low  77% | 1-4PM hours not hidden  48%  all four  38% (20-61)  any  62% | 1-4PM hours no ceiling<12k  40%
  calm <3 kt                                   n= 14 | 8-9AM not hidden  29% (14-51) no fog/low  50% | 1-4PM hours not hidden  76%  all four  64% (43-81)  any  86% | 1-4PM hours no ceiling<12k  71%
  wind 3+ kt                                   n= 35 | 8-9AM not hidden  69% (55-80) no fog/low  86% | 1-4PM hours not hidden  87%  all four  80% (67-89)  any  91% | 1-4PM hours no ceiling<12k  80%
  T-Td <=3F                                    n= 17 | 8-9AM not hidden  41% (24-61) no fog/low  65% | 1-4PM hours not hidden  79%  all four  76% (57-89)  any  82% | 1-4PM hours no ceiling<12k  73%
  T-Td 4-5F                                    n= 23 | 8-9AM not hidden  61% (44-76) no fog/low  74% | 1-4PM hours not hidden  83%  all four  70% (52-83)  any  91% | 1-4PM hours no ceiling<12k  82%
  T-Td >5F                                     n=  9 | 8-9AM not hidden  78% (50-92) no fog/low 100% | 1-4PM hours not hidden  94%  all four  89% (62-97)  any 100% | 1-4PM hours no ceiling<12k  74%
  dawn <10F & calm <3 kt                       n=  9 | 8-9AM not hidden  33% (14-60) no fog/low  56% | 1-4PM hours not hidden  91%  all four  78% (50-92)  any 100% | 1-4PM hours no ceiling<12k  83%
  dawn <10F & wind 3+ kt                       n= 23 | 8-9AM not hidden  87% (71-95) no fog/low  87% | 1-4PM hours not hidden  98%  all four  91% (77-97)  any 100% | 1-4PM hours no ceiling<12k  93%
  dawn 10-20F & calm <3 kt                     n=  1 | 8-9AM not hidden   0% (0-73) no fog/low   0% | 1-4PM hours not hidden 100%  all four 100% (27-100)  any 100% | 1-4PM hours no ceiling<12k 100%
  dawn 10-20F & wind 3+ kt                     n=  3 | 8-9AM not hidden  67% (25-92) no fog/low  67% | 1-4PM hours not hidden 100%  all four 100% (53-100)  any 100% | 1-4PM hours no ceiling<12k  92%
  dawn >20F & calm <3 kt                       n=  4 | 8-9AM not hidden  25% (6-64) no fog/low  50% | 1-4PM hours not hidden  38%  all four  25% (6-64)  any  50% | 1-4PM hours no ceiling<12k  38%
  dawn >20F & wind 3+ kt                       n=  9 | 8-9AM not hidden  22% (8-50) no fog/low  89% | 1-4PM hours not hidden  53%  all four  44% (22-70)  any  67% | 1-4PM hours no ceiling<12k  41%

=== when it is foggy / low at 8 AM: hour from which it stays clear through 4 PM ===
first dry day: fog / ceiling<3000 / vis<3 at 8 AM            n= 23 cleared for good by 10 AM 6 (26%), by noon 12 (52%), by 2 PM 19 (83%), by 4 PM 21 (91%), never (to 4 PM) 2 (9%)
first dry day: hidden (ceiling<7000 or fog) at 8 AM          n= 86 cleared for good by 10 AM 7 (8%), by noon 15 (17%), by 2 PM 29 (34%), by 4 PM 39 (45%), never (to 4 PM) 47 (55%)
second dry day: fog / ceiling<3000 / vis<3 at 8 AM           n= 11 cleared for good by 10 AM 1 (9%), by noon 4 (36%), by 2 PM 8 (73%), by 4 PM 11 (100%), never (to 4 PM) 0 (0%)
second dry day: hidden (ceiling<7000 or fog) at 8 AM         n= 17 cleared for good by 10 AM 4 (24%), by noon 7 (41%), by 2 PM 10 (59%), by 4 PM 13 (76%), never (to 4 PM) 4 (24%)
first or second dry day: fog / ceiling<3000 / vis<3 at 8 AM  n= 34 cleared for good by 10 AM 7 (21%), by noon 16 (47%), by 2 PM 27 (79%), by 4 PM 32 (94%), never (to 4 PM) 2 (6%)
first or second dry day: hidden (ceiling<7000 or fog) at 8 AM n=103 cleared for good by 10 AM 11 (11%), by noon 22 (21%), by 2 PM 39 (38%), by 4 PM 52 (50%), never (to 4 PM) 51 (50%)
all dry days Dec-Jan: fog / ceiling<3000 / vis<3 at 8 AM     n= 56 cleared for good by 10 AM 14 (25%), by noon 32 (57%), by 2 PM 45 (80%), by 4 PM 52 (93%), never (to 4 PM) 4 (7%)
all dry days Dec-Jan: hidden (ceiling<7000 or fog) at 8 AM   n=157 cleared for good by 10 AM 23 (15%), by noon 42 (27%), by 2 PM 65 (41%), by 4 PM 85 (54%), never (to 4 PM) 72 (46%)
share of first/second dry days with fog/low at 8 AM: 0.15  n 233
first/second dry day, calm dawn: fog/low at 8 AM             n= 16 cleared for good by 10 AM 1 (6%), by noon 7 (44%), by 2 PM 13 (81%), by 4 PM 15 (94%), never (to 4 PM) 1 (6%)
all dry days: fog/low at 8 AM share 0.13 hidden at 8 AM 0.35 n 455
ALL dry days Dec-Jan                           n=455 | 8-9AM not hidden  58% (54-62) no fog/low  84% | 1-4PM hours not hidden  74%  all four  64% (60-68)  any  84% | 1-4PM hours no ceiling<12k  69%
ALL days Dec-Jan (wet ones included)           n=978 | 8-9AM not hidden  35% (33-38) no fog/low  61% | 1-4PM hours not hidden  51%  all four  40% (38-43)  any  62% | 1-4PM hours no ceiling<12k  47%
dry days with no snow in the 2 days before     n=125 | 8-9AM not hidden  77% (70-82) no fog/low  90% | 1-4PM hours not hidden  84%  all four  75% (68-81)  any  94% | 1-4PM hours no ceiling<12k  78%

=== 3. clearing afternoons ===
first dry day after snow (all)                 n=184 | 8-9AM not hidden  46% (40-52) no fog/low  84% | 1-4PM hours not hidden  64%  all four  52% (46-58)  any  76% | 1-4PM hours no ceiling<12k  59%
  snow ended after midnight (overnight snow)   n= 54 | 8-9AM not hidden  30% (21-41) no fog/low  80% | 1-4PM hours not hidden  56%  all four  43% (32-54)  any  72% | 1-4PM hours no ceiling<12k  52%
  dawn <12F and calm (Monday-like)             n= 13 | 8-9AM not hidden  46% (26-68) no fog/low  69% | 1-4PM hours not hidden  74%  all four  69% (46-85)  any  77% | 1-4PM hours no ceiling<12k  72%
  dawn <12F                                    n= 86 | 8-9AM not hidden  69% (60-76) no fog/low  87% | 1-4PM hours not hidden  81%  all four  76% (67-82)  any  87% | 1-4PM hours no ceiling<12k  78%
  dawn <12F, 6+ h of snow before               n= 59 | 8-9AM not hidden  66% (55-75) no fog/low  86% | 1-4PM hours not hidden  80%  all four  75% (64-83)  any  86% | 1-4PM hours no ceiling<12k  78%
same-day clearing (snow into morning, dry from 10 AM) n=105 | 8-9AM not hidden  13% (9-20) no fog/low  36% | 1-4PM hours not hidden  55%  all four  35% (28-43)  any  77% | 1-4PM hours no ceiling<12k  51%

--- same-day clearing days (n days = 105) : % of days, by local hour ---
        n  lowfog  fogmist  c3  hid7  ceil7-12  noceil12  clr12
hour                                                           
7     105 ```
