---
title: "All My AI Agents in One Room: Building a Self-Hosted Multi-AI Group Chat on a Personal Server"
date: 2026-12-26
category: "AI, Software Dev & DevOps"
categoryNo: 27
logNo: 224531529644
source: "https://m.blog.naver.com/sanjangboarder/224531529644"
thumbnail: "https://img.sanjangboarder.com/posts/3e/3e9123838b8d992382599c10.webp"
description: "Built a self-hosted multi-AI group chat hub (SB-Javis) linking Jarvis, Pickle, Muse, Gemini, and Bird with 2FA, MCP, night sleep mode, and SQLite."
lang: "en"
---

Hello, this is Sanjangboarder.



Lately, using multiple AI agent services at the same time has been surprisingly inconvenient. Checking Naver Mail in one place, managing social media in another, and switching apps again for the Google or Meta ecosystems constantly breaks my workflow.


<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/0a/0af663be8aea92f5630e89b5.webp" />
</div>

Then I came across AI group chat services like SetTalk, and since I am already running my own personal server, I figured why not build one myself tailored to my exact needs? After tinkering with it in my spare time for a few days, I launched my own group chat room bringing five AI agents together in one place: Jarvis, Pickle, Muse, Gemini, and Bird.


<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/d7/d7def78486c7665d691dffee.webp" />
</div>

[📷 Photo Placement (1 single image): sb\_javis\_architecture\_diagram\_v3\_1797744063063.jpg - Overall architecture diagram of the personal-server-based multi-AI agent group chat]

The architecture is actually simpler than you might think. A personal server hub (SB-Javis) sits in the center acting as a message bus, and I connect from my smartphone, PC web browser, or Telegram to issue commands. Jarvis runs directly on the server's built-in engine, Pickle connects via REST API, Muse and Gemini use MCP connectors, and Bird—since direct invocation is still tricky—is linked through a read-only notification board bridge.


<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/53/53655eb04b321be35c985cd1.webp" />
</div>

[📷 Photo Guide: Full screenshot of the live group chat main screen (showing the 5 AI official icons and usage bars on the left alongside the central conversation timeline at a glance)]


<div class="image-grid">
<img src="https://img.sanjangboarder.com/posts/1e/1e9f583d43221f6dc169fde9.webp" />
<img src="https://img.sanjangboarder.com/posts/e1/e100a61fb776b65d87d86495.webp" />
</div>



While building this, what I focused on most was security and control. Because it is a hub connected to multiple accounts, I enabled 2FA authentication by default and issued individual tokens for each agent so any of them can be revoked at any time. I also added a call-limit guard (max\_hops) to keep the AIs from calling one another in an endless loop.


<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/6a/6a890c7d433d3e4d81f72b71.webp" />
</div>



Once I actually put it into operation, I noticed external AIs kept pinging and checking in even in the middle of the night. Not wanting to leave that running needlessly, I added a night sleep mode that quietly returns empty responses from 11:00 PM to 8:00 AM. I also set up the participating AI list on the left to show each agent's official icon along with its daily usage (%), making it easy to see at a glance who has been doing how much work today.


<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/99/991ab0130b81a67bc83c48cb.webp" />
</div>

I also put quite a bit of care into usability. Switching between dark and light themes is built in, of course, and I placed a copy icon in the top-right corner of each chat bubble while polishing direct clipboard image pasting and file attachments. Grouping font size, send key, per-AI permission levels, default models, night sleep mode, and chat backup exports under a single settings button at the top makes it surprisingly comfortable to use on mobile as well.

[📷 Photo Guide: Place two images side by side showing the unified settings (⚙️ Settings) popup screen and the mobile web interface]



Compared to commercial services, the biggest advantages are definitely data sovereignty and freedom. Having all chat logs and attachments stored in SQLite on my own server gives me peace of mind, and being able to tie together the AIs I already use without extra subscription fees is a huge plus. Above all, what I love most is being able to fine-tune detailed rules to match my daily routine—like an 8:10 AM report, an 8:30 AM unified briefing, and overnight sleep mode.


<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/1c/1c21ccddf7002ec9fba6e45e.webp" />
</div>



There are still some agents like Bird that are not fully automated yet, so I plan to keep refining the setup. I hope this serves as a helpful reference for anyone building their own personal team of AI assistants.


<div class="single-image">
<img src="https://img.sanjangboarder.com/posts/7c/7c03a5448c86ee16b48eff85.webp" />
</div>

Thank you.
