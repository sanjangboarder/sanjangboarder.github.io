---
title: "Building an Algorithmic Stock Trading System as an Embedded Dev and Stock Novice - Part 1: Environment Setup"
date: 2026-09-15
category: "IT, Software & Drones"
categoryNo: 33
logNo: 224412358072
source: "https://m.blog.naver.com/sanjangboarder/224412358072"
thumbnail: "https://img.sanjangboarder.com/posts/ba/ba04695424086d084708bec8.webp"
description: "Embedded software engineer and stock novice shares how to set up a 24/7 algorithmic trading system using AWS Lightsail, GitHub CI/CD, agy CLI, and Telegram."
lang: "en"
---

Hello, this is SanjangBorder.

​

I belong to a private investment study group named PlatformK. Until now, I simply entrusted a set amount of funds to CEO Kim for management, but to help members overcome our financial and economic ignorance, CEO Kim recently gave the PlatformK members a specific challenge.

​

I thought, "How hard could it be?" and agreed to try it out... For context, although I have been working as an embedded software engineer for 20 years, I was virtually clueless when it came to web development and the stock market. With this opportunity, I decided to take on the challenge by leveraging AI. It has now been about a week since I started, and after experiencing various hurdles and trial-and-error, solid architectural concepts have started taking shape, so I want to share them one by one.

​

**First Assignment Title**

​

> Build an automated algorithmic trading program implementing the Grid Strategy.
>
> Must execute through a Korea Investment & Securities account.
>
> PlatformK CEO Kim

​

Receiving the assignment made my mind race. While I planned to build it using AI, developing it on my home desktop PC would certainly let me hack it together quickly—but keeping it solely on a home PC would severely restrict when and where I could work on it. I started pondering an environment setup that could run non-stop 24/7 and allow continuous development anytime, anywhere, even from a smartphone. After a day of searching and discussing with AI, I arrived at a clear conclusion.

​

Here are the essential requirements I identified for the software development and operating environment, and how I built them.

​

**Systematic Program Management Through GitHub**

​

To maintain code history, enable rollbacks at any moment, and guarantee stable service operation, I created a Git repository and built a CI pipeline. I set up a private GitHub repository and configured automated pipelines using GitHub Actions.

​

![](https://img.sanjangboarder.com/posts/06/063c2fbb4576e2d9679d57a0.webp)

​

Using GitHub makes source code sharing straightforward and enables effortless project management. For non-traditional developers building software with AI, the importance of software configuration management (version control) might not seem immediately obvious, but letting AI handle repository maintenance makes it so easy that everyone should give it a try.

​

![](https://img.sanjangboarder.com/posts/46/46602bd8b647719fc19a1119.webp)
![](https://img.sanjangboarder.com/posts/b7/b7d7babf5ec2b224dcea8975.webp)

​

****

​

---

​

**Configuring a Free 24/7 Server Environment**

​

Automated algorithmic trading cannot just cater to regular Korean domestic market hours; it must support after-hours sessions and US stock market trading, making continuous, uninterrupted 24/7 service essential. I initially considered dedicated low-power mini PCs or a Mac mini, but recent hardware prices have climbed significantly. Searching for ways to keep overhead low, the service I discovered was Amazon Lightsail. I chose the $12/month instance tier. Since AWS provides $200 in free credits, strategic usage allows you to operate the server for nearly two years completely free of charge.

​

![](https://img.sanjangboarder.com/posts/bd/bd7f32df09545fcd3e940b9c.webp)

​

Please see below for the remote architecture and development environment setup.

​

![](https://img.sanjangboarder.com/posts/ac/ac1faefc673661419000887a.webp)

​

To inspect algorithmic trading statuses through a web dashboard, I allocated an external Static IP address and registered a custom URL on a free dynamic DNS provider.

​

![](https://img.sanjangboarder.com/posts/fa/fa9af0fa394f2532b07fd721.webp)

​

This server was also configured to monitor system resource utilization externally via web interface.

​

![](https://img.sanjangboarder.com/posts/c1/c1650a8ac47c6c98c7b18db3.webp)

​

---

​

**Uniform Software Development Environment Accessible Anywhere, Anytime**

​

Previously, I wrote software by installing tools like GitHub Copilot or Google Antigravity locally on my desktop PC. However, the fatal limitation was having to be physically seated in front of that computer. Because algorithmic trading operates non-stop, I wanted the development environment itself to be accessible 24/7 from anywhere. To achieve this, I installed agy (Antigravity CLI) directly inside the Amazon cloud instance, allowing me to connect via SSH and code on the go.

​

![](https://img.sanjangboarder.com/posts/02/02ddf2e6bb9bc74df55f9cfc.webp)

​

Once Antigravity CLI is installed on the Amazon Lightsail instance, it can be driven seamlessly in a terminal environment as shown below. You can log in via SSH from a PC, or open an SSH terminal app on a smartphone or tablet to manage development within an identical environment.

​

![](https://img.sanjangboarder.com/posts/a5/a5c681f831f23918c7385947.webp)

​

---

​

**Service Monitoring and Emergency Control via Web Dashboard and Telegram**

​

I connected both a web dashboard and Telegram to the automated trading service to enable emergency stops and strategy modifications. While accessing the terminal via SSH on a phone or laptop is always an option, in urgent scenarios, being able to monitor state and trigger emergency overrides with simple chat messages is invaluable.

​

The web interface is structured to let me adjust various operational parameters and trading strategies required for automated order execution.

​

![](https://img.sanjangboarder.com/posts/ba/ba04695424086d084708bec8.webp)

​

Web Dashboard View

​

Telegram provides effortless, push-notification-based monitoring anytime, anywhere.

​

![](https://img.sanjangboarder.com/posts/0e/0e91fd868e9caa063884f745.webp)
![](https://img.sanjangboarder.com/posts/60/60f5131dc5eae00b913347c8.webp)

​

---

​

To be clear, I am still an absolute beginner in investing with zero formal knowledge of stock market theory. While the current automated trading program looks neat and functional, formulating strategies that consistently generate real profit is something I am only beginning to learn—and it really is the hardest part. Nowadays, however, if you have the determination, modern AI makes assembling this entire setup surprisingly straightforward.

​

It has been running for about a week now. The initial foundational setup took only about two hours with AI assistance. Since then, I have been gradually resolving bugs, implementing trading strategies I am studying, and testing them one by one. It is truly astounding how easy it has become to build an algorithmic trading platform that would have seemed impossible for an individual just a few years ago.

​

My target return is 1% per month! I am testing short-term strategies without excessive greed, and if I achieve worthwhile results, I will be sure to share another update.

​

Thank you!
