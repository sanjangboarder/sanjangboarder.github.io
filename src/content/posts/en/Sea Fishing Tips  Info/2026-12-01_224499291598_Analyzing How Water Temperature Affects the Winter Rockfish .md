---
title: "Analyzing How Water Temperature Affects the Winter Rockfish Season at Incheon Sea Fishing Parks"
date: 2026-12-01
category: "Sea Fishing Tips & Info"
categoryNo: 26
logNo: 224499291598
source: "https://m.blog.naver.com/sanjangboarder/224499291598"
thumbnail: "https://blogthumb.pstatic.net/MjAyNjExMjhfOTEg/MDAxNzk1ODQ3NzgwNjQ0.P8-Q39wy6_yCqVDSZqH-bwuh20eqZmO8K2PO0uTBR9og.34mBRxFR_bNGtMetW3G-eJsNddV_fZHmJov2dsIqmKsg.PNG/image.png?type=w2"
description: "Analysis of how water temperature affects winter rockfish at Incheon sea fishing parks, using Ansan station and Manjeong Mint pond data."
lang: "en"
---

Hello, this is Sanjangboarder.

It feels like I have been visiting sea fishing parks for about 10 years now. In particular, I have often visited Incheon sea fishing parks during the winter season. This period can really be considered rockfish season. Looking at water temperatures heading into December, they drop below 10°C, and once they usually reach 1–3°C, Incheon sea fishing parks typically close for the season.

Then, around February or March when late winter turns into early spring, they reopen. At that time, the water temperature is usually between 4°C and 6°C. Right around that period, I visited various sea fishing parks in the Incheon area targeting rockfish, and there is one thing I always noticed while going around: even at low water temperatures, there were days when rockfish activity was great and days when it wasn't.

So I organized the effect of water temperature on rockfish activity in my own way—basically as Sanjangboarder's personal theory. There will probably be some points you can relate to, and there may also be parts where you think otherwise. Since this content was put together purely from my own experience by finding commonalities between epic catch days and total blank days and inferring correlations, please keep that in mind as you read.

<div class="image-grid">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMDFfMTQz/MDAxNzk2MDgzNjU1ODE5.iE3AodKAljT8jp6PU8OOiss87kyeK9f6WUwr8iOJAOIg.04Wk9h_s2X25tB7XPEkkxA6jei7taiJIwgHLZtsRsYAg.JPEG/900_20250313_155313.jpg?type=w800" />
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMDFfMjY3/MDAxNzk2MDgzNjU1Nzgw.QcT1-uenm4m0S9y8ngOykfgcY1zs8eCC9uNLRxCjJAQg.zzpk7zSUMiQFENA4qhs9_6L8g7Tpl472wL4AagVpktog.JPEG/900_20250322_145603.jpg?type=w800" />
</div>

According to my tentative conclusion, water temperature is one of the most important factors in rockfish activity... so if you monitor water temperature well, your chances of improving your catch rate go up.

<div class="image-grid">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMDFfOCAg/MDAxNzk2MDgzNjU0ODg0.hBtpfv2SzKNOVz_1E3YZG5v87VRRHmt6DLwZMeuAnYgg.RdclLTRJxQMp94UjPcdS9gBU4IyTWJ5wpkriyR-lX5Qg.JPEG/900_20250313_155245.jpg?type=w800" />
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMDFfNiAg/MDAxNzk2MDgzNjU2NDU5.imAySRZcau6jzKWE2Eic_XABTX7IB8DazXxID9_b9Fog.MXZrn9iHbaiOastCFAU-T5cjR3Y-1is88CkFM0xX30og.JPEG/900_20250214_171124.jpg?type=w800" />
</div>

So there is something I tried: predicting the pond water temperature of sea fishing parks in the Incheon area. Haha. Manjeong Mint Sea Fishing Park on Yeongjongdo checks its pond water temperature every day at 8:00 AM and posts it on their bulletin board... Based on this data, I created the tables below to look for patterns. You can consider all of it actual measured data. Hahaha.

---

**Collected Data**

First, I was able to collect this data starting from the spring season of 2023... You can think of it as covering late January to March, and mid-November through December. I am going to show a total of four sets of data... I figured the environment closest to the pond water temperature of Incheon sea fishing parks is the water temperature from the Ansan observation station. So based on the Ansan reference water temperature, I collected the daily high and low air temperatures for each date. My plan is to predict the water temperature of sea fishing parks based on that. And since I have three years of ground-truth data from Yeongjongdo Manjeong Mint's pond water temperature measurements, I am going to use this to build a water temperature prediction logic for sea fishing parks.

<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfOTEg/MDAxNzk1ODQ3NzgwNjQ0.P8-Q39wy6_yCqVDSZqH-bwuh20eqZmO8K2PO0uTBR9og.34mBRxFR_bNGtMetW3G-eJsNddV_fZHmJov2dsIqmKsg.PNG/image.png?type=w800" />
</div>

---

**Early-Year Water Temperature Patterns**

Looking at spring 2023, Mint Sea Fishing Park's water temperature was always higher than the Ansan reference water temperature. I judge that this happened because measurements started on March 5, when the pond water temperature had already reached 6°C... You will see why when you look at the next year's data.

<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfMjU1/MDAxNzk1ODQ3NjY5NDE4.lM0UAMmYLOY_F6Q3yLS4uAfKcM1z6FKrX3YFNKH6aaMg.aEZJemR_A6uLOk-s_Vcze5yGp3LaATX1AorEqD4bvW8g.PNG/image.png?type=w800" />
</div>

For the 2024 spring season, I have data starting from February 25... At that time, the water temperature had not quite reached 6°C, yet it looks like they opened because air temperatures were rising. In other words, around late February, the Ansan water temperature and Mint Sea Fishing Park's water temperature start out almost identical. After that, the pond water temperature climbs higher.

<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfMTQ5/MDAxNzk1ODQ3Njg5OTg4.P_8sEVCPzDWjDLjfGV8g1cMgilbolc3R0x3XSWewVdog.jTJ-aYgGMnz1jHF8pVUvBjn7SMXBL2EkYOa59vOzpTAg.PNG/image.png?type=w800" />
</div>

The patterns for 2025 and 2026 are slightly different. Both opened around a water temperature of 6°C, and in 2025 there were many days where the daily high air temperature was warmer than the Ansan water temperature, showing a pattern where the pond water temperature rose somewhat higher than the Ansan water temperature. In 2026, because there were fewer such days, you can see that the gap in pond water temperature widened a bit more slowly.

<div class="image-grid">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfMjQ0/MDAxNzk1ODQ3NzA1ODEz.8R3BGjn3JkeEnEob2_i9-hqUZ00un5gz3zxY3CrU5wEg.zgp3AwG19iGcJcw45yy1mGdOvuDux4o4sm30D1e4eVwg.PNG/image.png?type=w800" />
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfMTAg/MDAxNzk1ODQ3NzIwNzEw.nY7s1IFq4o8rNmnhwJ6r4PEzFSiqxLIf6e4ZYa--PWcg.IZlu7RE98vG8K3ShfNBvdYwGTM-jTuW14G60PVfJHtQg.PNG/image.png?type=w800" />
</div>

---

**Late-Year Water Temperature Patterns**

The late-year data covers from early November through closing. Starting with winter 2023... already from early November, the pond water temperature is slightly lower than the Ansan water temperature. After that, as the number of days where the daily high air temperature is lower than the Ansan water temperature increases, you can see a pattern where the pond water temperature drops and widens its gap against the open sea temperature. And at the time of closing, the pond water temperature was around 3–6°C.

<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfMjAw/MDAxNzk1ODQ3Njc4OTA2.b7OOeuwo9EjgdYnzmIMOKTb8Pb6uZo75uDeGaiHbrHEg.CI0DLGgkHd37Fl2KDNdrZXiPxR_vzhCCdSeSE6Mhe5sg.PNG/image.png?type=w800" />
</div>

Winter 2024 shows the same pattern. Days where the daily high air temperature exceeded the sea water temperature could be counted on one hand, so you can see the gap between the pond water temperature and sea water temperature widened even further. A completely downward trend is clearly visible. Perhaps because of that, they closed when the water temperature was around 2°C.

<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfOSAg/MDAxNzk1ODQ3Njk3NjEx.8gTbvxEa56e76cXTWh3wBsFbkeJ0z_4BoVcl37QD-BMg.hqgvD5S3ffUlKd8y270WswQDK5825CEQHCDc5Tft-hQg.PNG/image.png?type=w800" />
</div>

The water temperature pattern in winter 2025 has a slight peculiarity. It dropped quite gradually, and there were quite a few days where the air temperature was higher than the sea water temperature. Especially from December onward, although it was below 6°C, the water temperature remained quite stable, and perhaps because rockfish kept biting thanks to that, they closed around December 28. In other words, we can infer from this that even if the water temperature is low, as long as it holds steady, the fish still bite.

<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfMTAw/MDAxNzk1ODQ3NzEzNTYy.uWp8iNwp6w_u8kmd8JTDXnLYS_2UaEAHvck-1oDSBxog.T_edUjW8YAoGkVGwYTGFH6U-gYSquHIwyTiwSNNL1Scg.PNG/image.png?type=w800" />
</div>

This is the water temperature graph for November 2026. There aren't many days where the daily high air temperature exceeds the Ansan reference sea water temperature. As it warmed up a bit toward the end of November, the sea water temperature stopped dropping and the gap with the pond water temperature narrowed... What is unusual is that around late November, the gap in pond water temperature widened again. This cannot be explained by air temperature alone, and during this period, brutal winds were blowing relentlessly. That means the wind-chill temperature was quite low, which gives us a hint that wind speed is also related.

<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjExMjhfMTgw/MDAxNzk1ODQ3NzI4MDk5.l7faQ5xjy5-nDY4q-T1DGD0Pt4cejuJV6ykq--DcenMg.XfU1zoysdjNWHHx2UXAlFNwPqMfI4BvMb0qiLUHpSCQg.PNG/image.png?type=w800" />
</div>

---

To sum things up, the opening of Incheon sea fishing parks begins around a water temperature of 6°C. When it is lower than 6°C, from what I have observed, it seems fine as long as it is in a rising water temperature pattern. And closing usually happens around 2°C; here too, they tend to close a bit earlier during a falling water temperature pattern, and close later when the water temperature stays steady or rises slightly. I think this is data that makes you wonder what kind of correlation exists between rockfish and water temperature.

Also, pond water temperature is higher than sea water temperature when it is rising, and drops earlier when it is falling. In a way, this is only natural because the volume of water in a sea fishing park is inevitably smaller compared to the actual sea, so the range of fluctuation is bound to be larger, leading to this result. Taking it one step further, I thought that rather than predicting water temperature solely from daily high and low air temperatures, factoring in wind strength (wind speed) as well would allow for a much more reliable prediction.

In the next post I show you, I am preparing a web service that not only predicts and visualizes pond water temperatures for seven Incheon sea fishing parks I frequently visit—Manjeong Mint, Manjeong Four Seasons, Jeongseong Mini, Ganghwado Four Seasons, Seonjae Fishing Park Open Pond, and Dokdo Mini—but also displays a traffic-light indicator based on the expected catch forecast for the upcoming week. It is almost finished, and I will probably be able to show it to you around next week.

Thank you.
