#!/usr/bin/env python3
"""
自动检测本机 Antigravity 的 xmp-upload 技能并幂等注入 V3 全渠道统一最严风控检查门禁：
  1. 在 xmp-upload/SKILL.md 注入套版前 & 改名前全渠道最严风控自检规则（FB+GG+TT+Moloco 同时过审，不分渠道放宽）
  2. 在 xmp-upload/scripts/naming.py 注入代码级全渠道硬拦截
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
> **🛡️ 已接入 `mm-ad-compliance` V3 全渠道统一最严风控门禁（不分渠道放宽，每条素材必须同时满足 FB + GG + TT + Moloco 全部标准）**：
> 1. **套版与审核①前强制体检**：抽帧检查全渠道统一最严红线（无脱衣/低领露乳沟/C+紧身显胸/男裸上身/内衣睡衣浴袍泡泡浴/床/校服教室/Choker+摸脸、**严禁圣光/马赛克打码遮露肤**、无咬手指/食指贴唇重脸红/吐舌/夜晚看手机脸红/双人贴脸疑似接吻/摸脸耳语、无抽烟香烟、**零按钮外框含片尾发光胶囊下载按钮框/零手点击图标/零仿键盘/零AB选项框/零消息提示音/零假视频电话**），并运行 `~/.gemini/config/plugins/mm-ad-compliance/skills/mm-compliance-audit/scripts/check_compliance.py`。
> 2. **全渠道统一硬拦截（绝不因渠道名放宽）**：
>    - **静态图片（`-P-`）**：禁投 TikTok；
>    - **高危标签/组合统一拦截**：含 `595:色氣`/`107:性感`/`521:辣妹`/`562:女僕`/`247:貓耳`/`579:囚禁`/`698:NTR`/`584:人妻`/`508:禁忌之戀`、校服/教室/学妹+制服、6秒快闪视频，无论标 `-FB-`/`-GG-`/`-TT-` 一律拦截要求脱敏重做；
>    - **全渠道统一禁词**：严禁 `今晚`/`只准待一晚`/`留宿`/`过夜`/`一夜`、`前任`/`ex`/`BF/GF`、`主人`/`宠物`/`Chat`/`现实`/`真实`/`100%`/`Best`/`No.1`、`NSFW`/`No Filter`/`没有任何限制`/`无安全模式`/`病娇监禁`/`Ctrl控制`/`private photo`。
> 3. **防多尺寸连坐**：新视频母本默认先只发 `竖版（9:16）` 测审跑量满 48 小时后再补套 `方/横`；若任一尺寸拒审，立即用 `revoke.py "{{T编号}}"` 全变体联动撤回。
> 4. **重命名代码级拦截**：`scripts/naming.py build` 已内置全渠道统一最严硬门禁（命中红线直接阻断 `--apply`；如确需人工复核放行，须由用户明确授权并显式加 `--allow-risk`）。
{MD_END}"""

PY_START = "# === mm-ad-compliance:start ==="
PY_END = "# === mm-ad-compliance:end ==="

PY_HELPER = f"""{PY_START}
MM_ALL_BLOCK_TAGS = {{
    595: '色氣', 107: '性感', 521: '辣妹', 562: '女僕', 247: '貓耳',
    579: '囚禁', 698: 'NTR', 584: '人妻', 508: '禁忌之戀',
}}
MM_ALL_RISK_NAME_RE = re.compile(
    r'(今晚|今夜|只准待一晚|只準待一晚|待一晚|留一晚|留宿|过夜|過夜|借宿|一夜|陪睡|tonight|go\\s+to\\s+bed|今晩|泊まって|오늘\\s*밤|'
    r'前任|\\bex\\b|\\bBF/GF\\b|主人|ご主人様|宠物|寵物|ペットちゃん|\\bChat\\b|现实|現實|真实|真實|100%|\\bBest\\b|\\bNo\\.1\\b|'
    r'圣光打码|聖光打碼|打码遮胸|脱衣|脫衣|男裸|裸上身|泡泡浴|抽烟|抽煙|香烟|香煙|'
    r'咬手指|吐舌|疑似接吻|视频聊天|視頻聊天|视频电话|視頻電話|假来电|假來電|'
    r'没有任何限制|沒有任何限制|无安全模式|無安全模式|无过滤|無過濾|破限|NSFW|no\\s*filter|do\\s+anything|'
    r'越界的哥哥|乱伦|亂倫|囚禁|病娇监禁|病嬌監禁|捆绑|捆綁|娇喘|嬌喘|private\\s+photo)',
    re.IGNORECASE,
)


def _mm_compliance_check(a, chans, ids, dur, size):
    allow_risk = bool(getattr(a, 'allow_risk', False))
    blocks, warns = [], []
    fname = os.path.basename(str(getattr(a, 'video', '')))

    # 不分渠道：所有素材按 FB+GG+TT+Moloco 统一最严标准检查！
    if a.form == 'P' and 'TT' in chans:
        blocks.append('[全渠道红线] 静态图片(P) 严禁投放到 TikTok(TT)')
    hit_all = [f'{{i}}:{{MM_ALL_BLOCK_TAGS[i]}}' for i in ids if i in MM_ALL_BLOCK_TAGS]
    if hit_all:
        blocks.append(f'[全渠道红线] 命中高危标签 {{", ".join(hit_all)}}（不分渠道统一拦截，请脱敏重做）')
    if a.style == '真人' and 565 in ids and (46 in ids or 595 in ids or 107 in ids):
        blocks.append('[全渠道红线] 真人画风 + 女友(565) + 制服/色气/性感 组合极高危，全渠道统一拦截')
    if dur == '6秒':
        blocks.append('[全渠道红线] 6秒超短快闪视频无剧情缓冲，极易触发性暗示拒审，请改为 ≥15秒剧情版')
    if (639 in ids or 650 in ids or 70 in ids) and 46 in ids:
        blocks.append('[全渠道红线] 校服/教室/学妹+制服组合（所有素材均跨渠道投 Google，严禁校服教室/高中生暗示）')
    m_all = MM_ALL_RISK_NAME_RE.search(fname)
    if m_all:
        blocks.append(f'[全渠道红线] 文件名命中统一禁词「{{m_all.group(0)}}」（不分渠道严禁今晚/留宿/前任/主人/Chat/圣光/男裸/香烟/假视频通话/NSFW破限）')
    if getattr(a, 'region', '').upper() in ('ID', 'MY') and re.search(r'(BL|男男|耽美)', fname, re.I):
        blocks.append('[地区红线] 印尼/马来西亚严禁男男（BL）题材')

    if size in ('方', '横'):
        warns.append(f'[防连坐提醒] 新母本建议先只发竖版测审满 48h，稳定后再补套「{{size}}」版')
    warns.append('[全渠道UI提醒] 请确认画面已清零片尾按钮外框、手点击图标、仿手机键盘、AB选项框与消息提示音，且无圣光打码/男裸/抽烟')

    for w in warns:
        print(f'⚠️ {{w}}')
    if blocks:
        for b in blocks:
            print(f'🚫 {{b}}')
        if getattr(a, 'apply', False) and not allow_risk:
            sys.exit('V3 全渠道统一风控拦截：本次命名触发统一最严红线，已阻止 --apply。请先修正素材/文件名/标签，或经人工复核后显式加 --allow-risk 放行。')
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
        m = re.search(r"^(# .+)$", text, flags=re.MULTILINE)
        if m:
            pos = m.end()
            new_text = text[:pos] + "\n\n" + MD_BLOCK + text[pos:]
        else:
            new_text = MD_BLOCK + "\n\n" + text
        action = "已注入"

    skill_md.write_text(new_text, encoding="utf-8")
    print(f"  [OK] SKILL.md {action} V3 全渠道最严风控门禁: {skill_md}")


def patch_naming_py(naming_py: Path):
    if not naming_py.exists():
        print(f"  [跳过] 未找到 {naming_py}")
        return
    text = naming_py.read_text(encoding="utf-8")
    bak = naming_py.with_suffix(".py.bak")
    if not bak.exists():
        shutil.copy2(naming_py, bak)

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

    call_line = "    _mm_compliance_check(a, chans, ids, dur, size)"
    if call_line not in text:
        anchor = "    if errs:\n        sys.exit('命名校验失败:\\n- ' + '\\n- '.join(errs))"
        if anchor in text:
            text = text.replace(anchor, anchor + "\n" + call_line, 1)
        else:
            anchor2 = "    parts = ("
            if anchor2 in text:
                text = text.replace(anchor2, call_line + "\n" + anchor2, 1)

    if "--allow-risk" not in text:
        flag_anchor = "ap.add_argument('--apply', action='store_true')"
        if flag_anchor in text:
            text = text.replace(
                flag_anchor,
                flag_anchor + "; ap.add_argument('--allow-risk', action='store_true')",
                1,
            )

    naming_py.write_text(text, encoding="utf-8")
    print(f"  [OK] naming.py {action} V3 全渠道最严代码级拦截: {naming_py}")


def main():
    ap = argparse.ArgumentParser(description="为本机 xmp-upload 注入 mm-ad-compliance V3 全渠道统一最严风控检查")
    ap.add_argument("--xmp-dir", help="手动指定 xmp-upload 目录（可选）")
    args = ap.parse_args()

    dirs = find_xmp_upload_dirs(args.xmp_dir)
    if not dirs:
        print("  [提示] 未在本机检测到 xmp-upload 技能（已跳过联动注入；全局风控规则仍正常生效）。")
        return

    for d in dirs:
        print(f"  检测到 xmp-upload: {d}")
        patch_skill_md(d / "SKILL.md")
        patch_naming_py(d / "scripts" / "naming.py")


if __name__ == "__main__":
    main()
