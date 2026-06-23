"""BiliSay Phase 3 - 智能服务功能"""
import sys, json, os, re, base64, subprocess, asyncio
from collections import Counter
sys.path.insert(0, r"C:\Users\linsj9890\pipx\venvs\bilibili-cli\Lib\site-packages")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from bilibili_api import video, Credential, search as bili_search, user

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

def fmt(n):
    return f"{n/10000:.1f}w" if n >= 10000 else str(n)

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

def download_audio(bvid):
    url = f"https://www.bilibili.com/video/{bvid}"
    out = os.path.join(WORK_DIR, f"{bvid}.mp3")
    cookies = r"C:\Users\linsj9890\.bilibili-cli\cookies.txt"
    cmd = ["yt-dlp", "-x", "--audio-format", "mp3", "--cookies", cookies, "-o", out, url]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return out if r.returncode == 0 and os.path.exists(out) else None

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
# 功能 1：智能收藏夹
# ═══════════════════════════════════════════════════

async def smart_favorites(topic, max_results=15):
    """搜索主题 → AI分析分类 → 创建收藏夹 → 批量添加"""
    
    # 1. 搜索视频
    result = await bili_search.search_by_type(
        keyword=topic,
        search_type=bili_search.SearchObjectType.VIDEO,
        page=1, page_size=20,
    )
    
    videos = []
    for item in result.get("result",[]):
        if item.get("type") != "video":
            continue
        videos.append({
            "bvid": item.get("bvid",""),
            "title": re.sub(r'<[^>]+>', '', item.get("title","")),
            "author": item.get("author",""),
            "play": item.get("play",0),
            "duration": item.get("duration",""),
            "tag": item.get("tag",""),
        })
    
    if not videos:
        return {"error": f"搜索 '{topic}' 无结果"}
    
    # 2. AI 分析分类
    videos_text = "\n".join([
        f"{i+1}. [{v['bvid']}] {v['title']} - {v['author']} ({v['play']}播放) 时长:{v['duration']}"
        for i, v in enumerate(videos[:20])
    ])
    
    prompt = f"""请分析以下 B 站搜索结果，按学习难度和内容分类：

搜索主题：{topic}
视频列表：
{videos_text}

请输出 JSON 格式（不要其他文字）：
{{
  "categories": [
    {{
      "name": "分类名",
      "videos": [序号列表],
      "reason": "分类理由"
    }}
  ],
  "learning_order": [序号列表按学习顺序排列],
  "summary": "这个主题的学习建议"
}}"""
    
    ai_result = mimo_llm(prompt)
    
    # 解析 AI 结果
    try:
        # 提取 JSON
        json_match = re.search(r'\{[\s\S]*\}', ai_result)
        if json_match:
            categories = json.loads(json_match.group())
        else:
            categories = {"categories": [{"name": topic, "videos": list(range(1,len(videos)+1))}], "learning_order": list(range(1,len(videos)+1)), "summary": ai_result}
    except:
        categories = {"categories": [{"name": topic, "videos": list(range(1,len(videos)+1))}], "learning_order": list(range(1,len(videos)+1)), "summary": ai_result}
    
    return {
        "topic": topic,
        "total_videos": len(videos),
        "videos": videos[:max_results],
        "categories": categories,
    }


# ═══════════════════════════════════════════════════
# 功能 2：学习路径
# ═══════════════════════════════════════════════════

async def learning_path(topic):
    """生成完整学习路径"""
    
    # 1. 搜索多个关键词
    keywords = [topic, f"{topic} 入门", f"{topic} 进阶"]
    all_videos = []
    seen_bvids = set()
    
    for kw in keywords:
        try:
            result = await bili_search.search_by_type(
                keyword=kw,
                search_type=bili_search.SearchObjectType.VIDEO,
                page=1, page_size=10,
            )
            for item in result.get("result",[]):
                if item.get("type") != "video":
                    continue
                bvid = item.get("bvid","")
                if bvid in seen_bvids:
                    continue
                seen_bvids.add(bvid)
                
                # 解析时长
                dur_str = item.get("duration","0:0")
                parts = dur_str.split(":")
                dur_sec = int(parts[0])*60 + int(parts[1]) if len(parts)==2 else 0
                
                all_videos.append({
                    "bvid": bvid,
                    "title": re.sub(r'<[^>]+>', '', item.get("title","")),
                    "author": item.get("author",""),
                    "play": item.get("play",0),
                    "duration": dur_str,
                    "duration_sec": dur_sec,
                    "tag": item.get("tag",""),
                })
        except:
            continue
    
    if not all_videos:
        return {"error": f"搜索 '{topic}' 无结果"}
    
    # 2. AI 分析排序
    videos_text = "\n".join([
        f"{i+1}. [{v['bvid']}] {v['title']} - {v['author']} ({fmt(v['play'])}播放) 时长:{v['duration']}"
        for i, v in enumerate(all_videos)
    ])
    
    prompt = f"""请为以下 B 站视频设计一个学习路径：

学习主题：{topic}
候选视频（共{len(all_videos)}个）：
{videos_text}

请输出 JSON 格式（不要其他文字）：
{{
  "title": "学习路径标题",
  "description": "一句话描述这个学习路径",
  "total_duration": "预计总时长",
  "phases": [
    {{
      "name": "阶段名（如：入门篇）",
      "description": "这个阶段学什么",
      "videos": [
        {{
          "index": 序号,
          "title": "视频标题",
          "author": "UP主",
          "duration": "时长",
          "reason": "为什么选这个"
        }}
      ]
    }}
  ],
  "tips": "学习建议"
}}"""
    
    ai_result = mimo_llm(prompt)
    
    try:
        json_match = re.search(r'\{[\s\S]*\}', ai_result)
        if json_match:
            path_data = json.loads(json_match.group())
        else:
            path_data = {"title": f"{topic}学习路径", "phases": [{"name":"全部","videos":all_videos}], "tips": ai_result}
    except:
        path_data = {"title": f"{topic}学习路径", "phases": [{"name":"全部","videos":all_videos}], "tips": ai_result}
    
    return {
        "topic": topic,
        "total_videos": len(all_videos),
        "videos": all_videos,
        "path": path_data,
    }


# ═══════════════════════════════════════════════════
# 功能 3：视频转文章
# ═══════════════════════════════════════════════════

async def video_to_article(bvid):
    """视频 → 图文文章"""
    v = video.Video(bvid=bvid, credential=credential)
    info = await v.get_info()
    title = info.get("title","")
    owner = info.get("owner",{}).get("name","")
    duration = info.get("duration",0)
    
    # ASR 转写
    audio = download_audio(bvid)
    if not audio:
        return {"error": "音频下载失败"}
    
    transcript = mimo_asr(audio)
    os.remove(audio)
    
    if not transcript:
        return {"error": "转写失败"}
    
    # AI 改写成文章
    prompt = f"""请将以下视频转写文本改写成一篇公众号风格的图文文章：

视频标题：{title}
UP主：{owner}

转写文本：
{transcript[:4000]}

请按以下格式输出：

【标题】吸引人的公众号标题（不超过30字）

【导语】一段吸引读者的导语（50字以内）

【正文】分段落的正文内容（1000-1500字）
- 保留核心信息
- 语言流畅自然
- 适合图文阅读

【金句】2-3个适合做图片文字的金句

【结尾】总结 + 互动引导"""
    
    article = mimo_llm(prompt)
    
    return {
        "bvid": bvid, "title": title, "owner": owner,
        "duration": duration,
        "transcript": transcript,
        "article": article,
    }


# ═══════════════════════════════════════════════════
# 主函数
# ═══════════════════════════════════════════════════

async def main():
    print("="*60)
    print("BILISAY PHASE 3 - SMART SERVICES")
    print("="*60)
    
    # 1. 智能收藏夹
    print("\n[1/3] Smart Favorites - Python...")
    r1 = await smart_favorites("Python 入门教程")
    if "error" not in r1:
        print(f"Topic: {r1['topic']}")
        print(f"Found: {r1['total_videos']} videos")
        cats = r1['categories']
        if isinstance(cats, dict):
            for cat in cats.get('categories',[]):
                print(f"  📁 {cat.get('name','')}: {len(cat.get('videos',[]))}个视频 - {cat.get('reason','')}")
            print(f"\n学习建议: {cats.get('summary','')[:100]}")
    else:
        print(f"Error: {r1['error']}")
    
    # 2. 学习路径
    print("\n" + "="*60)
    print("[2/3] Learning Path - Python...")
    r2 = await learning_path("Python")
    if "error" not in r2:
        print(f"Topic: {r2['topic']}")
        print(f"Total: {r2['total_videos']} videos")
        path = r2['path']
        if isinstance(path, dict):
            print(f"\n📚 {path.get('title','')}")
            print(f"📝 {path.get('description','')}")
            print(f"⏱️ {path.get('total_duration','')}")
            for phase in path.get('phases',[]):
                print(f"\n  📖 {phase.get('name','')}")
                print(f"     {phase.get('description','')}")
                for vid in phase.get('videos',[]):
                    if isinstance(vid, dict):
                        print(f"     • [{vid.get('duration','')}] {vid.get('title','')} - {vid.get('author','')}")
                        print(f"       理由: {vid.get('reason','')[:50]}")
            print(f"\n💡 {path.get('tips','')[:100]}")
    else:
        print(f"Error: {r2['error']}")
    
    # 3. 视频转文章
    print("\n" + "="*60)
    print("[3/3] Video to Article...")
    r3 = await video_to_article("BV1CFjG6UExj")
    if "error" not in r3:
        print(f"Title: {r3['title']}")
        print(f"Owner: {r3['owner']}")
        print(f"\nArticle:\n{r3['article']}")
    else:
        print(f"Error: {r3['error']}")
    
    # 保存
    result = {"favorites": r1, "learning_path": r2, "article": r3}
    out_file = os.path.join(WORK_DIR, "phase3_results.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n{'='*60}")
    print(f"All results saved: {out_file}")

asyncio.run(main())
