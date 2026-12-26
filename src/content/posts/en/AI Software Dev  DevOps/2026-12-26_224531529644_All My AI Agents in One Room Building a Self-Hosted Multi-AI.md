---
title: "All My AI Agents in One Room: Building a Self-Hosted Multi-AI Group Chat on a Personal Server"
date: 2026-12-26
category: "AI, Software Dev & DevOps"
categoryNo: 27
logNo: 224531529644
source: "https://m.blog.naver.com/sanjangboarder/224531529644"
thumbnail: "https://blogthumb.pstatic.net/MjAyNjEyMjBfNzYg/MDAxNzk3NzQ0MTc1NTEx.7IGOWLMAiRZi-4Qvzyqne7WPKV98VB6dsvWVPvQruWwg.oArCC0VRA57zoMDJ4ExIHwRX5GNtJ84tR1ppGG7ZR28g.PNG/image.png?type=w2"
description: "Built a self-hosted multi-AI group chat hub (SB-Javis) linking Jarvis, Pickle, Muse, Gemini, and Bird with 2FA, MCP, night sleep mode, and SQLite."
lang: "en"
---

Hello, this is Sanjangboarder.



Lately, using multiple AI agent services at the same time has been surprisingly inconvenient. Checking Naver Mail in one place, managing social media in another, and switching apps again for the Google or Meta ecosystems constantly breaks my workflow.


<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfNzYg/MDAxNzk3NzQ0MTc1NTEx.7IGOWLMAiRZi-4Qvzyqne7WPKV98VB6dsvWVPvQruWwg.oArCC0VRA57zoMDJ4ExIHwRX5GNtJ84tR1ppGG7ZR28g.PNG/image.png?type=w800" />
</div>

Then I came across AI group chat services like SetTalk, and since I am already running my own personal server, I figured why not build one myself tailored to my exact needs? After tinkering with it in my spare time for a few days, I launched my own group chat room bringing five AI agents together in one place: Jarvis, Pickle, Muse, Gemini, and Bird.


<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfMTgy/MDAxNzk3NzQ0MjczNjky.748xQrO2_T6TjlLNbhQp9j_YPQv_v5gvyZ9b_2ALkEMg.h2YN8NlLEoPwTWgewK7HHGUxD0hIsUxcy9t8aMpLVZ0g.PNG/image.png?type=w800" />
</div>

[📷 Photo Placement (1 single image): sb\_javis\_architecture\_diagram\_v3\_1797744063063.jpg - Overall architecture diagram of the personal-server-based multi-AI agent group chat]

The architecture is actually simpler than you might think. A personal server hub (SB-Javis) sits in the center acting as a message bus, and I connect from my smartphone, PC web browser, or Telegram to issue commands. Jarvis runs directly on the server's built-in engine, Pickle connects via REST API, Muse and Gemini use MCP connectors, and Bird—since direct invocation is still tricky—is linked through a read-only notification board bridge.


<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfMjU1/MDAxNzk3NzQ0ODEwMzc0.Emh8lWlopGpmmS9eicHkWd4WUqz6TlCDGz0rUW5xGSwg.bAbuedmOrR7af9ZLgNyCuqU-q85IjGaDJrJ0hbOhUIYg.PNG/image.png?type=w800" />
</div>

[📷 Photo Guide: Full screenshot of the live group chat main screen (showing the 5 AI official icons and usage bars on the left alongside the central conversation timeline at a glance)]


<div class="image-grid">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfMjMw/MDAxNzk3NzQ0OTgzNTgz.YdQIx_mIhxgUgNA_j8PL-olA9yKVjSEmjCoP6ysOzUMg.wvXbgDPHp7FR7T49VunQUDSoETPSAsryZGt9DSruUXcg.PNG/image.png?type=w800" />
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfMTUx/MDAxNzk3NzQ0NDY3MDcz.kX0UW5odGiUHMhwY6OCpFaxniDeVfhlqPdIYGj6cckEg.Czk5WzbUs2yRUoK3OxwL4zvMdmGtbfRbm3bxzW4hxrMg.PNG/image.png?type=w800" />
</div>



While building this, what I focused on most was security and control. Because it is a hub connected to multiple accounts, I enabled 2FA authentication by default and issued individual tokens for each agent so any of them can be revoked at any time. I also added a call-limit guard (max\_hops) to keep the AIs from calling one another in an endless loop.


<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfMTUz/MDAxNzk3NzQ0NDk2MTQ2.hcPb1zvx0Jhbz5_t_I9eZzlPDE-OY1YK_NUZhnDWxt4g.i11UsWoOfES1rlWMXFXTLklle3ZJMty7vD81KMoqAqgg.PNG/image.png?type=w800" />
</div>



Once I actually put it into operation, I noticed external AIs kept pinging and checking in even in the middle of the night. Not wanting to leave that running needlessly, I added a night sleep mode that quietly returns empty responses from 11:00 PM to 8:00 AM. I also set up the participating AI list on the left to show each agent's official icon along with its daily usage (%), making it easy to see at a glance who has been doing how much work today.


<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfMTM5/MDAxNzk3NzQ0NTIyMDEy.FOb_pG2eGjoAOaC0cz7Natl29pufPIfXb3puri-bhLsg.qsRm5jOHEstlFUYp9JCKVHGLPhvF_7pal2jxVjNxB4Eg.PNG/image.png?type=w800" />
</div>

I also put quite a bit of care into usability. Switching between dark and light themes is built in, of course, and I placed a copy icon in the top-right corner of each chat bubble while polishing direct clipboard image pasting and file attachments. Grouping font size, send key, per-AI permission levels, default models, night sleep mode, and chat backup exports under a single settings button at the top makes it surprisingly comfortable to use on mobile as well.

[📷 Photo Guide: Place two images side by side showing the unified settings (⚙️ Settings) popup screen and the mobile web interface]



Compared to commercial services, the biggest advantages are definitely data sovereignty and freedom. Having all chat logs and attachments stored in SQLite on my own server gives me peace of mind, and being able to tie together the AIs I already use without extra subscription fees is a huge plus. Above all, what I love most is being able to fine-tune detailed rules to match my daily routine—like an 8:10 AM report, an 8:30 AM unified briefing, and overnight sleep mode.


<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfMjM5/MDAxNzk3NzQ0NjA1NDIz.fUfwjNpK3ehM3pYrMXdWkt6EmXGBL9Cah7r5ShAYEocg.Mwxki3Kn0nWUOidS69z3rO2JtuThUgFp1-WNzhPnLSsg.PNG/image.png?type=w800" />
</div>



There are still some agents like Bird that are not fully automated yet, so I plan to keep refining the setup. I hope this serves as a helpful reference for anyone building their own personal team of AI assistants.


<div class="single-image">
<img src="https://mblogthumb-phinf.pstatic.net/MjAyNjEyMjBfMTI4/MDAxNzk3NzQ0NjM2MTE0.H4DRH_FBe7c_CJlzQg0heaV2Zt-L7IYHZ0dSI_Htqpog._rP-APHlvfe7cBxDNy2eS1tFHAcC7gER3QcYTPt91rMg.PNG/image.png?type=w800" />
</div>

Thank you.
