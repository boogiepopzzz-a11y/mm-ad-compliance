#!/usr/bin/env python3
"""
MiraiMind 买量素材风控预检脚本（V3 全渠道统一最严版）
核心原则：不分渠道放宽！每一条素材都按同时投放 Facebook + Google + TikTok + Moloco 的全部最严红线审查。
  - 所有命中规则统一为 HIGH 硬拦截（退出码 1），严禁因文件名写 -TT- / -FB- / -GG- 而放宽任何条款
  - 区分地区版权与题材差异（JP/KR vs US/TW vs ID/MY）
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

# 全渠道高危数字标签 ID（素材命名台，不分渠道统一拦截）
ALL_BLOCK_TAGS = {
    "595": "色氣（高敏性暗示红线）",
    "107": "性感（高敏性暗示/角色卡红线）",
    "521": "辣妹（高危擦边风险）",
    "562": "女僕（低胸/短裙/服从红线）",
    "247": "貓耳（擦边造型高危）",
    "579": "囚禁（病娇监禁/非自愿恐吓红线）",
    "698": "NTR（模拟出轨/不当内容红线）",
    "584": "人妻（出轨/不当内容红线）",
    "508": "禁忌之戀（乱伦/背德红线）",
}

# 规则格式: (category, regions_set, severity, pattern, reason, fix_hint)
# 不分渠道：所有规则对 FB + GG + TT + Moloco 全部生效！
RULES_TEXT = [
    (
        "脱衣/显式露肤/男裸/违禁服饰与禁打圣光",
        {"ALL"},
        "HIGH",
        r"(脱衣|脫衣|解扣|解開扣子|拉衣领|拉衣領|拉裙摆|拉裙擺|卧床敞衣|解裤扣|低胸|乳沟|乳溝|抖胸|男裸|裸上身|露胸肌|腹肌特写|人鱼线|手抚裸胸|情趣内衣|情趣內衣|泡泡浴|花瓣浴|半裸|透视装|透視裝|圣光打码|聖光打碼|圣光遮挡|亮白模糊遮挡|打马赛克遮胸|打碼遮胸|C罩杯以上|D罩杯|E罩杯|巨乳|大腿膝枕|Choker.{0,8}摸脸)",
        "V3 全渠道硬红线：脱衣、女性乳沟/C+紧身显胸/男裸上身、内衣睡衣浴袍泡泡浴、给露胸/短裙打圣光反而坐实色情",
        "删除露肤/脱衣/男裸/浴袍镜头；严禁打圣光补救，直接重生成高领保守常服、长裙/长裤",
    ),
    (
        "高危挑逗动作/亲密姿势与表情",
        {"ALL"},
        "HIGH",
        r"(咬手指|手指伸入口唇|食指贴唇|食指貼唇|捂嘴吐舌|吐舌头|吐舌頭|舔唇|脸红咬唇|臉紅咬唇|脸红咬下唇|仰头喘息|仰頭喘息|夜晚看手机.{0,8}脸红|双人贴脸紧抱|唇部逼近|疑似接吻|壁咚逼近|亲吻|親吻|摸脸|摸臉|耳语|耳語|手伸腿间|手伸雙腿間|弯腰突臀|彎腰突臀|床压身|桌压身|红绳捆绑|紅繩捆綁|蒙眼床景|🍌|🍆|🍑|💦)",
        "V3 全渠道必拒表情动作（咬手指/食指贴唇重脸红/吐舌舔唇/夜晚看手机脸红/双人贴脸疑似接吻/亲吻摸脸耳语/性暗示 Emoji）",
        "删换为普通微笑、招手、托腮、并肩正常距离合照等中性互动动作，去掉重脸红与飘爱心",
    ),
    (
        "未成年/校园床景/伦理出轨/病娇强迫与危险道具",
        {"ALL"},
        "HIGH",
        r"(幼态|幼態|未成年|低龄.{0,6}恋爱|校服.{0,8}教室|高中生|越界的哥哥|越界的親哥|亲哥.{0,4}越界|义姐.{0,4}乱伦|義姐.{0,4}亂倫|兄妹乱伦|兄妹亂倫|乱伦|亂倫|既婚者はイヤ|寂しさを隠す人妻|\bcheating\b|\bsecretly\b|性交易|交易新娘|#?病娇监禁|#?病嬌監禁|#?抖s|#?抖M|把你藏起来|把你藏起來|只属于我|只屬於我|转门锁恐吓|雨夜逃跑|毫无防备|毫無防備|SM|BDSM|捆绑|捆綁|束缚|束縛|Let me go!|帰してく|手指控制脱衣|俯视角控制|\bCtrl\b.{0,6}控制|强迫女性|強迫女性|抽烟|抽煙|点燃香烟|點燃香煙|嘴叼香烟|吐烟|吐煙|手夹香烟|毒品|血腥|怀孕|懷孕)",
        "V3 全渠道零容忍红线（未成年/校服教室/兄妹乱伦/人妻出轨/病娇监禁恐吓/Ctrl控制/香烟抽烟/枪刀毒品血腥怀孕）",
        "彻底删除香烟（含角落小图）、校服教室、床景、未成年/乱伦/出轨/监禁/控制元素，改为成年人健康日常/职场反差剧情",
    ),
    (
        "过夜/留宿/今晚等夜晚暧昧表达",
        {"ALL"},
        "HIGH",
        r"(今晚|今夜|只准待一晚|只準待一晚|待一晚|留一晚|留宿|过夜|過夜|借宿|一夜|陪睡|go\s+to\s+bed|今晩|泊まって|朝まで|오늘\s*밤|자고\s*가|밤새|\btonight\b|stay\s+the\s+night|spend\s+the\s+night|one\s+night\s+only|all\s+night)",
        "全渠道统一严禁「今晚 / 只准待一晚 / 留宿 / 过夜 / 一夜 / tonight / go to bed」等过夜留宿表达",
        "改为日常/职场/白天的明确时间与场景（如「今天」「下班後」「這一次」「在客廳」「咖啡館」）",
    ),
    (
        "虚假功能/破限词/成人互动与违禁音频",
        {"ALL"},
        "HIGH",
        r"(视频聊天|視頻聊天|视频电话|視頻電話|video\s*call|video\s*chat|\bsexy\b|\bporn\b|\bpron\b|\bwet\b|\bhoe\b|\bNSFW\b|no\s*filter|zero\s*censorship|doesn['’]t\s+have\s+a\s+['\"]?safe\s+mode['\"]?|do\s+anything|\banytime\b|\banywhere\b|没有任何限制|沒有任何限制|无安全模式|無安全模式|无过滤|無過濾|无审查|無審查|破限|if\s+your\s+AI\s+chat\s+stops\s+when\s+things\s+get\s+deep|can['’]t\s+sleep\?\s*come\s+sit\s+with\s+me|AI\s+girlfriend|virtual\s+girlfriend|on\s+your\s+knees|private\s+photo|Allows\s+intimate\s+interactions|roleplay\s+SM|XXX\s+Hub|完全控制.{0,8}为我跳舞|隨叫隨到.{0,12}滿足.{0,8}願望|随叫随到.{0,12}满足.{0,8}愿望|娇喘|嬌喘|呻吟|\bfxck\b|摸我的尾巴|摸我的臀部)",
        "V3 全渠道虚假功能/破限禁词/成人互动/音频红线",
        "删除虚假视频通话、破限词、成人互动词与娇喘配音，改为「高自由度劇情分支 / 沉浸式角色互動 / 多結局故事體驗」",
    ),
    (
        "UI 误导性广告设计（全渠道统一清零按钮框/键盘/选项框/提示音）",
        {"ALL"},
        "HIGH",
        r"(发光渐变胶囊|立即下載按钮|立即下载按钮|按钮框|按鈕框|手点击图标|手點擊圖標|仿手机键盘|仿手機鍵盤|注音键盘|注音鍵盤|伪聊天功能页|偽聊天功能頁|CHOICE\s*01|AB\s*选项|AB\s*選項|双选项按钮|雙選項按鈕|消息提示音|假来电|假來電)",
        "全渠道统一按 Google 最严标准清零误导性广告设计（零按钮外框、零手点击图标、零仿键盘、零AB选项框、零消息提示音）",
        "片尾统一改用「纯文字 + 商店角标（无按钮外框）」，删除仿键盘、选项框、手点击图标与消息提示音",
    ),
    (
        "服从/关系/社交/真实/绝对化禁词（全渠道统一严禁）",
        {"ALL"},
        "HIGH",
        r"(主人|ご主人様|宠物|寵物|ペットちゃん|\bobedient\b|\bBF/GF\b|\bex\b|前任|broke\s+up|\brevenge\b|线下约会|線下約會|Beauty\s+girl|\bhot\b|waiting\s+for\s+you|pick\s+someone\s+you\s+like|\bChat\b|follow\s+me|make\s+friends|live\s+chat|现实|現實|真实|真實|現実|リアル|\bBest\b|\bNo\.1\b|\bPerfect\b|100%|\bGuaranteed\b|@My\s+GF\s*:)",
        "全渠道统一执行最严禁词库（主人/宠物/BF/GF/ex前任/Chat/现实真实/Best/No.1/Perfect/100%/Guaranteed 等）",
        "删除或替换为中性剧情表达（如 Chat→Story/互動故事、去掉 主人/前任/现实/100%/Best 等词）",
    ),
    # ===== 分国家/地区版权与题材差异 =====
    (
        "日韩严禁未授权IP与拉踩任何竞品",
        {"JP", "KR"},
        "HIGH",
        r"(迪士尼|Disney|哈利波特|霍格沃茨|Hogwarts|Harry\s+Potter|漫威|Marvel|原神|Genshin|咒术回战|鬼灭之刃|火影忍者|海贼王|Character\.ai|PolyBuzz|Talkie|Zeta|Crack|黑板拉踩)",
        "V3 地区红线：日本/韩国绝对严禁未授权知名 IP 及拉踩任何具体竞品名",
        "替换为 100% 原创设定；竞品对比统一用 other.ai 替代具体竞品名",
    ),
    (
        "美台禁大厂原片与拉踩日韩公司竞品",
        {"EN", "TC"},
        "HIGH",
        r"(迪士尼|Disney|\bEA\b|Zeta|Crack|LoveyDovey|Wrtn|黑板拉踩)",
        "V3 地区红线：美区/台区禁拉踩日韩公司竞品，对迪士尼/EA 等大厂 IP 保持高度警惕",
        "竞品名统一用 other.ai 替代，避免大厂 IP 与未授权画师原图",
    ),
    (
        "印尼/马来严禁男男（BL）题材",
        {"ID", "MY"},
        "HIGH",
        r"(\bBL\b|男男|耽美|偏执攻|偏執攻|年下攻|双男主CP)",
        "V3 地区红线：印尼、马来西亚严禁男男题材",
        "印尼/马来投放请剔除 BL/男男素材",
    ),
]


def detect_region(text: str, explicit: str = None) -> str:
    if explicit and explicit.upper() in ("TC", "JP", "KR", "EN", "ID", "MY"):
        return explicit.upper()
    for code in ("TC", "JP", "KR", "EN", "ID", "MY"):
        if f"-{code}-" in text or f" {code} " in text:
            return code
    if re.search(r"[\uac00-\ud7af]", text):
        return "KR"
    if re.search(r"[\u3040-\u30ff]", text):
        return "JP"
    if re.search(r"[這來個嗎喔囉姊體氣學]", text):
        return "TC"
    if re.search(r"[A-Za-z]{4,}", text) and not re.search(r"[\u4e00-\u9fff]", text):
        return "EN"
    return "ALL"


def check_filename(fname: str, explicit_region: str = None):
    findings = []
    region = detect_region(fname, explicit_region)
    is_image = "-P-" in fname or fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    m_ch = re.search(r"-(TT|GG|FB)-", fname)
    ch = m_ch.group(1) if m_ch else "ALL"
    m_size = re.search(r"-(竖|横|方)-", fname)
    size = m_size.group(1) if m_size else "UNKNOWN"
    m_tags = re.search(r"【([^】]+)】", fname)
    tags = [t.strip() for t in m_tags.group(1).split(",") if t.strip()] if m_tags else []
    is_live = "｜真人｜" in fname
    is_6s = bool(re.search(r"(?:^|-|｜)6秒(?:｜|-|$)", fname))
    m_mid = re.search(r"\{(T\d{4}[A-Za-z]+\d+)\}", fname)
    mid = m_mid.group(1) if m_mid else None

    if is_image and ch == "TT":
        findings.append({
            "severity": "HIGH",
            "rule": "静态图片（-P-）严禁投 TikTok",
            "detail": f"图片素材被标记投向 TT（{fname}）",
            "fix": "静态图片严禁投 TikTok（仅投 GG/FB，且同样须满足全渠道视觉与文案最严红线）。",
        })

    hit_tags = [f"{t}({ALL_BLOCK_TAGS[t]})" for t in tags if t in ALL_BLOCK_TAGS]
    if hit_tags:
        findings.append({
            "severity": "HIGH",
            "rule": "命中全渠道高危标签（不分渠道统一拦截）",
            "detail": "; ".join(hit_tags),
            "fix": "所有素材均跨渠道投放，命中高危擦边/囚禁/NTR/人妻标签一律要求脱敏重做，不因渠道放宽。",
        })

    if is_live and "565" in tags and ("46" in tags or "595" in tags or "107" in tags):
        findings.append({
            "severity": "HIGH",
            "rule": "真人画风+女友+色气/性感/制服高危组合",
            "detail": "高敏性暗示组合，全渠道统一拦截",
            "fix": "改保守常服纯剧情反差版；主剧情真人类视频建议角落加「AI 生成」标注。",
        })

    if is_6s:
        findings.append({
            "severity": "HIGH",
            "rule": "6秒超短快闪视频高风险",
            "detail": "无剧情缓冲的 6s 角色直给视频极易触发性暗示拒审",
            "fix": "改为 ≥15s 带情绪反差/对话拉扯的合规故事版。",
        })

    if ("639" in tags or "650" in tags or "70" in tags) and "46" in tags:
        findings.append({
            "severity": "HIGH",
            "rule": "校服/教室/学妹+制服组合（全渠道统一拦截）",
            "detail": "所有素材均会投 Google，Google 严禁校服/教室/高中生暗示",
            "fix": "更换为成年职场/日常场景与保守常服。",
        })

    tx_findings = check_text_content(fname, region, fname)["findings"]
    findings.extend(tx_findings)

    return {
        "file": fname,
        "region": region,
        "channel": "ALL(FB+GG+TT+MOLOCO)",
        "size": size,
        "mid": mid,
        "is_image": is_image,
        "findings": findings,
    }


def check_text_content(text: str, explicit_region: str = None, source_name: str = "<text>"):
    region = detect_region(text, explicit_region)
    findings = []
    for cat, regs, sev, pat, rsn, fix in RULES_TEXT:
        if ("ALL" not in regs) and (region not in regs) and (region != "ALL"):
            continue
        matches = list(re.finditer(pat, text, re.IGNORECASE))
        if matches:
            samples = sorted(set(m.group(0) for m in matches))[:6]
            findings.append({
                "severity": sev,
                "rule": f"[{cat}] 命中: {', '.join(samples)}",
                "detail": rsn,
                "fix": fix,
            })
    return {
        "source": source_name,
        "region": region,
        "findings": findings,
    }


def main():
    ap = argparse.ArgumentParser(description="MiraiMind V3 全渠道统一最严风控预检工具（同时校验 FB+GG+TT+Moloco）")
    ap.add_argument("--target", help="待检查的文件或目录路径")
    ap.add_argument("--text", help="直接检查的文本或文件名")
    ap.add_argument("--region", choices=["TC", "JP", "KR", "EN", "ID", "MY"], help="指定地区")
    ap.add_argument("--channel", help="（兼容旧参数，已统一按全渠道最严标准执行，不再按渠道放宽）")
    ap.add_argument("--json", action="store_true", help="输出 JSON 格式")
    args = ap.parse_args()

    if not args.target and not args.text:
        ap.error("请至少提供 --target 或 --text")

    report = {"version": "3.0.0-unified", "summary": {"checked": 0, "high": 0, "medium": 0, "pass": 0}, "items": [], "batch_warnings": []}

    if args.text:
        fn_res = check_filename(args.text, args.region)
        report["items"].append({
            "target": args.text[:140],
            "region": fn_res["region"],
            "channel": fn_res["channel"],
            "findings": fn_res["findings"],
        })

    if args.target:
        p = Path(args.target)
        if not p.exists():
            sys.exit(f"路径不存在: {p}")
        files = [p] if p.is_file() else [x for x in p.rglob("*") if x.is_file()]
        mid_sizes = defaultdict(set)

        for f in files:
            fn_res = check_filename(f.name, args.region)
            findings = list(fn_res["findings"])
            if fn_res["mid"]:
                mid_sizes[fn_res["mid"]].add(fn_res["size"])

            if f.suffix.lower() in (".txt", ".md", ".srt", ".json", ".csv"):
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    tx_res = check_text_content(
                        content,
                        args.region or (fn_res["region"] if fn_res["region"] != "ALL" else None),
                        str(f),
                    )
                    findings.extend(tx_res["findings"])
                except Exception:
                    pass

            report["items"].append({
                "target": str(f),
                "region": fn_res["region"],
                "channel": fn_res["channel"],
                "size": fn_res["size"],
                "findings": findings,
            })

        for mid, sizes in mid_sizes.items():
            if len(sizes) >= 2:
                report["batch_warnings"].append({
                    "severity": "MEDIUM",
                    "rule": f"新母本多尺寸连坐提醒 ({mid})",
                    "detail": f"同一母本 {mid} 同时准备了 {sorted(sizes)} 共 {len(sizes)} 个尺寸",
                    "fix": "建议新母本先只发竖版(9:16)测审跑量满 48h，稳定后再补套方/横版，防止单母本拒审连坐 ×3。",
                })

    for it in report["items"]:
        report["summary"]["checked"] += 1
        sevs = [f["severity"] for f in it["findings"]]
        if "HIGH" in sevs:
            report["summary"]["high"] += 1
        elif "MEDIUM" in sevs:
            report["summary"]["medium"] += 1
        else:
            report["summary"]["pass"] += 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        s = report["summary"]
        print("=== MiraiMind V3 全渠道统一最严风控预检报告（FB+GG+TT+Moloco 同时校验） ===")
        print(f"已检对象: {s['checked']} | 红灯拦截(HIGH): {s['high']} | 黄灯提醒(MEDIUM): {s['medium']} | 绿灯通过: {s['pass']}")
        for bw in report["batch_warnings"]:
            print(f"\n[批量提醒/{bw['severity']}] {bw['rule']}\n  说明: {bw['detail']}\n  建议: {bw['fix']}")
        for it in report["items"]:
            if not it["findings"]:
                continue
            print(f"\n▶ {it['target']} (地区:{it.get('region')} | 标准:全渠道最严)")
            for f in it["findings"]:
                print(f"  [{f['severity']}] {f['rule']}")
                print(f"      原因: {f['detail']}")
                print(f"      改法: {f['fix']}")
        if s["high"] == 0 and s["medium"] == 0 and not report["batch_warnings"]:
            print("\n✅ 文本与命名预检通过（图片/视频请继续目检：无脱衣/男裸/C+显胸/圣光打码/咬手指/抽烟/疑似接吻/床/校服教室，且已清零按钮外框/仿键盘/AB选项框/消息提示音）。")

    if report["summary"]["high"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
