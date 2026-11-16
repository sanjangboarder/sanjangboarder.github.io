---
title: "3D Rendering the Seonjae Fishing Park Lure Zone Mini Jjiteo Pond for the Winter Season"
date: 2026-11-15
category: "Sea Fishing Tips & Info"
categoryNo: 26
logNo: 224476042623
source: "https://m.blog.naver.com/sanjangboarder/224476042623"
thumbnail: "https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfODUg/MDAxNzk0NTUzNzc5OTM2.YKgVEXITAannitNrRg2sU3IBaL-t6qLrYrbr8poztJQg.o4FlcByCSnWJ0AKthveMTLMqF4MrIHPGdFjjfMWc-EAg.PNG/image.png"
description: "Preparing for winter fishing at Seonjae Fishing Park by 3D rendering the underwater structures and warm-water pipes of the lure and mini float ponds with AI."
lang: "en"
---

Hello, this is Sanjangboarder.

From last winter until the weather warmed up again—right before sea boat fishing season kicked off—there was one place that served as my sanctuary and let me keep fishing even in freezing conditions: Seonjae Fishing Park. It's probably the only spot in Korea that stays open all winter long, making it possible to fish even in the dead of winter.

Rather than the main pond at Seonjae Fishing Park, I usually fish in the smaller pond next to it called the Lure Zone. Starting this year, it's being operated as two separate ponds: the Mini Jjiteo (mini float pond) and the Lureteo (lure pond). While I love lure fishing, I also enjoy float fishing in the mini pond, so if you check my past fishing reports, you'll see I've visited pretty often. Now that the West Sea boat fishing season is nearly wrapping up, I'm planning to head back to Seonjae Fishing Park again haha.

I could just show up and fish like usual, of course, but this season I wanted to make things a little easier when I head back after a while by having a clear view of the underwater terrain—so I decided to try creating a 3D render of the bottom structure of the Lure Zone mini pond. Well, since I have zero knowledge of 3D rendering and don't actually know how to do it myself haha, I gave it a shot using AI. Anyone who uses AI a fair bit could probably build something like this too. I think this might actually be the first attempt of its kind for Seonjae Fishing Park. I also previously made the fish-attractor structure map below, and I planned to build the 3D model based on it.

![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfMTcx/MDAxNzk0NTY1MTYxODUx.3Ftw6JtRSk6kj5CnFoL5VjlD-2VYwUzoygtoCOyS1d4g.U33gooBFMCFnYrEJwQAiRFKZ4l29fEhe-2xo876leTkg.PNG/image.png?type=w800)

Let me start by explaining how I built it. Since I work on it bit by bit whenever I have spare time, it'll probably be finished by the time I actually make my trip to Seonjae Fishing Park. Because I'm building it to my own satisfaction haha, my standards are actually pretty strict.

For the development environment, I spun up a low-spec VM on Amazon, and used `agy`, the CLI version of Google's Antigravity. In other words, I already have a bunch of AI-built projects running as web services in my Amazon Cloud environment, and to hook this into them, you can think of it simply as building it on the Amazon Cloud server using `agy`. The nice thing about this setup is that I can pick up the work anytime 24/7, and because it renders the output on the web, it's super convenient in terms of maintenance and management.

If anyone wants to join in on the development or try it out, I might even open it up slightly—though who would actually ask for that? haha.

So for now, let me show you how it looks while it's still in development.

First, take a look at the Lureteo (lure pond) build. For the baseline layout, I modeled it according to what I checked back in March 2026.

![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfMTEy/MDAxNzk0NTUzNzYzMjAy.VirkZxDNX-x5nM4Ba13nkWqrlzP0ZV848zGW8-bGPs4g.uRGe_hOuvFajanlWfPCPrLPn9pt7kbhdeIK4OhVWPK0g.PNG/image.png?type=w800)
![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfMjg1/MDAxNzk0NTUzNzMzNzI1.xYDVJbjcts3Iz712IybrY_kwdzllCC4t-gOuNSydWPog.Gm4Hy4mv1BGMcpykhKnda1hPHTZ4BKEdO2zzT7I_E-og.PNG/image.png?type=w800)

You can see the bungalows and the positions of the floating net pens marked nicely on the water surface. Since I haven't done proper rendering for each structure or object yet and only put together a rough draft, it still looks pretty crude.

![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfODUg/MDAxNzk0NTUzNzc5OTM2.YKgVEXITAannitNrRg2sU3IBaL-t6qLrYrbr8poztJQg.o4FlcByCSnWJ0AKthveMTLMqF4MrIHPGdFjjfMWc-EAg.PNG/image.png?type=w800)

Still, I put a lot of effort into making the locations of the underwater fish-attractor structures in the Lureteo as accurate as possible.

![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfODIg/MDAxNzk0NTUzNzk2NjY4.Q6ST4taTEQVXxV6gPDvqpFsTQ3Yo-2PHnnhz8hAruU0g.mUQeg2LcPHCoYTc_nV1lFZWk213kIsMQGFVRpYcMGp4g.PNG/image.png?type=w800)

Now next up is the Mini Jjiteo (mini float pond).

I matched everything step by step using the same method. I wonder if anyone will notice the detail of even the warm-water pipes being modeled.

![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfMTE3/MDAxNzk0NTUzODI2MzA3.TTuWMYdq_5EmRJFLNFrrQVEjXumKtQXINDUeoK7kpzgg.uqUW8YEfX4vv2gosS6DrbLCry9zgoE0dpYjYjMxzTx4g.PNG/image.png?type=w800)
![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfMTU0/MDAxNzk0NTUzODE5MjA4.iUEK-hM1VtsRgoEL2mSfZ_U1udORfpDU5UECtRu-mTsg.NT7IPBIiYJFpo0zvZtapugPH-cSPGlM7_8oGn5Rszvsg.PNG/image.png?type=w800)

For the bridges, bungalows, and net pens, I just placed rough temporary shapes for now, yet it's genuinely fun seeing the underwater layout that I've had memorized in my head from visiting Seonjae Fishing Park over the years finally visualized, even in rough form.

![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfMTMx/MDAxNzk0NTUzODU0NTEz.nGIbJX49lefz4Y4zYi4qhJS-k0dQnQSkI8Lngtqz_5Ug.zr-qUFKBzSJFCDYrXVj4PN-902GiGOEZFbLSA1K1-Esg.PNG/image.png?type=w800)

Seeing the heights below the water surface represented accurately and the floating net pens sitting right at the waterline is so cool haha.

![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfNjYg/MDAxNzk0NTUzODgwNTAy.Qyu2X5rGaHR31xmeJeaAmnY4VVC5gSNnXLBcYnfpYw8g.goWfXOC0vr8wLohdBrPMxcX695Ki_pM53j4N9S4keVYg.PNG/image.png?type=w800)

I haven't been able to write many AI-related posts lately, but I've actually been using AI heavily enough that I couldn't go back to the days before it. For the work up to this point, since I'm a Gemini Pro user, I used Google's Antigravity with the 3.8 Flash model to lay out the structure, and because that wasn't quite strong enough for the fine-grained finishing touches, I switched to Argon for the detailed work. Unfortunately, I burned through all of this week's tokens, so I couldn't push the build any further for now.

By the time this post goes live, it'll probably be close to finished. It's a bit of a bummer that it eats up more tokens than expected and interrupts the workflow, but I think you can look forward to my next post featuring much finer modeling details and a pretty solid final result.

![](https://mblogthumb-phinf.pstatic.net/MjAyNjExMTNfODEg/MDAxNzk0NTY1MzAxNDAz.qVW__KDPYg8nAu7wzlkOYhuU-tqRRwKYt7hvgTto9b4g.SCJMMxA3Fkanw_Mc0AtQLHJKBXDaolT0ydpE9XJgLAAg.PNG/SE-5c66f8ca-908a-4a91-9ec0-557ab23aad37.png?type=w800)

Thank you.
