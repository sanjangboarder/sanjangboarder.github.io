---
title: "3D Rendering the Seonjae Fishing Park Lure Zone Mini Jjiteo Pond for the Winter Season"
date: 2026-11-15
category: "Sea Fishing Tips & Info"
categoryNo: 26
logNo: 224476042623
source: "https://m.blog.naver.com/sanjangboarder/224476042623"
thumbnail: "https://img.sanjangboarder.com/posts/fb/fbab965366f4aca3ef6f409e.webp"
description: "Preparing for winter fishing at Seonjae Fishing Park by 3D rendering the underwater structures and warm-water pipes of the lure and mini float ponds with AI."
lang: "en"
---

Hello, this is Sanjangboarder.

From last winter until the weather warmed up again—right before sea boat fishing season kicked off—there was one place that served as my sanctuary and let me keep fishing even in freezing conditions: Seonjae Fishing Park. It's probably the only spot in Korea that stays open all winter long, making it possible to fish even in the dead of winter.

Rather than the main pond at Seonjae Fishing Park, I usually fish in the smaller pond next to it called the Lure Zone. Starting this year, it's being operated as two separate ponds: the Mini Jjiteo (mini float pond) and the Lureteo (lure pond). While I love lure fishing, I also enjoy float fishing in the mini pond, so if you check my past fishing reports, you'll see I've visited pretty often. Now that the West Sea boat fishing season is nearly wrapping up, I'm planning to head back to Seonjae Fishing Park again haha.

I could just show up and fish like usual, of course, but this season I wanted to make things a little easier when I head back after a while by having a clear view of the underwater terrain—so I decided to try creating a 3D render of the bottom structure of the Lure Zone mini pond. Well, since I have zero knowledge of 3D rendering and don't actually know how to do it myself haha, I gave it a shot using AI. Anyone who uses AI a fair bit could probably build something like this too. I think this might actually be the first attempt of its kind for Seonjae Fishing Park. I also previously made the fish-attractor structure map below, and I planned to build the 3D model based on it.

![](https://img.sanjangboarder.com/posts/aa/aaaf2eb65653747aafcb89c6.webp)

Let me start by explaining how I built it. Since I work on it bit by bit whenever I have spare time, it'll probably be finished by the time I actually make my trip to Seonjae Fishing Park. Because I'm building it to my own satisfaction haha, my standards are actually pretty strict.

For the development environment, I spun up a low-spec VM on Amazon, and used `agy`, the CLI version of Google's Antigravity. In other words, I already have a bunch of AI-built projects running as web services in my Amazon Cloud environment, and to hook this into them, you can think of it simply as building it on the Amazon Cloud server using `agy`. The nice thing about this setup is that I can pick up the work anytime 24/7, and because it renders the output on the web, it's super convenient in terms of maintenance and management.

If anyone wants to join in on the development or try it out, I might even open it up slightly—though who would actually ask for that? haha.

So for now, let me show you how it looks while it's still in development.

First, take a look at the Lureteo (lure pond) build. For the baseline layout, I modeled it according to what I checked back in March 2026.

![](https://img.sanjangboarder.com/posts/51/511b9ba75b3b3fd690513e3b.webp)
![](https://img.sanjangboarder.com/posts/a7/a72cab45e66b00b0028dd93c.webp)

You can see the bungalows and the positions of the floating net pens marked nicely on the water surface. Since I haven't done proper rendering for each structure or object yet and only put together a rough draft, it still looks pretty crude.

![](https://img.sanjangboarder.com/posts/fb/fbab965366f4aca3ef6f409e.webp)

Still, I put a lot of effort into making the locations of the underwater fish-attractor structures in the Lureteo as accurate as possible.

![](https://img.sanjangboarder.com/posts/5d/5d8cfa0c9a52dafe67bb9e37.webp)

Now next up is the Mini Jjiteo (mini float pond).

I matched everything step by step using the same method. I wonder if anyone will notice the detail of even the warm-water pipes being modeled.

![](https://img.sanjangboarder.com/posts/9f/9f920051f27b5a3e41b15587.webp)
![](https://img.sanjangboarder.com/posts/6f/6f4d1e7c310998705b62c2a4.webp)

For the bridges, bungalows, and net pens, I just placed rough temporary shapes for now, yet it's genuinely fun seeing the underwater layout that I've had memorized in my head from visiting Seonjae Fishing Park over the years finally visualized, even in rough form.

![](https://img.sanjangboarder.com/posts/f7/f7478bb13e354d0605e76215.webp)

Seeing the heights below the water surface represented accurately and the floating net pens sitting right at the waterline is so cool haha.

![](https://img.sanjangboarder.com/posts/e4/e4d4dfc04d41148cc3ead9f9.webp)

I haven't been able to write many AI-related posts lately, but I've actually been using AI heavily enough that I couldn't go back to the days before it. For the work up to this point, since I'm a Gemini Pro user, I used Google's Antigravity with the 3.8 Flash model to lay out the structure, and because that wasn't quite strong enough for the fine-grained finishing touches, I switched to Argon for the detailed work. Unfortunately, I burned through all of this week's tokens, so I couldn't push the build any further for now.

By the time this post goes live, it'll probably be close to finished. It's a bit of a bummer that it eats up more tokens than expected and interrupts the workflow, but I think you can look forward to my next post featuring much finer modeling details and a pretty solid final result.

![](https://img.sanjangboarder.com/posts/2d/2de96bbdba91735313060323.webp)

Thank you.
