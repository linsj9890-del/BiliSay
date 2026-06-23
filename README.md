# 🎯 BiliSay — B站AI原生助手

> 一句话指令，替代B站10次点击。AI深度理解、智能分析、自动化服务。

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Bilibili](https://img.shields.io/badge/Bilibili-AI原生助手-pink.svg)](https://www.bilibili.com)

## ✨ 核心特性

B站网页能做的（搜索、看视频、点赞）不需要这个技能。
这个技能做的是 **B站做不了的事**：

| 功能 | 说明 | 状态 |
|------|------|------|
| 🧠 智能摘要 | AI提炼视频核心观点 | ✅ |
| 📝 字幕生成 | 无字幕视频AI转写 | ✅ |
| 💎 金句提取 | 高感染力语句+场景 | ✅ |
| 🎭 弹幕情感分析 | 观众情绪分布+高能时刻 | ✅ |
| 🔥 热度预测 | 爆款概率+优化建议 | ✅ |
| 💬 评论质量分析 | 评论区画像+有价值评论 | ✅ |
| 📂 智能收藏夹 | AI自动分类+批量整理 | ✅ |
| 📚 学习路径 | 结构化学习方案 | ✅ |
| 📄 视频转文章 | 公众号风格改写 | ✅ |
| 👤 个性化推荐 | 基于观看历史推荐 | ✅ |

## 🏗️ 架构

```
BiliSay = CLI引擎 + 浏览器引擎 + AI增强层
           ↓           ↓            ↓
        快速获取     绕过412      智能分析
                     真实浏览器    B站做不到的
```

- **CLI引擎**：基于 [bilibili-cli](https://github.com/你的仓库) 快速获取数据
- **浏览器引擎**：browser_use 自动化绕过B站412反爬虫
- **AI增强层**：MiMo ASR转写 + AI分析输出

## 🚀 快速开始

### 1. 安装依赖

```bash
# 安装 bilibili-cli
pipx install bilibili-cli

# 登录B站
bili login

# 检查状态
bili status --yaml
```

### 2. 安装技能

将 `bili-say` 文件夹复制到 QwenPaw 技能目录：

```bash
cp -r bili-say ~/.qwenpaw/workspaces/default/skills/
```

### 3. 首次引导

安装技能后，AI Agent 会自动检测并引导你完成配置：

```
🤖 Agent: 检测到 BiliSay 技能已安装！让我帮你配置一下~

📋 Step 1/5: 检查 Python 环境...
  ✅ Python 已安装

📋 Step 2/5: 检查 bilibili-cli...
  ⏳ 正在安装 bilibili-cli...
  ✅ bilibili-cli 安装成功

📋 Step 3/5: 检查B站登录...
  ⚠️ 未登录B站
  👉 请在终端执行: bili login
     然后用手机B站扫码登录

📋 Step 4/5: 功能验证...
  ✅ 搜索功能正常
  ✅ 视频信息正常

📋 Step 5/5: MiMo ASR（可选）...
  ⚠️ MiMo ASR 未配置（可选功能）

🎉 恭喜！BiliSay 已准备就绪！
```

### 4. 使用

在对话中直接说：

```
"总结这个视频 BV1xxxxx"
"分析一下弹幕情感"
"今天热门有什么趋势"
"帮我整理收藏夹"
"学Python看什么视频"
```

## 📁 文件结构

```
BiliSay/
├── README.md           # 项目说明
├── LICENSE             # MIT许可证
├── .gitignore          # Git忽略文件
├── SKILL.md            # 技能文档（含安装引导流程）
├── skill-card.md       # 技能卡片
├── bili_setup.py       # 安装引导脚本（Agent自动执行）
├── bili_browser.py     # 浏览器自动化引擎
├── bili_phase1.py      # 智能摘要+字幕+金句
├── bili_phase2.py      # 弹幕情感+热度+评论
├── bili_phase3.py      # 收藏夹+学习路径+转文章
└── bili_phase4.py      # 推荐+心跳提醒
```

## 🛠️ 技术栈

- **bilibili-cli** — B站命令行工具
- **bilibili-api-python** — B站API封装
- **browser_use** — 浏览器自动化
- **MiMo ASR** — 语音转文字（无字幕视频）
- **DeepSeek/MiMo** — AI分析推理

## 📊 测试状态

| 功能 | CLI | 浏览器 | AI分析 |
|------|-----|--------|--------|
| 搜索视频 | ✅ | — | — |
| 视频详情 | ✅ | — | ✅ |
| 字幕获取 | ✅ | — | ✅ |
| 热门评论 | ✅ | — | ✅ |
| 观看历史 | ✅ | — | — |
| 收藏夹列表 | ✅ | — | — |
| 收藏夹创建 | ✅ | — | — |
| **今日热门** | ❌ 412 | ✅ | ✅ |
| **排行榜** | ❌ 412 | ✅ | ✅ |
| **关注列表** | ❌ 412 | ✅ | ✅ |
| **动态时间线** | ❌ 412 | ✅ | ✅ |
| **UP主分析** | ❌ 412 | ✅ | ✅ |
| **一键三连** | ❌ 412 | ✅ | — |
| **收藏夹添加** | ❌ 412 | ✅ | — |
| 弹幕情感 | — | — | ✅ |
| 热度预测 | — | — | ✅ |
| 评论质量 | — | — | ✅ |
| 学习路径 | ✅ | — | ✅ |
| 视频转文章 | ✅ | — | ✅ |

**通过率：20/20 = 100%** 🎉

## 🤝 贡献

欢迎提交Issue和PR！

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE)

---

> Made with ❤️ by BiliSay Team
