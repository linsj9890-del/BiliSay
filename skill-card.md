## Description: <br>
B站AI原生助手。一句话指令，替代B站10次点击。AI深度理解、智能分析、自动化服务。双引擎架构（CLI+浏览器），绕过412反爬虫，10大AI增强功能。<br>

## Publisher: <br>
BiliSay <br>

### License/Terms of Use: <br>
MIT License <br>

## Use Case: <br>
当用户想深度理解 B 站视频内容、对比分析多个视频、规划学习路径时使用。适合学习者、研究者、内容创作者。<br>

### 核心能力: <br>
1. **智能摘要** — AI提炼视频核心观点、金句、知识框架<br>
2. **弹幕情感分析** — 观众情绪分布、高能时刻、互动模式<br>
3. **热度预测** — 爆款概率、数据洞察、优化建议<br>
4. **智能收藏夹** — AI自动分类、批量整理、一键三连<br>
5. **学习路径** — 结构化学习方案、视频转文章<br>
6. **浏览器引擎** — 绕过412反爬虫，支持所有B站功能<br>

### Deployment Geography for Use: <br>
中国大陆（B 站为主要平台）<br>

## Known Risks and Mitigations: <br>
Risk: 依赖 B 站 API，可能因接口变更失效。 <br>
Mitigation: bili CLI 持续维护，补充 MCP Server 作为兜底。 <br>
Risk: 弹幕/评论分析可能涉及用户隐私。 <br>
Mitigation: 只分析公开数据，不存储用户个人信息。 <br>

## Reference(s): <br>
- [bilibili-cli](https://github.com/) — B 站命令行工具 <br>
- [BiliSay](https://github.com/) — 项目主页 <br>

## Skill Output: <br>
**Output Type(s):** [Text, Markdown, YAML, JSON] <br>
**Output Format:** [Markdown with structured analysis, tables, emoji] <br>
**Output Parameters:** [1D-3D] <br>
**Other Properties Related to Output:** [Requires bili CLI; optional MCP Server for danmaku operations] <br>

## Installation: <br>
1. 复制 `bili-say` 文件夹到 QwenPaw 技能目录<br>
2. 运行 `python bili_setup.py` 完成引导<br>
3. 或直接对AI Agent说"帮我配置BiliSay"<br>

## Skill Version(s): <br>
1.0.0 <br>

## Ethical Considerations: <br>
本技能仅分析公开可用的 B 站数据。不绕过任何访问控制，不存储用户凭证，不进行批量爬取。所有操作均在用户本地执行。<br>
