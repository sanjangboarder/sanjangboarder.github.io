---
title: "Analyzing How Water Temperature Affects the Winter Rockfish Season at Incheon Sea Fishing Parks"
date: 2026-12-01
category: "Sea Fishing Tips & Info"
categoryNo: 26
logNo: 224499291598
source: "https://m.blog.naver.com/sanjangboarder/224499291598"
thumbnail: "https://img.sanjangboarder.com/posts/f9/f9699ee6f430fd94d7d14e01.webp"
description: "Analysis of how water temperature affects winter rockfish at Incheon sea fishing parks, using Ansan station and Manjeong Mint pond data."
lang: "en"
---

Hello, this is Sanjangboarder.

It feels like I have been visiting sea fishing parks for about 10 years now. In particular, I have often visited Incheon sea fishing parks during the winter season. This period can really be considered rockfish season. Looking at water temperatures heading into December, they drop below 10°C, and once they usually reach 1–3°C, Incheon sea fishing parks typically close for the season.

Then, around February or March when late winter turns into early spring, they reopen. At that time, the water temperature is usually between 4°C and 6°C. Right around that period, I visited various sea fishing parks in the Incheon area targeting rockfish, and there is one thing I always noticed while going around: even at low water temperatures, there were days when rockfish activity was great and days when it wasn't.

So I organized the effect of water temperature on rockfish activity in my own way—basically as Sanjangboarder's personal theory. There will probably be some points you can relate to, and there may also be parts where you think otherwise. Since this content was put together purely from my own experience by finding commonalities between epic catch days and total blank days and inferring correlations, please keep that in mind as you read.

<div class="image-grid">
<img src="https://img.sanjangboarder.com/posts/0c/0cddcbab67ae4c61103b0770.webp" />
<img src="https://img.sanjangboarder.com/posts/75/7579aba12804e1889810b740.webp" />
</div>

According to my tentative conclusion, water temperature is one of the most important factors in rockfish activity... so if you monitor water temperature well, your chances of improving your catch rate go up.

<div class="image-grid">
<img src="https://img.sanjangboarder.com/posts/c1/c1c824760263a6adc15406ef.webp" />
<img src="https://img.sanjangboarder.com/posts/c1/c1a9001b3d9db81a3c6fec12.webp" />
</div>

So there is something I tried: predicting the pond water temperature of sea fishing parks in the Incheon area. Haha. Manjeong Mint Sea Fishing Park on Yeongjongdo checks its pond water temperature every day at 8:00 AM and posts it on their bulletin board... Based on this data, I created the tables below to look for patterns. You can consider all of it actual measured data. Hahaha.

---

**Collected Data**

First, I was able to collect this data starting from the spring season of 2023... You can think of it as covering late January to March, and mid-November through December. I am going to show a total of four sets of data... I figured the environment closest to the pond water temperature of Incheon sea fishing parks is the water temperature from the Ansan observation station. So based on the Ansan reference water temperature, I collected the daily high and low air temperatures for each date. My plan is to predict the water temperature of sea fishing parks based on that. And since I have three years of ground-truth data from Yeongjongdo Manjeong Mint's pond water temperature measurements, I am going to use this to build a water temperature prediction logic for sea fishing parks.

<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/ba/ba706bff5c6be0f1d3b32aba.webp" />
</div>

---

**Early-Year Water Temperature Patterns**

Looking at spring 2023, Mint Sea Fishing Park's water temperature was always higher than the Ansan reference water temperature. I judge that this happened because measurements started on March 5, when the pond water temperature had already reached 6°C... You will see why when you look at the next year's data.

<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/55/55ca8b60020eeb66f2e7dcf5.webp" />
</div>

For the 2024 spring season, I have data starting from February 25... At that time, the water temperature had not quite reached 6°C, yet it looks like they opened because air temperatures were rising. In other words, around late February, the Ansan water temperature and Mint Sea Fishing Park's water temperature start out almost identical. After that, the pond water temperature climbs higher.

<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/60/60dff00a387ad2abfe5370e4.webp" />
</div>

The patterns for 2025 and 2026 are slightly different. Both opened around a water temperature of 6°C, and in 2025 there were many days where the daily high air temperature was warmer than the Ansan water temperature, showing a pattern where the pond water temperature rose somewhat higher than the Ansan water temperature. In 2026, because there were fewer such days, you can see that the gap in pond water temperature widened a bit more slowly.

<div class="image-grid">
<img src="https://img.sanjangboarder.com/posts/fa/fa7dceeeca10888fd90eb3d8.webp" />
<img src="https://img.sanjangboarder.com/posts/a2/a2448c9d244c1972bbbb67c1.webp" />
</div>

---

**Late-Year Water Temperature Patterns**

The late-year data covers from early November through closing. Starting with winter 2023... already from early November, the pond water temperature is slightly lower than the Ansan water temperature. After that, as the number of days where the daily high air temperature is lower than the Ansan water temperature increases, you can see a pattern where the pond water temperature drops and widens its gap against the open sea temperature. And at the time of closing, the pond water temperature was around 3–6°C.

<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/57/576edee68d8e955cae7daa32.webp" />
</div>

Winter 2024 shows the same pattern. Days where the daily high air temperature exceeded the sea water temperature could be counted on one hand, so you can see the gap between the pond water temperature and sea water temperature widened even further. A completely downward trend is clearly visible. Perhaps because of that, they closed when the water temperature was around 2°C.

<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/fc/fc4d46289a3529e4fe80dc9a.webp" />
</div>

The water temperature pattern in winter 2025 has a slight peculiarity. It dropped quite gradually, and there were quite a few days where the air temperature was higher than the sea water temperature. Especially from December onward, although it was below 6°C, the water temperature remained quite stable, and perhaps because rockfish kept biting thanks to that, they closed around December 28. In other words, we can infer from this that even if the water temperature is low, as long as it holds steady, the fish still bite.

<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/ba/ba631055308c13f8a295bd57.webp" />
</div>

This is the water temperature graph for November 2026. There aren't many days where the daily high air temperature exceeds the Ansan reference sea water temperature. As it warmed up a bit toward the end of November, the sea water temperature stopped dropping and the gap with the pond water temperature narrowed... What is unusual is that around late November, the gap in pond water temperature widened again. This cannot be explained by air temperature alone, and during this period, brutal winds were blowing relentlessly. That means the wind-chill temperature was quite low, which gives us a hint that wind speed is also related.

<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/91/9120609496925a4666dec837.webp" />
</div>

---

To sum things up, the opening of Incheon sea fishing parks begins around a water temperature of 6°C. When it is lower than 6°C, from what I have observed, it seems fine as long as it is in a rising water temperature pattern. And closing usually happens around 2°C; here too, they tend to close a bit earlier during a falling water temperature pattern, and close later when the water temperature stays steady or rises slightly. I think this is data that makes you wonder what kind of correlation exists between rockfish and water temperature.

Also, pond water temperature is higher than sea water temperature when it is rising, and drops earlier when it is falling. In a way, this is only natural because the volume of water in a sea fishing park is inevitably smaller compared to the actual sea, so the range of fluctuation is bound to be larger, leading to this result. Taking it one step further, I thought that rather than predicting water temperature solely from daily high and low air temperatures, factoring in wind strength (wind speed) as well would allow for a much more reliable prediction.

In the next post I show you, I am preparing a web service that not only predicts and visualizes pond water temperatures for seven Incheon sea fishing parks I frequently visit—Manjeong Mint, Manjeong Four Seasons, Jeongseong Mini, Ganghwado Four Seasons, Seonjae Fishing Park Open Pond, and Dokdo Mini—but also displays a traffic-light indicator based on the expected catch forecast for the upcoming week. It is almost finished, and I will probably be able to show it to you around next week.

Thank you.
