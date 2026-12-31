<a href="https://lkun45598-lgtm.github.io/"><picture><source media="(max-width: 600px)" srcset="./assets/sea/sea-mobile.webp"><img src="./assets/sea/sea.webp" width="100%" alt="ZhengLei. Diffusion models and data assimilation"></picture></a>

I’m an undergraduate studying artificial intelligence at [South China Agricultural University](https://www.scau.edu.cn/). My research interests are **scientific machine learning** and **data assimilation**.

I use diffusion models to reconstruct sea surface temperatures, seismic wavefields and fluid flows. My current focus is estimating ocean temperatures where clouds obscure infrared satellite observations.

[Projects](https://lkun45598-lgtm.github.io/#work) &nbsp; · &nbsp; [中文主页](https://lkun45598-lgtm.github.io/?lang=zh) &nbsp; · &nbsp; [Email](mailto:lkun45598@gmail.com)

### Research projects

<a href="https://github.com/lkun45598-lgtm/SST_Diffusion_Temporal"><picture><source media="(min-width: 740px)" srcset="./assets/fields/temperature.webp 3x"><source srcset="./assets/fields/temperature.webp 1x"><img align="right" src="./assets/fields/temperature.webp" alt="Simulated sea surface temperature with cloud gaps beside the complete field"></picture></a>
**Sea surface temperature beneath clouds**

I started with [single satellite images](https://github.com/lkun45598-lgtm/SST_Reconstruction_Diffusion). Fine-tuning my [12-frame model](https://github.com/lkun45598-lgtm/SST_Diffusion_Temporal) cut RMSE by **[22%](https://github.com/lkun45598-lgtm/SST_Diffusion_Temporal/blob/main/docs/legacy_edm.md)** on artificially masked pixels, yet errors in local temperature differences grew. I now study [hourly changes and ocean fronts](https://github.com/lkun45598-lgtm/SST_Diffusion_Temporal/tree/main/physres).<br clear="right">

<a href="https://github.com/lkun45598-lgtm/Wave_movie"><picture><source media="(min-width: 740px)" srcset="./assets/fields/wavefield.webp 3x"><source srcset="./assets/fields/wavefield.webp 1x"><img align="right" src="./assets/fields/wavefield.webp" alt="Wavefront at the same time in independent 50 by 37 and 200 by 148 simulations"></picture></a>
**Seismic wavefield super-resolution**

I trained [Wavelet-ResShift](https://github.com/lkun45598-lgtm/Wave_movie) on independent coarse and fine simulations to recover three velocity components from one snapshot. On 23 held-out New Zealand earthquakes, it achieved **[17% lower RMSE](https://github.com/lkun45598-lgtm/Wave_movie/blob/final/docs/FINAL_MODEL_METRICS_SUMMARY.md)** than EDM.<br clear="right">

<a href="https://github.com/lkun45598-lgtm/Reconstruction-Diffusion-Assimilation-"><picture><source media="(min-width: 740px)" srcset="./assets/fields/vorticity.webp 3x"><source srcset="./assets/fields/vorticity.webp 1x"><img align="right" src="./assets/fields/vorticity.webp" alt="A sample of one percent of the grid points beside the complete simulated vorticity field"></picture></a>
**Tracking fluid flow with sparse sensors**

If sensors cover [1% of the grid](https://github.com/lkun45598-lgtm/Reconstruction-Diffusion-Assimilation-), how well can we track the other 99%? I use a diffusion model to correct each forecast with fresh observations. At every [assimilation step](https://github.com/lkun45598-lgtm/Reconstruction-Diffusion-Assimilation-/blob/main/src/rdda/cycle.py), I measure the error where there are no sensors.<br clear="right">

<sub>These illustrations pair simulated inputs with reference fields. [Try the interactive comparisons](https://lkun45598-lgtm.github.io/#research)</sub>

### Software and robotics

**[TokenVane](https://github.com/lkun45598-lgtm/TokenVane)** · I built this to see what each coding project costs across AI models, on my computer and on remote servers.

**[RecallWiki](https://github.com/lkun45598-lgtm/RecallWiki)** · When I switch AI assistants, they can trace a project decision back to the exact page or line I used.

**[Mercury X1](https://github.com/lkun45598-lgtm/Robotic)** · I programmed a robot to find a pen with stereo cameras, pick it up, deliver it to another table and navigate home.

### On GitHub

<picture><source media="(max-width: 600px)" srcset="./stats/github-stats-mobile.svg"/><img src="./stats/github-stats.svg" width="100%" alt="GitHub overview: repositories, stars, followers and contributions over 365 days"/></picture>

<picture><source media="(prefers-reduced-motion: reduce)" srcset="./assets/snake-static.svg"/><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lkun45598-lgtm/lkun45598-lgtm/output/github-contribution-grid-snake-dark.svg"/><img src="https://raw.githubusercontent.com/lkun45598-lgtm/lkun45598-lgtm/output/github-contribution-grid-snake.svg" width="100%" alt="Animated GitHub contribution snake"/></picture>

<p align="center" class="contribution-summary">Current streak <b>2 days</b> &nbsp; / &nbsp; Longest <b>20 days</b> &nbsp; / &nbsp; <b>154 active days</b></p>

<a id="star-history"></a>

<picture><source media="(max-width: 600px)" srcset="./stats/star-history-mobile.svg"/><img src="./stats/star-history.svg" width="100%" alt="Star history for selected high-star public repositories"/></picture>

<details>
<summary><b>Languages, 3D calendar and recent updates</b></summary>

<picture><source media="(max-width: 600px)" srcset="./stats/languages-mobile.svg"/><img src="./stats/languages.svg" width="100%" alt="Language composition across all owned public and private repositories, including forks and Jupyter notebooks"/></picture>

<img src="./profile-3d-contrib/profile-green-animate.svg" width="100%" alt="Isometric 3D contribution calendar"/>

### Recent public updates

<a href="https://github.com/lkun45598-lgtm?tab=repositories"><img src="./stats/repo-activity.svg" width="100%" alt="Last public push dates for the four linked projects"/></a>

Repository and language totals include my public and private repositories, forks and notebooks. Private data appears only in aggregate. The streaks cover 365 days. Star history uses the timestamps of current stargazers on selected public repositories.

The sailboat banner is AI-generated. The project figures and interactive comparisons use illustrative simulations. [NASA PACE](https://pace.oceansciences.org/gallery_more.htm?id=2214) provides a satellite view of a Gulf Stream eddy. TokenVane is built on [CC Switch](https://github.com/farion1231/cc-switch).

</details>
