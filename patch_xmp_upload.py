#!/usr/bin/env python3
"""
自动检测本机 Antigravity 的 xmp-upload 技能并幂等注入风控检查门禁：
  1. 在 xmp-upload/SKILL.md 注入套版前 & 改名前自动风控体检规则（可重复运行，不重复追加）
  2. 在 xmp-upload/scripts/naming.py 注入代码级风控硬拦截（图片禁 TT、高危标签禁 TT、6秒/真人女友制服熔断、方横防连坐提醒）
  3. 绝不改动用户的 config.json、folder_ids.json 或历史归档；修改前自动保留 .bak 备份
"""
import argparse
import os
import re
import shutil
import sys
from pathlib import Path

MD_START = "<!-- mm-ad-compliance:start -->"
MD_END = "<!-- mm-ad-compliance:end -->"

MD_BLOCK = f"""{MD_START}
> **🛡️ 已接入 `mm-ad-compliance` v2.2 全地区强制风控门禁（剧本 / 提示词 / 套版 / 重命名 / 上传全环节强制审查，三平台统一最严一刀切）**：
> 1. **套版与审核①前强制体检**：抽帧检查视觉尺度（正面脖子根部至肚脐不露肤、肚脐下至膝盖上不露肤、薄丝袜不算遮挡、胸 ≤ B、不光脚、无色气潮红表情与胸臀特写、无假来电/假关闭叉号/伪交互双选项按钮），并**强制运行** `~/.gemini/config/plugins/mm-ad-compliance/skills/mm-compliance-audit/scripts/check_compliance.py` 扫描全部待处理素材。
> 2. **全渠道一刀切禁词与高危特征拦截（严禁“仅投 GG”放宽）**：
>    - **严禁「今晚/今夜/留宿/过夜/tonight/今晩/오늘 밤」等暧昧时间空间暗示词**；
>    - **严禁「无限制/无过滤/无审查/破限/unfiltered/no filter/uncensored/無制限/무제한」等受限应用与夸大违规词**；
>    - **严禁「AI女友/恋爱陪伴/陪聊/调教」定位词**，统一锚定 MiraiMind 虚拟角色 AI 互动剧情体验；
>    - **静态图片（`P` / `AI产线`）**：绝对禁止投 `TT`；
>    - **高危标签/特征熔断**：含 `595:色氣`、`107:性感`、`521:辣妹`、`562:女僕`、`247:貓耳`、`579:囚禁`、`698:NTR`、`584:人妻`、`508:禁忌之戀`，或「真人+`565:女友`+`46:制服`」、或「6秒无剧情快闪视频」，一律判定不合规并拦截，要求脱敏重做。
> 3. **防三尺寸连坐**：新视频母本在审核①默认建议**先只传 `竖版` 探路过审满 48 小时**后再补套 `方/横`；若任一尺寸拒审，立即用 `revoke.py "{{T编号}}"` 全变体联动撤回。
> 4. **重命名代码级硬拦截**：`scripts/naming.py build` 已内置强制风控检查，命中高危标签或「今晚/无限制/无过滤/AI女友」等禁词时会自动阻断 `--apply`（如确需人工确认后放行，须由用户明确授权并显式加 `--allow-risk`）。
{MD_END}"""

PY_START = "# === mm-ad-compliance:start ==="
PY_END = "# === mm-ad-compliance:end ==="

PY_HELPER = f"""{PY_START}
MM_TT_BLOCK_TAGS = {{
    595: '色氣', 107: '性感', 521: '辣妹', 562: '女僕', 247: '貓耳',
    579: '囚禁', 698: 'NTR', 584: '人妻', 508: '禁忌之戀',
}}
MM_ALL_WARN_TAGS = {{579: '囚禁', 698: 'NTR', 508: '禁忌之戀'}}
MM_RISK_NAME_RE = re.compile(
    r'(今晚|今夜|留宿|过夜|過夜|陪睡|同床|上床|tonight|今晩|오늘\s*밤|'
    r'无限制|無限制|无过滤|無過濾|无审查|無審查|无禁忌|無禁忌|破限|不设限|不設限|無制限|무제한|unfiltered|no\s*filter|no\s*limits|unlimited|uncensored|nsfw|'
    r'AI女友|AI男友|AI戀人|AI恋人|虛擬女友|虚拟女友|戀愛陪伴|恋爱陪伴|陪聊|調教|调教|'
    r'低胸|乳沟|乳溝|黑丝|黑絲|色气|色氣|娇喘|嬌喘|越界的哥哥|妈妈新男友|媽媽新男友|囚禁|绑架|毒死丈夫|黑板拉踩|假来电|假來電)',
    re.IGNORECASE,
)


def _mm_compliance_check(a, chans, ids, dur, size):
    allow_risk = bool(getattr(a, 'allow_risk', False))
    blocks, warns = [], []
    if a.form == 'P' and 'TT' in chans:
        blocks.append('静态图片(P) 严禁命名/投放到 TikTok(TT)，请仅保留 GG')
    hit_all_tags = [f'{{i}}:{{MM_TT_BLOCK_TAGS[i]}}' for i in ids if i in MM_TT_BLOCK_TAGS]
    if hit_all_tags:
        blocks.append(f'命中三平台高危标签 {{", ".join(hit_all_tags)}}（按统一最严标准全渠道拦截，建议脱敏重做）')
    if a.style == '真人' and 565 in ids and (46 in ids or 595 in ids or 107 in ids):
        blocks.append('真人画风 + 女友(565) + 制服/色气/性感 组合极高危，全渠道拦截')
    if dur == '6秒':
        blocks.append('6秒超短快闪视频无剧情缓冲，极易判性暗示，建议改为 ≥15秒剧情版')
    m_kw = MM_RISK_NAME_RE.search(os.path.basename(str(getattr(a, 'video', ''))))
    if m_kw:
        blocks.append(f'源文件名命中高危禁词「{{m_kw.group(0)}}」（严禁今晚/夜宿、无限制/无过滤、AI女友、擦边词），请先修改文案与文件名')
    if size in ('方', '横') and 'TT' in chans:
        warns.append(f'防连坐提醒：新母本建议先只发竖版测审满 48h，过审后再补套「{{size}}」版')
    if 650 in ids and 46 in ids:
        warns.append('命中 學妹(650)+制服(46)，请确认角色为成年大学生且无伪交互按钮/低胸短裙露肤')
    for w in warns:
        print(f'⚠️ [风控提醒] {{w}}')
    if blocks:
        for b in blocks:
            print(f'🚫 [风控拦截] {{b}}')
        if getattr(a, 'apply', False) and not allow_risk:
            sys.exit('风控拦截：本次重命名触发 v2.2 强制风控红线，已阻止 --apply。请先修正素材/文件名/标签，或经人工复核后显式加 --allow-risk 放行。')
{PY_END}"""


def find_xmp_upload_dirs(explicit: str = None):
    if explicit:
        p = Path(explicit).expanduser().resolve()
        return [p] if (p / "SKILL.md").exists() else []
    home = Path.home()
    candidates = [
        home / ".gemini" / "config" / "skills" / "xmp-upload",
        home / ".gemini" / "skills" / "xmp-upload",
    ]
    plugins_dir = home / ".gemini" / "config" / "plugins"
    if plugins_dir.exists():
        for sub in plugins_dir.iterdir():
            cand = sub / "skills" / "xmp-upload"
            if cand.exists():
                candidates.append(cand)
    found = []
    seen = set()
    for c in candidates:
        if (c / "SKILL.md").exists():
            rc = str(c.resolve()).lower()
            if rc not in seen:
                seen.add(rc)
                found.append(c.resolve())
    return found


def patch_skill_md(skill_md: Path):
    text = skill_md.read_text(encoding="utf-8")
    bak = skill_md.with_suffix(".md.bak")
    if not bak.exists():
        shutil.copy2(skill_md, bak)

    if MD_START in text and MD_END in text:
        new_text = re.sub(
            re.escape(MD_START) + r".*?" + re.escape(MD_END),
            lambda _: MD_BLOCK,
            text,
            flags=re.DOTALL,
        )
        action = "已更新"
    else:
        # Insert right after first H1 heading line
        m = re.search(r"^(# .+)$", text, flags=re.MULTILINE)
        if m:
            pos = m.end()
            new_text = text[:pos] + "\n\n" + MD_BLOCK + text[pos:]
        else:
            new_text = MD_BLOCK + "\n\n" + text
        action = "已注入"

    skill_md.write_text(new_text, encoding="utf-8")
    print(f"  [OK] SKILL.md {action}风控门禁: {skill_md}")


def patch_naming_py(naming_py: Path):
    if not naming_py.exists():
        print(f"  [跳过] 未找到 {naming_py}")
        return
    text = naming_py.read_text(encoding="utf-8")
    bak = naming_py.with_suffix(".py.bak")
    if not bak.exists():
        shutil.copy2(naming_py, bak)

    # 1. Insert or update helper block right before `def build(`
    if PY_START in text and PY_END in text:
        text = re.sub(
            re.escape(PY_START) + r".*?" + re.escape(PY_END),
            lambda _: PY_HELPER,
            text,
            flags=re.DOTALL,
        )
        action = "已更新"
    else:
        idx = text.find("def build(")
        if idx == -1:
            print(f"  [跳过] {naming_py} 结构不匹配，未修改脚本（SKILL.md 规则仍生效）")
            return
        text = text[:idx] + PY_HELPER + "\n\n\n" + text[idx:]
        action = "已注入"

    # 2. Ensure `_mm_compliance_check(a, chans, ids, dur, size)` is called in build()
    call_line = "    _mm_compliance_check(a, chans, ids, dur, size)"
    if call_line not in text:
        anchor = "    if errs:\n        sys.exit('命名校验失败:\\n- ' + '\\n- '.join(errs))"
        if anchor in text:
            text = text.replace(anchor, anchor + "\n" + call_line, 1)
        else:
            # Fallback: before `parts = (`
            anchor2 = "    parts = ("
            if anchor2 in text:
                text = text.replace(anchor2, call_line + "\n" + anchor2, 1)

    # 3. Ensure `--allow-risk` CLI flag exists in build argparser
    if "--allow-risk" not in text:
        flag_anchor = "ap.add_argument('--apply', action='store_true')"
        if flag_anchor in text:
            text = text.replace(
                flag_anchor,
                flag_anchor + "; ap.add_argument('--allow-risk', action='store_true')",
                1,
            )

    naming_py.write_text(text, encoding="utf-8")
    print(f"  [OK] naming.py {action}代码级风控拦截: {naming_py}")


def main():
    ap = argparse.ArgumentParser(description="为本机 xmp-upload 注入 mm-ad-compliance 自动风控检查")
    ap.add_argument("--xmp-dir", help="手动指定 xmp-upload 目录（可选）")
    args = ap.parse_args()

    dirs = find_xmp_upload_dirs(args.xmp_dir)
    if not dirs:
        print("  [提示] 未在本机检测到 xmp-upload 技能（已跳过联动注入；全局风控规则仍正常生效）。")
        print("         如后续安装了 xmp-upload，重新双击一次安装脚本即可自动接入。")
        return

    for d in dirs:
        print(f"  检测到 xmp-upload: {d}")
        patch_skill_md(d / "SKILL.md")
        patch_naming_py(d / "scripts" / "naming.py")


if __name__ == "__main__":
    main()
