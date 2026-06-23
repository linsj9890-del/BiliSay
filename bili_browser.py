#!/usr/bin/env python3
"""
BiliSay 浏览器引擎 — 绕过412反爬虫 + AI增强分析
通过浏览器自动化获取B站数据，再用AI提炼出比B站原生更好的结果。

用法:
  python bili_browser.py hot              # 今日热门（AI分析趋势）
  python bili_browser.py rank             # 排行榜（AI解读排名）
  python bili_browser.py following        # 关注列表（AI画像）
  python bili_browser.py feed             # 动态时间线（AI筛选）
  python bili_browser.py user UID         # UP主分析（AI策略解读）
  python bili_browser.py user-videos UID  # UP主视频（AI内容分析）
  python bili_browser.py triple BV        # 一键三连
  python bili_browser.py toview           # 稍后观看列表
"""
import sys, json, os, time, re
from datetime import datetime

# ====== 浏览器操作层 ======

def browser_open(url, headed=True):
    """启动浏览器并打开页面"""
    # 这个模块设计为被AI Agent调用，实际浏览器操作由Agent的browser_use工具完成
    # 这里只输出需要执行的指令
    return {
        "action": "open",
        "url": url,
        "headed": headed,
    }

def browser_extract_data(page_type, raw_data):
    """
    从浏览器snapshot中提取结构化数据
    page_type: hot/rank/following/feed/user/user-videos/toview
    """
    extractors = {
        "hot": extract_hot,
        "rank": extract_rank,
        "following": extract_following,
        "feed": extract_feed,
        "user": extract_user,
        "user-videos": extract_user_videos,
        "toview": extract_toview,
    }
    extractor = extractors.get(page_type)
    if extractor:
        return extractor(raw_data)
    return raw_data

# ====== 数据提取器 ======

def extract_hot(raw):
    """从热门页面HTML/snapshot提取视频列表"""
    # 返回结构化的视频列表，供AI分析
    return {"type": "hot", "data": raw}

def extract_rank(raw):
    """从排行榜页面提取数据"""
    return {"type": "rank", "data": raw}

def extract_following(raw):
    """从关注列表页面提取数据"""
    return {"type": "following", "data": raw}

def extract_feed(raw):
    """从动态时间线提取数据"""
    return {"type": "feed", "data": raw}

def extract_user(raw):
    """从UP主页面提取数据"""
    return {"type": "user", "data": raw}

def extract_user_videos(raw):
    """从UP主视频列表提取数据"""
    return {"type": "user-videos", "data": raw}

def extract_toview(raw):
    """从稍后观看列表提取数据"""
    return {"type": "toview", "data": raw}

# ====== AI分析层 ======

def ai_analyze_hot(videos):
    """AI分析热门趋势"""
    prompt = f"""分析以下B站今日热门视频，给出：
1. 【趋势洞察】当前什么类型的内容在火？为什么？
2. 【创作者机会】如果你是UP主，做什么内容容易爆？
3. 【值得关注】推荐3个最值得看的视频，说明理由
4. 【数据洞察】播放量/点赞比最高的视频有什么特点？

视频数据：
{json.dumps(videos, ensure_ascii=False, indent=2)}
"""
    return prompt

def ai_analyze_rank(rankings):
    """AI解读排行榜"""
    prompt = f"""分析B站排行榜数据，给出：
1. 【霸榜原因】为什么这些视频能上榜？
2. 【内容趋势】各分区的内容方向有什么特点？
3. 【新锐UP主】有没有新面孔上榜？分析他们的策略
4. 【观看建议】推荐3个最值得花时间看的

排行榜数据：
{json.dumps(rankings, ensure_ascii=False, indent=2)}
"""
    return prompt

def ai_analyze_following(followings):
    """AI分析关注列表"""
    prompt = f"""分析我的B站关注列表，给出：
1. 【关注画像】我的兴趣分布是什么？
2. 【活跃度】哪些UP主最近很活跃？值得关注他们的新内容
3. 【取关建议】有没有长期不更新的UP主？建议精简
4. 【缺失领域】我可能还缺少关注哪些类型的内容？

关注数据：
{json.dumps(followings, ensure_ascii=False, indent=2)}
"""
    return prompt

def ai_analyze_feed(dynamics):
    """AI分析动态时间线"""
    prompt = f"""分析我的B站动态，给出：
1. 【今日亮点】今天最值得看的3条动态
2. 【内容质量】有没有高质量的推荐被淹没？
3. 【时间建议】什么时候看动态效率最高？
4. 【互动建议】哪些UP主的内容值得互动？

动态数据：
{json.dumps(dynamics, ensure_ascii=False, indent=2)}
"""
    return prompt

def ai_analyze_user(user_info):
    """AI分析UP主"""
    prompt = f"""分析这个B站UP主，给出：
1. 【内容定位】这个UP主的核心定位是什么？
2. 【成长策略】他的涨粉策略是什么？
3. 【内容特点】视频风格、更新频率、爆款率
4. 【是否值得关注】给一个明确的推荐/不推荐判断

UP主数据：
{json.dumps(user_info, ensure_ascii=False, indent=2)}
"""
    return prompt

def ai_analyze_user_videos(videos):
    """AI分析UP主视频"""
    prompt = f"""分析这个UP主的视频列表，给出：
1. 【内容矩阵】他的视频分哪几类？占比如何？
2. 【爆款分析】播放量最高的视频有什么共同特点？
3. 【更新规律】更新频率和时间有什么规律？
4. 【必看推荐】推荐3个最值得看的视频

视频数据：
{json.dumps(videos, ensure_ascii=False, indent=2)}
"""
    return prompt

# ====== 浏览器自动化指令生成 ======

def gen_hot_script():
    """生成热门页面数据提取的JS脚本"""
    return """
(function() {
    var items = document.querySelectorAll('.video-card, .rank-item, [class*="video-card"]');
    var results = [];
    items.forEach(function(item) {
        var titleEl = item.querySelector('h3, [class*="title"], .video-name');
        var authorEl = item.querySelector('[class*="author"], [class*="up-name"]');
        var viewEl = item.querySelector('[class*="view"], [class*="play"]');
        var linkEl = item.querySelector('a[href*="video"]');
        if (titleEl) {
            results.push({
                title: titleEl.textContent.trim(),
                author: authorEl ? authorEl.textContent.trim() : '',
                views: viewEl ? viewEl.textContent.trim() : '',
                url: linkEl ? linkEl.href : ''
            });
        }
    });
    return JSON.stringify(results);
})()
"""

def gen_following_script():
    """生成关注列表数据提取的JS脚本"""
    return """
(function() {
    var items = document.querySelectorAll('[class*="user-card"], [class*="up-card"], .card-list .card');
    var results = [];
    items.forEach(function(item) {
        var nameEl = item.querySelector('[class*="name"], [class*="uname"]');
        var descEl = item.querySelector('[class*="desc"], [class*="sign"]');
        var fansEl = item.querySelector('[class*="fans"]');
        if (nameEl) {
            results.push({
                name: nameEl.textContent.trim(),
                desc: descEl ? descEl.textContent.trim() : '',
                fans: fansEl ? fansEl.textContent.trim() : ''
            });
        }
    });
    return JSON.stringify(results);
})()
"""

def gen_triple_script():
    """生成一键三连的JS脚本"""
    return """
(function() {
    // 点赞
    var likeBtn = document.querySelector('[class*="like"][class*="btn"], .like-container .btn-text, [aria-label*="点赞"]');
    if (likeBtn && !likeBtn.classList.contains('on')) likeBtn.click();
    return 'liked';
})()
"""

def gen_user_script():
    """生成UP主页面数据提取的JS脚本"""
    return """
(function() {
    var info = {};
    var nameEl = document.querySelector('[class*="uname"], .header-name, h1');
    var fansEl = document.querySelector('[class*="fans"]');
    var signEl = document.querySelector('[class*="sign"], [class*="desc"]');
    var videoCountEl = document.querySelector('[class*="video-count"]');
    info.name = nameEl ? nameEl.textContent.trim() : '';
    info.fans = fansEl ? fansEl.textContent.trim() : '';
    info.sign = signEl ? signEl.textContent.trim() : '';
    info.videoCount = videoCountEl ? videoCountEl.textContent.trim() : '';
    return JSON.stringify(info);
})()
"""

# ====== 主入口 ======

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]
    
    # 输出浏览器操作指令（供Agent的browser_use工具执行）
    commands = {
        "hot": {
            "url": "https://www.bilibili.com/v/popular",
            "desc": "热门视频页面",
            "js": gen_hot_script(),
        },
        "rank": {
            "url": "https://www.bilibili.com/v/popular/rank/all",
            "desc": "排行榜页面",
            "js": gen_hot_script(),
        },
        "following": {
            "url": "https://space.bilibili.com/13609627/fans/follow",
            "desc": "关注列表页面",
            "js": gen_following_script(),
        },
        "feed": {
            "url": "https://t.bilibili.com/",
            "desc": "动态时间线页面",
            "js": gen_hot_script(),
        },
        "toview": {
            "url": "https://www.bilibili.com/list/watchlater",
            "desc": "稍后观看列表",
            "js": gen_hot_script(),
        },
    }

    if cmd in commands:
        info = commands[cmd]
        print(json.dumps({
            "command": cmd,
            "url": info["url"],
            "description": info["desc"],
            "extract_js": info["js"],
            "instruction": f"请用browser_use打开 {info['url']}，然后用eval执行提取脚本获取数据",
        }, ensure_ascii=False, indent=2))
    elif cmd == "user" and len(sys.argv) >= 3:
        uid = sys.argv[2]
        print(json.dumps({
            "command": "user",
            "url": f"https://space.bilibili.com/{uid}",
            "description": "UP主空间页面",
            "extract_js": gen_user_script(),
            "instruction": f"请用browser_use打开 https://space.bilibili.com/{uid}，然后用eval执行提取脚本",
        }, ensure_ascii=False, indent=2))
    elif cmd == "user-videos" and len(sys.argv) >= 3:
        uid = sys.argv[2]
        print(json.dumps({
            "command": "user-videos",
            "url": f"https://space.bilibili.com/{uid}/video",
            "description": "UP主视频列表页面",
            "extract_js": gen_hot_script(),
            "instruction": f"请用browser_use打开 https://space.bilibili.com/{uid}/video，然后用eval执行提取脚本",
        }, ensure_ascii=False, indent=2))
    elif cmd == "triple" and len(sys.argv) >= 3:
        bvid = sys.argv[2]
        print(json.dumps({
            "command": "triple",
            "url": f"https://www.bilibili.com/video/{bvid}",
            "description": f"对视频 {bvid} 执行三连",
            "steps": [
                "打开视频页",
                "用JS点击点赞按钮",
                "用JS点击投币按钮",
                "用JS点击收藏按钮",
            ],
            "instruction": f"请用browser_use打开 https://www.bilibili.com/video/{bvid}，然后依次执行三连操作",
        }, ensure_ascii=False, indent=2))
    else:
        print(f"未知命令: {cmd}")
        print(__doc__)
        sys.exit(1)
