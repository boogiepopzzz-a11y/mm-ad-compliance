# MiraiMind 全地区买量素材风控监控与自动修正插件 (`mm-ad-compliance` v2.2)

> 📦 **一键下载安装包**：前往右侧 [Releases v2.2.0](https://github.com/boogiepopzzz-a11y/mm-ad-compliance/releases/tag/v2.2.0) 或直接下载 [`mm-ad-compliance-v2.2.zip`](https://github.com/boogiepopzzz-a11y/mm-ad-compliance/releases/download/v2.2.0/mm-ad-compliance-v2.2.zip)，解压后双击 `install_windows.bat`（Mac 运行 `bash install_mac_linux.sh`）即可 5 秒完成安装！

装完后，无论你负责 **TC（台湾）/ JP（日本）/ KR（韩国）/ EN（欧美）** 哪个地区，Antigravity 都会按 **TikTok / Google / Meta 三平台统一最严一刀切标准**，在**剧本、提示词、包装、重命名/套版上传等所有环节强制审查**；严禁「今晚/今夜/留宿/过夜/tonight」等暧昧暗示词、严禁「无限制/无过滤/破限/unfiltered/no filter」等违规宣传词、严禁「AI女友/恋爱陪伴」词；一旦触碰红线立即拦截并直接给出合规修正版。

安装脚本同时会**自动检测并联动升级你本机的 `xmp-upload` 插件**（不改动个人配置 `config.json`，自动保留 `.bak` 备份），让**套版和重命名环节自动触发风控体检与代码级硬拦截**！

---

## 一、 5 秒一键安装（发给同事照着做即可）

1. 解压压缩包 `mm-ad-compliance-v2.2.zip`。
2. **Windows 用户**：双击运行文件夹里的 `install_windows.bat`，看到「安装成功」即可关闭。
3. **macOS / Linux 用户**：终端进入解压目录执行 `bash install_mac_linux.sh`。
4. **生效方式**：无需重启 Antigravity，下一轮对话起自动全局生效（可在 Antigravity 左侧 `Skills & Customizations` 中看到 **MiraiMind 全地区买量素材风控监控与自动修正** 已启用）。

> 如需手动安装：将整个 `mm-ad-compliance` 文件夹复制到 `~/.gemini/config/plugins/mm-ad-compliance`（Windows 路径为 `C:\Users\<你的用户名>\.gemini\config\plugins\mm-ad-compliance`），再运行一次 `python patch_xmp_upload.py` 即可联动升级 `xmp-upload`。

---

## 二、 装完后能做什么？

### 0. 自动联动升级 `xmp-upload`（套版 & 重命名双保险）
- **套版/审核①前**：自动抽帧核查露肤、色气表情、未成年学妹制服、伪交互按钮，并跑预检脚本；拟投 TikTok 的新母本默认提醒先单发竖版探路防三尺寸连坐。
- **改名脚本硬拦截（`naming.py build`）**：一旦触发「静态图投 TT」「高危标签（595色气/107性感/521辣妹/562女仆/247猫耳/579囚禁/698NTR/584人妻/508禁忌）投 TT」「真人女友+制服投 TT」「6秒快闪投 TT」，直接打印红灯警告并**阻止 `--apply` 改名**（除非调整渠道剔除 TT，或经人工复核后显式加 `--allow-risk`）。

### 1. 静默全程监控 + 自动修正（无需你手动触发）
只要你在 Antigravity 里写剧情、翻译台词、写人设图/视频提示词、做视频包装或准备 XMP 上传：
- 自动识别目标地区（`TC / JP / KR / EN`）与投放渠道（`TT / GG / FB`）；
- **视觉红线**：拦截正面脖子根部至肚脐露肤、肚脐下至膝盖上露肤（薄丝袜不算遮挡）、胸 > B 罩杯、光脚、色气潮红玩坏脸、胸臀特写运镜；
- **题材与文案红线**：拦截 IP 版权侵权、未成年学妹制服擦边、直球乱伦/囚禁/露骨 NTR、性邀约词与真人约会陪聊口吻；
- **地区专属红线**：
  - **TC**：拦截色气/性感真人女友及 `-GG-` 静态图跨投 TikTok、拦截 6 秒直给视频与三尺寸连坐；
  - **JP**：拦截 Google 不当内容（NTR/肉体交易词）、误导性广告设计与无法接受的商业行为；
  - **KR**：拦截功能介绍类素材的「夸大性或不准确声明」（如完全免费/无限制/100%真人）；
  - **EN**：拦截 Facebook 成人性引诱/性剥削、Google 负面暴力犯罪画面（下毒/审问/深夜求救）、TikTok 受限应用拉踩推广；
- **自动修正**：不只报错，会直接把违规内容改写成高转化且可过审的版本。

### 2. 主动一键体检与批量扫描（随时召唤）
你可以直接把文案、提示词、参考图、视频或待上传文件夹发给 Antigravity，并说：
- `帮我风控检查这段台词，直接改成能过 TikTok 和 Google 的版本`
- `用风控体检扫一下 E:\待上传\ 这批素材的命名和渠道分配有没有风险`
- `这张参考图/分镜提示词投日本区有没有违规点？帮我修正`
