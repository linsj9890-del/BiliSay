"""BiliSay Phase 2 - 智能分析功能"""
import sys, json, os, re, base64, subprocess, asyncio
from collections import Counter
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

def fmt(n):
    return f"{n/10000:.1f}w" if n >= 10000 else str(n)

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
# 功能 1：弹幕情感分析
# ═══════════════════════════════════════════════════

async def danmaku_sentiment(bvid):
    v = video.Video(bvid=bvid, credential=credential)
    info = await v.get_info()
    title = info.get("title","")
    
    # 获取弹幕
    all_dm = []
    for i in range(5):
        try:
            dms = await v.get_danmakus(page_index=i)
            for dm in dms:
                all_dm.append(dm.text if hasattr(dm, 'text') else str(dm))
        except:
            break
    
    if not all_dm:
        return {"error": "无法获取弹幕"}
    
    # 采样分析（弹幕太多时取样本）
    sample = all_dm[:200] if len(all_dm) > 200 else all_dm
    sample_text = "\n".join(sample)
    
    # AI 情感分析
    prompt = f"""请分析以下 B 站视频弹幕的情感分布：

视频标题：{title}
弹幕总数：{len(all_dm)}
样本弹幕（前{len(sample)}条）：
{sample_text}

请按以下格式输出：
【情感分布】
- 正面：XX%（如：支持/赞美/感动/开心）
- 中立：XX%（如：讨论/提问/陈述事实）
- 负面：XX%（如：批评/嘲讽/不满）

【情绪关键词】
- 正面高频词：xxx, xxx
- 负面高频词：xxx, xxx

【观众情绪画像】一句话描述观众整体情绪

【高能时刻】弹幕最密集的讨论点（如果有）"""
    
    analysis = mimo_llm(prompt)
    
    # 词频统计
    word_freq = Counter([dm for dm in all_dm if len(dm) > 1]).most_common(15)
    
    return {
        "bvid": bvid, "title": title,
        "total_danmaku": len(all_dm),
        "analysis": analysis,
        "hot_words": word_freq,
    }


# ═══════════════════════════════════════════════════
# 功能 2：热度预测
# ═══════════════════════════════════════════════════

async def hotness_prediction(bvid):
    v = video.Video(bvid=bvid, credential=credential)
    info = await v.get_info()
    title = info.get("title","")
    owner = info.get("owner",{}).get("name","")
    duration = info.get("duration",0)
    stat = info.get("stat",{})
    
    view = stat.get("view",0)
    like = stat.get("like",0)
    coin = stat.get("coin",0)
    favorite = stat.get("favorite",0)
    share = stat.get("share",0)
    danmaku = stat.get("danmaku",0)
    
    # 计算关键指标
    like_rate = like / max(view, 1) * 100
    coin_rate = coin / max(view, 1) * 100
    fav_rate = favorite / max(view, 1) * 100
    share_rate = share / max(view, 1) * 100
    danmaku_density = danmaku / max(duration, 1) * 60  # 每分钟弹幕数
    
    # 获取弹幕时间分布
    all_dm = []
    for i in range(3):
        try:
            dms = await v.get_danmakus(page_index=i)
            for dm in dms:
                all_dm.append(dm)
        except:
            break
    
    # 前30秒弹幕数
    early_dm = sum(1 for dm in all_dm if hasattr(dm, 'send_time') and dm.send_time <= 30)
    
    # UP主历史数据
    from bilibili_api import user
    u = user.User(uid=int(info.get("owner",{}).get("mid",0)), credential=credential)
    try:
        up_stat = await u.get_up_stat()
        total_fans = up_stat.get("follower",0)
        total_play = up_stat.get("archive",{}).get("view",0)
    except:
        total_fans = 0
        total_play = 0
    
    prompt = f"""请根据以下视频数据，预测这个视频的热度表现：

视频标题：{title}
UP主：{owner}（粉丝：{fmt(total_fans)}，总播放：{fmt(total_play)}）
时长：{duration}秒

数据指标：
- 播放量：{fmt(view)}
- 点赞率：{like_rate:.2f}%（正常3-8%，优秀>10%）
- 投币率：{coin_rate:.2f}%（正常1-3%）
- 收藏率：{fav_rate:.2f}%（正常2-5%）
- 分享率：{share_rate:.2f}%（正常1-3%）
- 弹幕密度：{danmaku_density:.1f}条/分钟
- 前30秒弹幕：{early_dm}条

请按以下格式输出：
【热度评分】XX/100
【数据评级】优秀/良好/一般/较差
【核心优势】1-2个亮点
【潜在风险】1-2个问题
【爆款概率】XX%（是否有可能成为爆款）
【优化建议】如果要提升热度，可以怎么做"""
    
    analysis = mimo_llm(prompt)
    
    return {
        "bvid": bvid, "title": title, "owner": owner,
        "stats": {
            "view": view, "like": like, "coin": coin,
            "favorite": favorite, "share": share, "danmaku": danmaku,
        },
        "rates": {
            "like_rate": round(like_rate, 2),
            "coin_rate": round(coin_rate, 2),
            "fav_rate": round(fav_rate, 2),
            "share_rate": round(share_rate, 2),
            "danmaku_density": round(danmaku_density, 1),
            "early_dm": early_dm,
        },
        "analysis": analysis,
    }


# ═══════════════════════════════════════════════════
# 功能 3：评论质量分析
# ═══════════════════════════════════════════════════

async def comment_quality(bvid):
    v = video.Video(bvid=bvid, credential=credential)
    info = await v.get_info()
    title = info.get("title","")
    
    # 获取热门评论
    comments_data = await comment.get_comments(
        oid=info.get("aid",0),
        type_=CommentResourceType.VIDEO,
        order=OrderType.LIKE,
        credential=credential,
    )
    
    hot_comments = []
    for r in comments_data.get("replies",[])[:20]:
        hot_comments.append({
            "user": r.get("member",{}).get("uname",""),
            "content": r.get("content",{}).get("message",""),
            "likes": r.get("like",0),
            "reply_count": r.get("rcount",0),
        })
    
    if not hot_comments:
        return {"error": "无法获取评论"}
    
    # 统计
    total_likes = sum(c["likes"] for c in hot_comments)
    avg_likes = total_likes / len(hot_comments)
    high_quality = [c for c in hot_comments if c["likes"] > avg_likes]
    
    # AI 分析
    comments_text = "\n".join([
        f"[{c['likes']}赞] {c['content'][:80]}" for c in hot_comments[:15]
    ])
    
    prompt = f"""请分析以下 B 站视频评论质量：

视频标题：{title}
评论数：{len(hot_comments)} 条热门评论

评论内容：
{comments_text}

请按以下格式输出：
【评论质量评分】XX/100
【质量分布】
- 高质量（有见地/有信息量）：XX%
- 中等（普通互动/跟风）：XX%
- 低质量（水评论/无意义）：XX%

【代表性评论】TOP 3 最有价值的评论
1. "xxx" — 理由：xxx
2. "xxx" — 理由：xxx
3. "xxx" — 理由：xxx

【评论区画像】一句话描述评论区整体氛围

【隐藏洞察】从评论中能发现什么有趣的信息"""
    
    analysis = mimo_llm(prompt)
    
    return {
        "bvid": bvid, "title": title,
        "total_hot_comments": len(hot_comments),
        "avg_likes": round(avg_likes, 1),
        "high_quality_count": len(high_quality),
        "comments": hot_comments[:10],
        "analysis": analysis,
    }


# ═══════════════════════════════════════════════════
# 主函数
# ═══════════════════════════════════════════════════

async def main():
    bvid = "BV1CFjG6UExj"
    
    print("="*60)
    print("BILISAY PHASE 2 - SMART ANALYSIS")
    print("="*60)
    
    # 1. 弹幕情感分析
    print("\n[1/3] Danmaku Sentiment Analysis...")
    r1 = await danmaku_sentiment(bvid)
    if "error" not in r1:
        print(f"Title: {r1['title']}")
        print(f"Total danmaku: {r1['total_danmaku']}")
        print(f"Hot words: {r1['hot_words']}")
        print(f"\nAnalysis:\n{r1['analysis']}")
    else:
        print(f"Error: {r1['error']}")
    
    # 2. 热度预测
    print("\n" + "="*60)
    print("[2/3] Hotness Prediction...")
    r2 = await hotness_prediction(bvid)
    if "error" not in r2:
        print(f"Title: {r2['title']}")
        print(f"Stats: view={fmt(r2['stats']['view'])} like={fmt(r2['stats']['like'])}")
        print(f"Rates: like={r2['rates']['like_rate']}% coin={r2['rates']['coin_rate']}%")
        print(f"\nAnalysis:\n{r2['analysis']}")
    else:
        print(f"Error: {r2['error']}")
    
    # 3. 评论质量分析
    print("\n" + "="*60)
    print("[3/3] Comment Quality Analysis...")
    r3 = await comment_quality(bvid)
    if "error" not in r3:
        print(f"Title: {r3['title']}")
        print(f"Hot comments: {r3['total_hot_comments']}")
        print(f"Avg likes: {r3['avg_likes']}")
        print(f"\nAnalysis:\n{r3['analysis']}")
    else:
        print(f"Error: {r3['error']}")
    
    # 保存
    result = {"sentiment": r1, "hotness": r2, "comment_quality": r3}
    out_file = os.path.join(WORK_DIR, f"{bvid}_phase2.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n{'='*60}")
    print(f"All results saved: {out_file}")

asyncio.run(main())
