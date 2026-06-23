"""BiliSay Phase 4 - 自动化功能"""
import sys, json, os, re, subprocess, asyncio, time
from collections import Counter
from datetime import datetime
sys.path.insert(0, r"C:\Users\linsj9890\pipx\venvs\bilibili-cli\Lib\site-packages")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from bilibili_api import video, Credential, user, dynamic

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
STATE_FILE = os.path.join(WORK_DIR, "bili_heartbeat_state.json")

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
# 状态管理
# ═══════════════════════════════════════════════════

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"followings": {}, "watched": [], "favorites": [], "last_check": None}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2, default=str)


# ═══════════════════════════════════════════════════
# 功能 1：心跳提醒（追更）
# ═══════════════════════════════════════════════════

async def heartbeat_check():
    """检查关注的UP主是否有新视频"""
    state = load_state()
    
    # 获取关注列表（使用关注API）
    try:
        from bilibili_api import user
        # 从credential获取当前用户ID
        import httpx
        r = httpx.get("https://api.bilibili.com/x/web-interface/nav", 
                      cookies={"SESSDATA": credential.sessdata})
        nav = r.json()
        uid = nav.get("data",{}).get("mid",0)
        
        if uid:
            u = user.User(uid=uid, credential=credential)
            followings = await u.get_followings()
        else:
            followings = []
    except Exception as e:
        followings = []
    
    if not followings:
        return {"error": "无法获取关注列表"}
    
    # 检查每个UP主的最新视频
    new_videos = []
    for up in followings[:20]:  # 限制检查数量
        uid = up.get("mid",0)
        name = up.get("uname","")
        
        try:
            u = user.User(uid=uid, credential=credential)
            vids = await u.get_videos()
            
            if vids and "list" in vids:
                vlist = vids["list"].get("vlist",[])
                if vlist:
                    latest = vlist[0]
                    bvid = latest.get("bvid","")
                    title = latest.get("title","")
                    created = latest.get("created",0)
                    
                    # 检查是否是新的
                    last_known = state["followings"].get(str(uid),{}).get("last_bvid","")
                    if bvid != last_known and last_known != "":
                        new_videos.append({
                            "uid": uid, "name": name,
                            "bvid": bvid, "title": title,
                            "created": datetime.fromtimestamp(created).strftime("%m-%d %H:%M"),
                            "duration": latest.get("length",""),
                        })
                    
                    # 更新状态
                    state["followings"][str(uid)] = {
                        "name": name,
                        "last_bvid": bvid,
                        "last_title": title,
                        "last_check": datetime.now().isoformat(),
                    }
        except:
            continue
    
    state["last_check"] = datetime.now().isoformat()
    save_state(state)
    
    return {
        "total_followings": len(followings),
        "new_videos": new_videos,
        "check_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


# ═══════════════════════════════════════════════════
# 功能 2：个性化推荐
# ═══════════════════════════════════════════════════

async def personalized_recommend():
    """基于观看历史和收藏夹生成个性化推荐"""
    state = load_state()
    
    # 1. 获取观看历史
    try:
        cmd = ["bili", "history", "--yaml"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        history = r.stdout
    except:
        history = ""
    
    # 2. 获取收藏夹
    try:
        from bilibili_api import favorite
        favs = await favorite.get_mylist(credential=credential)
        fav_list = []
        for fav in favs.get("list",[]):
            fav_list.append({
                "title": fav.get("title",""),
                "count": fav.get("media_count",0),
            })
    except:
        fav_list = []
    
    # 3. 获取关注UP主最新视频
    try:
        import httpx
        r = httpx.get("https://api.bilibili.com/x/web-interface/nav", 
                      cookies={"SESSDATA": credential.sessdata})
        nav = r.json()
        uid = nav.get("data",{}).get("mid",0)
        
        if uid:
            u = user.User(uid=uid, credential=credential)
            followings = await u.get_followings()
        else:
            followings = []
        up_videos = []
        for up in followings[:10]:
            try:
                uid = up.get("mid",0)
                name = up.get("uname","")
                u2 = user.User(uid=uid, credential=credential)
                vids = await u2.get_videos()
                if vids and "list" in vids:
                    for v in vids["list"].get("vlist",[])[:2]:
                        up_videos.append({
                            "title": v.get("title",""),
                            "author": name,
                            "bvid": v.get("bvid",""),
                            "play": v.get("play",0),
                        })
            except:
                continue
    except:
        up_videos = []
    
    # 4. AI 生成推荐
    prompt = f"""请基于以下用户数据，生成个性化推荐：

【观看历史】（最近记录）
{history[:1000] if history else "暂无数据"}

【收藏夹】
{json.dumps(fav_list, ensure_ascii=False)[:500] if fav_list else "暂无数据"}

【关注UP主最新视频】
{json.dumps(up_videos[:10], ensure_ascii=False)[:1000] if up_videos else "暂无数据"}

请按以下格式输出：
【用户画像】一句话描述这个用户的兴趣
【推荐内容】推荐5个内容（来自以上列表），每个说明推荐理由
【探索建议】推荐1个用户可能感兴趣的新领域"""
    
    recommendation = mimo_llm(prompt)
    
    return {
        "history_available": bool(history),
        "favorite_count": len(fav_list),
        "following_count": len(up_videos),
        "recommendation": recommendation,
    }


# ═══════════════════════════════════════════════════
# 功能 3：动态监控
# ═══════════════════════════════════════════════════

async def dynamic_monitor():
    """监控动态时间线，提取有价值内容"""
    try:
        import httpx
        r = httpx.get("https://api.bilibili.com/x/web-interface/nav", 
                      cookies={"SESSDATA": credential.sessdata})
        nav = r.json()
        uid = nav.get("data",{}).get("mid",0)
        
        if uid:
            d = dynamic.Dynamic(uid=uid, credential=credential)
            dynamics = await d.get_dynamic_page_list()
        else:
            dynamics = {}
    except:
        dynamics = {}
    
    items = []
    for item in dynamics.get("items",[])[:15]:
        author = item.get("modules",{}).get("module_author",{})
        desc = item.get("modules",{}).get("module_dynamic",{}).get("desc",{})
        major = item.get("modules",{}).get("module_dynamic",{}).get("major",{})
        
        items.append({
            "type": item.get("type",""),
            "author": author.get("name",""),
            "text": desc.get("text","")[:100] if desc else "",
            "title": major.get("archive",{}).get("title","") if major else "",
        })
    
    # AI 分析有价值内容
    if items:
        items_text = "\n".join([
            f"[{it['type']}] {it['author']}: {it['title'] or it['text'][:50]}"
            for it in items
        ])
        
        prompt = f"""请分析以下B站动态，推荐值得观看的内容：

{items_text}

请推荐3-5个最值得看的，说明理由。"""
        
        analysis = mimo_llm(prompt)
    else:
        analysis = "暂无动态"
    
    return {
        "total_dynamics": len(items),
        "items": items[:10],
        "analysis": analysis,
    }


# ═══════════════════════════════════════════════════
# 主函数
# ═══════════════════════════════════════════════════

async def main():
    print("="*60)
    print("BILISAY PHASE 4 - AUTOMATION")
    print("="*60)
    
    # 1. 心跳提醒
    print("\n[1/3] Heartbeat Check...")
    r1 = await heartbeat_check()
    if "error" not in r1:
        print(f"Check time: {r1['check_time']}")
        print(f"Following: {r1['total_followings']}")
        print(f"New videos: {len(r1['new_videos'])}")
        for v in r1['new_videos']:
            print(f"  🔔 @{v['name']}: {v['title']} ({v['created']})")
    else:
        print(f"Error: {r1['error']}")
    
    # 2. 个性化推荐
    print("\n" + "="*60)
    print("[2/3] Personalized Recommend...")
    r2 = await personalized_recommend()
    if "error" not in r2:
        print(f"History: {'✓' if r2['history_available'] else '✗'}")
        print(f"Favorites: {r2['favorite_count']}")
        print(f"Following: {r2['following_count']}")
        print(f"\nRecommendation:\n{r2['recommendation']}")
    else:
        print(f"Error: {r2['error']}")
    
    # 3. 动态监控
    print("\n" + "="*60)
    print("[3/3] Dynamic Monitor...")
    r3 = await dynamic_monitor()
    if "error" not in r3:
        print(f"Dynamics: {r3['total_dynamics']}")
        print(f"\nAnalysis:\n{r3['analysis']}")
    else:
        print(f"Error: {r3['error']}")
    
    # 保存
    result = {"heartbeat": r1, "recommend": r2, "dynamic": r3}
    out_file = os.path.join(WORK_DIR, "phase4_results.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n{'='*60}")
    print(f"All results saved: {out_file}")

asyncio.run(main())
