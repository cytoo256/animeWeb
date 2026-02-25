#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键启动脚本
同时运行Mikanani爬虫和自动下载器
"""

import subprocess
import threading
import time
import sys
import webbrowser
from pathlib import Path

def run_scraper():
    """运行爬虫"""
    try:
        print("🎬 启动Mikanani爬虫...")
        subprocess.run([sys.executable, "mikanani_scraper.py"], cwd=Path(__file__).parent)
    except Exception as e:
        print(f"❌ 爬虫启动失败: {e}")


def run_downloader():
    """运行自动下载器"""
    try:
        print("⬇️ 启动自动下载器...")
        subprocess.run([sys.executable, "auto_downloader.py"], cwd=Path(__file__).parent)
    except Exception as e:
        print(f"❌ 下载器启动失败: {e}")

def run_web():
    """运行本地追番网页"""
    try:
        print("🌐 启动本地追番网页...")
        subprocess.run(
            [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8001"],
            cwd=Path(__file__).parent,
        )
    except Exception as e:
        print(f"❌ 网页启动失败: {e}")

def main():
    """主函数"""
    print("=== 一键启动Mikanani工具集 ===")
    print("1. Mikanani爬虫 - 搜索和下载种子")
    print("2. 自动下载器 - 自动开始BT下载")
    print("3. 本地追番网页 - 浏览器搜索/下载/播放")
    
    print("\n🚀 同时启动三个程序（爬虫 + 下载器 + 网页）...")
    scraper_thread = threading.Thread(target=run_scraper)
    downloader_thread = threading.Thread(target=run_downloader)
    web_thread = threading.Thread(target=run_web)
    
    downloader_thread.start()
    time.sleep(1)
    web_thread.start()
    time.sleep(1)
    scraper_thread.start()
    
    # 等待网页启动后自动打开浏览器
    time.sleep(3)
    try:
        webbrowser.open("http://127.0.0.1:8001")
        print("✅ 已自动打开浏览器")
    except Exception as e:
        print(f"⚠️ 自动打开浏览器失败: {e}")
        print("请手动打开: http://127.0.0.1:8001")
    
    scraper_thread.join()
    downloader_thread.join()
    web_thread.join()
    
    print("\n👋 程序已结束")

if __name__ == "__main__":
    main()
