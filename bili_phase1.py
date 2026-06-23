"""BiliSay Phase 1 - AI 核心功能"""
import sys, json, os, re, base64, subprocess, asyncio
sys.path.insert(0, r"C:\Users\linsj9890\pipx\venvs\bilibili-cli\Lib\site-packages")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from bilibili_api import video, Credential, comment
from bilibili_api.comment import CommentResourceType, OrderType

cred_file = r"C:\Users\linsj9890\.bilibili-cli\credential.json"
with open(cred_file, "r") as f:
    data = json.load(f)
credential = Credential(
    sessdata=data["sessdata"], bili_jct=data["bili_jct"],
    buvid3=data.get("buvid3",""), buvid4=data.get("buvid4",""),
    dedeuserid=data.get("dedeuserid",""),
)

MIMO_API_KEY = "tp-c9uk6rhv71av9sro14lhrbg81g92u3ha0ca2d166zt4ykeph"
MIMO_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"
WORK_DIR = r"C:\Users\linsj9890\.qwenpaw\workspaces\default"


# ═══════════════════════════════════════════════════
# 基础工具
# ═══════════════════════════════════════════════════

def fmt(n):
    return f"{n/10000:.1f}w" if n >= 10000 else str(n)

def download_audio(bvid):
    url = f"https://www.bilibili.com/video/{bvid}"
    out = os.path.join(WORK_DIR, f"{bvid}.mp3")
    cookies = r"C:\Users\linsj9890\.bilibili-cli\cookies.txt"
    cmd = ["yt-dlp", "-x", "--audio-format", "mp3", "--cookies", cookies, "-o", out, url]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return out if r.returncode == 0 and os.path.exists(out) else None

def mimo_asr(audio_file):
    from openai import OpenAI
    client = OpenAI(api_key=MIMO_API_KEY, base_url=MIMO_BASE_URL)
    with open(audio_file, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    completion = client.chat.completions.create(
        model="mimo-v2.5-asr",
        messages=[{"role":"user","content":[{"type":"input_audio","input_audio":{"data":f"data:audio/mpeg;base64,{b64}"}}]}],
        extra_body={"asr_options":{"language":"zh"}},
    )
    result = json.loads(completion.model_dump_json())
    text = ""
    for c in result.get("choices",[]):
        content = c.get("message",{}).get("content","")
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict) and "text" in item:
                    text += item["text"]
        elif isinstance(content, str):
            text = content
    return text

def mimo_llm(prompt, system="你是一个专业的视频内容分析师。"):
    from openai import OpenAI
    client = OpenAI(api_key=MIMO_API_KEY, base_url=MIMO_BASE_URL)
    completion = client.chat.completions.create(
        model="mimo-v2.5-pro",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    )
    return completion.choices[0].message.content


# ═══════════════════════════════════════════════════
# 功能 1：智能摘要
# ═══════════════════════════════════════════════════

async def smart_summary(bvid):
    v = video.Video(bvid=bvid, credential=credential)
    info = await v.get_info()
    title = info.get("title","")
    owner = info.get("owner",{}).get("name","")
    duration = info.get("duration",0)
    
    # 检查字幕
    has_sub = False
    try:
        sub = await v.get_subtitle()
        if sub and "subtitles" in sub:
            for s in sub["subtitles"]:
                if s.get("lan","").startswith("zh"):
                    has_sub = True
                    break
    except:
        pass
    
    # 获取转写文本
    transcript = ""
    if has_sub:
        # 从字幕获取
        for s in sub["subtitles"]:
            if s.get("lan","").startswith("zh"):
                transcript = s.get("subtitle_url","")
                break
    else:
        # MiMo ASR
        audio = download_audio(bvid)
        if audio:
            transcript = mimo_asr(audio)
            os.remove(audio)
    
    if not transcript:
        return {"error": "无法获取转写文本"}
    
    # AI 生成摘要
    prompt = f"""请根据以下视频转写文本，生成结构化摘要：

视频标题：{title}
UP主：{owner}
时长：{duration}秒

转写文本：
{transcript[:3000]}

请按以下格式输出：
【一句话摘要】（20字以内）
【核心观点】（3-5个要点，每个一句话）
【关键信息】（人物/事件/数据）"""
    
    summary = mimo_llm(prompt)
    
    return {
        "bvid": bvid, "title": title, "owner": owner,
        "duration": duration, "has_subtitle": has_sub,
        "transcript": transcript, "summary": summary,
    }


# ═══════════════════════════════════════════════════
# 功能 2：字幕生成 (SRT)
# ═══════════════════════════════════════════════════

def text_to_srt(text, duration_sec):
    """将纯文本按长度均匀分割成 SRT 格式"""
    # 按标点分句
    sentences = re.split(r'([。！？，；])', text)
    
    # 合并标点到前一句
    merged = []
    for i in range(0, len(sentences)-1, 2):
        s = sentences[i] + (sentences[i+1] if i+1 < len(sentences) else "")
        if s.strip():
            merged.append(s.strip())
    if len(sentences) % 2 == 1 and sentences[-1].strip():
        merged.append(sentences[-1].strip())
    
    if not merged:
        merged = [text]
    
    # 均匀分配时间
    interval = duration_sec / len(merged)
    
    srt_lines = []
    for i, line in enumerate(merged):
        start = i * interval
        end = (i + 1) * interval
        start_str = f"{int(start//3600):02d}:{int((start%3600)//60):02d}:{int(start%60):02d},{int((start%1)*1000):03d}"
        end_str = f"{int(end//3600):02d}:{int((end%3600)//60):02d}:{int(end%60):02d},{int((end%1)*1000):03d}"
        srt_lines.append(f"{i+1}\n{start_str} --> {end_str}\n{line}\n")
    
    return "\n".join(srt_lines)

async def generate_subtitles(bvid):
    v = video.Video(bvid=bvid, credential=credential)
    info = await v.get_info()
    title = info.get("title","")
    duration = info.get("duration",0)
    
    # ASR 转写
    audio = download_audio(bvid)
    if not audio:
        return {"error": "音频下载失败"}
    
    transcript = mimo_asr(audio)
    os.remove(audio)
    
    if not transcript:
        return {"error": "转写失败"}
    
    # 生成 SRT
    srt_content = text_to_srt(transcript, duration)
    
    # 保存
    srt_file = os.path.join(WORK_DIR, f"{bvid}.srt")
    with open(srt_file, "w", encoding="utf-8") as f:
        f.write(srt_content)
    
    return {
        "bvid": bvid, "title": title, "duration": duration,
        "srt_file": srt_file, "srt_content": srt_content,
        "transcript": transcript,
    }


# ═══════════════════════════════════════════════════
# 功能 3：金句提取
# ═══════════════════════════════════════════════════

async def extract_quotes(bvid):
    v = video.Video(bvid=bvid, credential=credential)
    info = await v.get_info()
    title = info.get("title","")
    duration = info.get("duration",0)
    
    # ASR 转写
    audio = download_audio(bvid)
    if not audio:
        return {"error": "音频下载失败"}
    
    transcript = mimo_asr(audio)
    os.remove(audio)
    
    if not transcript:
        return {"error": "转写失败"}
    
    # AI 提取金句
    prompt = f"""请从以下视频转写文本中，提取 5-8 个金句/名言：

视频标题：{title}
转写文本：
{transcript[:3000]}

请按以下格式输出每个金句：
【金句】"xxx"
【适合场景】xxx（如：朋友圈/签名/演讲引用）
【感染力】⭐⭐⭐⭐⭐（1-5星）"""
    
    quotes = mimo_llm(prompt)
    
    # 同时获取弹幕热词
    all_dm = []
    for i in range(3):
        try:
            dms = await v.get_danmakus(page_index=i)
            for dm in dms:
                all_dm.append(dm.text if hasattr(dm, 'text') else str(dm))
        except:
            break
    
    # 弹幕词频
    from collections import Counter
    words = []
    for dm in all_dm:
        if len(dm) > 1:
            words.append(dm)
    word_freq = Counter(words).most_common(10)
    
    return {
        "bvid": bvid, "title": title, "duration": duration,
        "transcript": transcript, "quotes": quotes,
        "danmaku_hot_words": word_freq,
    }


# ═══════════════════════════════════════════════════
# 主函数
# ═══════════════════════════════════════════════════

async def main():
    bvid = "BV1CFjG6UExj"  # 新任国防部新闻发言人
    
    print("="*60)
    print("BILISAY PHASE 1 - AI CORE FEATURES")
    print("="*60)
    
    # 1. 智能摘要
    print("\n[1/3] Smart Summary...")
    r1 = await smart_summary(bvid)
    if "error" not in r1:
        print(f"Title: {r1['title']}")
        print(f"Summary:\n{r1['summary']}")
    else:
        print(f"Error: {r1['error']}")
    
    # 2. 字幕生成
    print("\n[2/3] Subtitle Generation...")
    r2 = await generate_subtitles(bvid)
    if "error" not in r2:
        print(f"SRT saved: {r2['srt_file']}")
        print(f"SRT preview:\n{r2['srt_content'][:300]}")
    else:
        print(f"Error: {r2['error']}")
    
    # 3. 金句提取
    print("\n[3/3] Quote Extraction...")
    r3 = await extract_quotes(bvid)
    if "error" not in r3:
        print(f"Quotes:\n{r3['quotes']}")
        print(f"\nDanmaku hot words: {r3['danmaku_hot_words']}")
    else:
        print(f"Error: {r3['error']}")
    
    # 保存完整结果
    result = {"summary": r1, "subtitles": r2, "quotes": r3}
    out_file = os.path.join(WORK_DIR, f"{bvid}_phase1.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, default=str)
    print(f"\nAll results saved: {out_file}")

asyncio.run(main())
