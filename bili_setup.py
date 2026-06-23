#!/usr/bin/env python3
"""
BiliSay 安装引导脚本
由AI Agent自动调用，引导用户完成首次配置。

流程：
1. 检查环境（Python、pipx、bili CLI）
2. 安装缺失依赖
3. 引导B站登录
4. 功能验证测试
5. 可选：配置 MiMo ASR
"""
import sys, os, json, subprocess, shutil
from pathlib import Path

# ====== 配置 ======
REQUIRED_BINS = ["python", "pipx"]
BILI_CLI_PACKAGE = "bilibili-cli"
CREDENTIAL_DIR = Path.home() / ".bilibili-cli"
CREDENTIAL_FILE = CREDENTIAL_DIR / "credential.json"

# ====== 检查函数 ======

def check_bin(name):
    """检查命令是否可用"""
    return shutil.which(name) is not None

def check_bili_cli():
    """检查bili CLI是否已安装"""
    try:
        result = subprocess.run(["bili", "--version"], capture_output=True, text=True, timeout=10)
        return result.returncode == 0, result.stdout.strip()
    except:
        return False, ""

def check_login():
    """检查B站登录状态"""
    try:
        result = subprocess.run(["bili", "status", "--yaml"], capture_output=True, text=True, timeout=10)
        if result.returncode == 0 and "logged_in: true" in result.stdout.lower():
            return True
        return False
    except:
        return False

def check_mimo_key():
    """检查MiMo ASR API Key"""
    # 检查环境变量
    if os.environ.get("MIMO_API_KEY"):
        return True, "环境变量已设置"
    # 检查QwenPaw配置
    config_paths = [
        Path.home() / ".qwenpaw" / "config.yaml",
        Path.home() / ".qwenpaw" / "config.json",
    ]
    for p in config_paths:
        if p.exists():
            try:
                content = p.read_text(encoding="utf-8")
                if "mimo" in content.lower() or "token-plan" in content.lower():
                    return True, "QwenPaw配置已设置"
            except:
                pass
    return False, "未配置"

def test_search():
    """测试搜索功能"""
    try:
        result = subprocess.run(
            ["bili", "search", "Python", "--type", "video", "--yaml"],
            capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace"
        )
        return result.returncode == 0 and "bvid" in result.stdout.lower()
    except:
        return False

def test_video_info():
    """测试视频信息获取"""
    try:
        result = subprocess.run(
            ["bili", "video", "BV1GJ411x7h7", "--yaml"],
            capture_output=True, text=True, timeout=15, encoding="utf-8", errors="replace"
        )
        return result.returncode == 0
    except:
        return False

# ====== 引导流程 ======

def run_onboarding():
    """执行完整的引导流程"""
    print("=" * 60)
    print("🎯 BiliSay 安装引导")
    print("=" * 60)
    
    steps = []
    all_ok = True
    
    # Step 1: 检查 Python
    print("\n📋 Step 1/5: 检查 Python 环境...")
    if check_bin("python"):
        print("  ✅ Python 已安装")
        steps.append(("Python环境", True, ""))
    else:
        print("  ❌ Python 未安装")
        print("  👉 请安装 Python 3.8+: https://python.org")
        steps.append(("Python环境", False, "需要安装Python 3.8+"))
        all_ok = False
    
    # Step 2: 检查/安装 bilibili-cli
    print("\n📋 Step 2/5: 检查 bilibili-cli...")
    installed, version = check_bili_cli()
    if installed:
        print(f"  ✅ bilibili-cli 已安装 ({version})")
        steps.append(("bili CLI", True, version))
    else:
        print("  ⏳ 正在安装 bilibili-cli...")
        if check_bin("pipx"):
            try:
                result = subprocess.run(
                    ["pipx", "install", BILI_CLI_PACKAGE],
                    capture_output=True, text=True, timeout=120
                )
                if result.returncode == 0:
                    print("  ✅ bilibili-cli 安装成功")
                    steps.append(("bili CLI", True, "新安装"))
                else:
                    print(f"  ❌ 安装失败: {result.stderr[:200]}")
                    steps.append(("bili CLI", False, result.stderr[:100]))
                    all_ok = False
            except Exception as e:
                print(f"  ❌ 安装异常: {e}")
                steps.append(("bili CLI", False, str(e)[:100]))
                all_ok = False
        else:
            print("  ❌ pipx 未安装，请先安装: pip install pipx")
            steps.append(("bili CLI", False, "需要先安装pipx"))
            all_ok = False
    
    # Step 3: 检查登录状态
    print("\n📋 Step 3/5: 检查B站登录...")
    if check_login():
        print("  ✅ 已登录B站")
        steps.append(("B站登录", True, ""))
    else:
        print("  ⚠️ 未登录B站")
        print("  👉 请在终端执行: bili login")
        print("     然后用手机B站扫码登录")
        steps.append(("B站登录", False, "需要扫码登录"))
        all_ok = False
    
    # Step 4: 功能测试
    print("\n📋 Step 4/5: 功能验证...")
    test_results = []
    
    if test_search():
        print("  ✅ 搜索功能正常")
        test_results.append(("搜索", True))
    else:
        print("  ❌ 搜索功能异常")
        test_results.append(("搜索", False))
    
    if test_video_info():
        print("  ✅ 视频信息正常")
        test_results.append(("视频信息", True))
    else:
        print("  ❌ 视频信息异常")
        test_results.append(("视频信息", False))
    
    steps.append(("功能测试", all(test_passed for _, test_passed in test_results), 
                   str(test_results)))
    
    # Step 5: MiMo ASR（可选）
    print("\n📋 Step 5/5: MiMo ASR 语音转写（可选）...")
    mimo_ok, mimo_msg = check_mimo_key()
    if mimo_ok:
        print(f"  ✅ MiMo ASR 已配置 ({mimo_msg})")
        steps.append(("MiMo ASR", True, mimo_msg))
    else:
        print("  ⚠️ MiMo ASR 未配置")
        print("  💡 这是可选功能，用于无字幕视频的AI转写")
        print("     如果需要，请配置 MiMo API Key")
        steps.append(("MiMo ASR", False, "未配置（可选）"))
    
    # 汇总报告
    print("\n" + "=" * 60)
    print("📊 引导结果汇总")
    print("=" * 60)
    
    for step_name, ok, detail in steps:
        status = "✅" if ok else "❌"
        detail_str = f" ({detail})" if detail else ""
        print(f"  {status} {step_name}{detail_str}")
    
    print("\n" + "-" * 60)
    
    if all_ok:
        print("🎉 恭喜！BiliSay 已准备就绪！")
        print("\n现在你可以试试：")
        print('  • "总结这个视频 BV1xxxxx"')
        print('  • "分析一下弹幕情感"')
        print('  • "今天热门有什么趋势"')
        print('  • "帮我整理收藏夹"')
        print('  • "学Python看什么视频"')
    else:
        print("⚠️ 部分配置未完成，请按上述提示修复后重新运行引导。")
        print("\n修复后执行: python bili_setup.py")
    
    print("=" * 60)
    
    # 输出JSON结果供Agent解析
    result = {
        "success": all_ok,
        "steps": [{"name": s[0], "ok": s[1], "detail": s[2]} for s in steps],
    }
    print("\n<!-- RESULT_JSON:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("-->")
    
    return all_ok

if __name__ == "__main__":
    success = run_onboarding()
    sys.exit(0 if success else 1)
