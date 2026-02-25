#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动BT下载器
功能：监控downloads文件夹，自动使用种子文件开始下载
"""

import os
import time
import shutil
import subprocess
import threading
import glob
import requests
from pathlib import Path
import sys

class AutoBTDownloader:
    def __init__(self, downloads_dir="./downloads", completed_dir="./completed"):
        self.downloads_dir = Path(downloads_dir)
        self.completed_dir = Path(completed_dir)
        self.processed_files = set()
        self.running = True
        self.qb_webui_url = os.environ.get("QB_WEBUI_URL", "http://127.0.0.1:9090").rstrip("/")
        self.qb_username = os.environ.get("QB_USERNAME", "admin")
        self.qb_password = os.environ.get("QB_PASSWORD", "adminadmin")
        
        # 创建目录
        self.downloads_dir.mkdir(exist_ok=True)
        self.completed_dir.mkdir(exist_ok=True)
        
        print(f"监控目录: {self.downloads_dir.absolute()}")
        print(f"完成目录: {self.completed_dir.absolute()}")
    
    def find_torrent_client(self):
        """查找可用的BT客户端"""
        clients = [
            # qBittorrent (推荐)
            {
                'name': 'qBittorrent',
                'cmd': ['qbittorrent.exe'],
                'args': ['--skip-dialog=true', '--no-splash', '--webui-port=9090'],
                'portable_paths': [
                    './qbittorrent/qbittorrent.exe',
                    './tools/qbittorrent.exe',
                    'C:/Program Files/qBittorrent/qbittorrent.exe',
                    'C:/Program Files (x86)/qBittorrent/qbittorrent.exe',
                    'C:/Program Files/qBittorrent Enhanced/qbittorrent.exe',
                    'C:/Program Files (x86)/qBittorrent Enhanced/qbittorrent.exe',
                    'E:/qBittorrent/qbittorrent.exe',
                    'C:/Users/*/AppData/Local/qBittorrent/qbittorrent.exe',
                    'C:/Users/*/AppData/Local/Programs/qBittorrent/qbittorrent.exe',
                    'C:/Users/*/AppData/Local/qBittorrent Enhanced/qbittorrent.exe',
                    'C:/Users/*/AppData/Local/Programs/qBittorrent Enhanced/qbittorrent.exe'
                ]
            },
            # uTorrent
            {
                'name': 'uTorrent',
                'cmd': ['utorrent.exe'],
                'args': [],
                'portable_paths': [
                    './utorrent/utorrent.exe',
                    './tools/utorrent.exe',
                    'C:/Program Files/uTorrent/utorrent.exe',
                    'C:/Program Files (x86)/uTorrent/utorrent.exe'
                ]
            },
            # Transmission
            {
                'name': 'Transmission',
                'cmd': ['transmission-gtk.exe'],
                'args': [],
                'portable_paths': [
                    './transmission/transmission-gtk.exe',
                    './tools/transmission-gtk.exe',
                    'C:/Program Files/Transmission/transmission-gtk.exe'
                ]
            }
        ]
        
        for client in clients:
            # 检查系统PATH中是否有命令
            try:
                subprocess.run([client['cmd'][0], '--version'], 
                             capture_output=True, check=True, timeout=5)
                return client
            except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
                pass
            
            # 检查常见安装路径
            for path in client['portable_paths']:
                # 使用glob匹配通配符路径
                matches = glob.glob(path)
                for match in matches:
                    if os.path.exists(match):
                        client['cmd'] = [match]
                        return client
        
        return None
    
    def start_qbittorrent_webui(self):
        """启动qBittorrent WebUI"""
        try:
            client = self.find_torrent_client()
            if not client:
                return False
            
            print("🚀 启动qBittorrent WebUI...")
            cmd = client['cmd'] + client['args']
            subprocess.Popen(cmd, shell=False)
            
            # 等待WebUI启动
            for i in range(10):  # 最多等待10秒
                try:
                    response = requests.get(f"{self.qb_webui_url}/api/v2/app/version", timeout=2)
                    if response.status_code == 200:
                        print("✅ qBittorrent WebUI已启动")
                        return True
                except:
                    pass
                time.sleep(1)
            
            print("⚠️ WebUI启动超时")
            return False
            
        except Exception as e:
            print(f"❌ 启动WebUI失败: {e}")
            return False
    
    def login_webui(self):
        """登录WebUI"""
        try:
            session = requests.Session()
            
            # 首先尝试不登录（因为勾选了"对本地主机上的客户端跳过身份验证"）
            try:
                response = session.get(f"{self.qb_webui_url}/api/v2/app/version", timeout=3)
                if response.status_code == 200:
                    print("✅ WebUI连接成功（跳过身份验证）")
                    return session
            except:
                pass
            
            # 如果跳过验证失败，尝试正常登录
            login_data = {
                'username': self.qb_username,
                'password': self.qb_password
            }
            response = session.post(f"{self.qb_webui_url}/api/v2/auth/login", data=login_data)
            
            if response.status_code == 200 and 'Cookie' in response.headers:
                print("✅ WebUI登录成功")
                return session
            else:
                print("❌ WebUI登录失败")
                print(f"状态码: {response.status_code}")
                print(f"响应: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ WebUI登录错误: {e}")
            return None
    
    def add_torrent_webui(self, session, torrent_file):
        """通过WebUI添加种子"""
        try:
            # 设置下载目录
            download_dir = str(self.completed_dir.absolute())
            
            # 读取种子文件
            with open(torrent_file, 'rb') as f:
                torrent_data = f.read()
            
            # 上传种子文件
            files = {'torrents': (torrent_file.name, torrent_data)}
            data = {
                'savepath': download_dir,
                'autoTMM': 'false',  # 不使用自动Torrent管理
                'paused': 'false',    # 不暂停，立即开始下载
                'skip_checking': 'false'
            }
            
            response = session.post(f"{self.qb_webui_url}/api/v2/torrents/add", files=files, data=data)
            
            if response.status_code == 200:
                print(f"✅ 种子已添加到下载队列: {torrent_file.name}")
                return True
            else:
                print(f"❌ 添加种子失败: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ WebUI添加种子错误: {e}")
            return False
    
    def start_download(self, torrent_file):
        """开始下载种子文件"""
        try:
            print(f"🚀 开始自动下载: {torrent_file.name}")
            
            # 方法1: 尝试使用WebUI (推荐)
            if self.start_qbittorrent_webui():
                session = self.login_webui()
                if session and self.add_torrent_webui(session, torrent_file):
                    # 移动种子文件到processing目录
                    processing_dir = self.downloads_dir / "processing"
                    processing_dir.mkdir(exist_ok=True)
                    
                    new_path = processing_dir / torrent_file.name
                    shutil.move(str(torrent_file), str(new_path))
                    
                    print(f"✅ 自动下载已开始，文件将保存到: {self.completed_dir}")
                    print(f"📁 种子文件已移动到: {new_path}")
                    return True
            
            # 方法2: 如果WebUI失败，使用传统方法
            print("⚠️ WebUI方法失败，使用传统方法...")
            return self.start_download_traditional(torrent_file)
            
        except Exception as e:
            print(f"❌ 启动下载失败: {e}")
            return False
    
    def start_download_traditional(self, torrent_file):
        """传统下载方法（作为备用）"""
        client = self.find_torrent_client()
        
        if not client:
            print("❌ 未找到可用的BT客户端")
            return False
        
        try:
            print(f"🚀 使用 {client['name']} 开始下载: {torrent_file.name}")
            
            # 构建命令
            cmd = client['cmd'] + client['args'] + [str(torrent_file.absolute())]
            
            # 启动下载 (非阻塞)
            subprocess.Popen(cmd, shell=False)
            
            # 移动种子文件到processing目录
            processing_dir = self.downloads_dir / "processing"
            processing_dir.mkdir(exist_ok=True)
            
            new_path = processing_dir / torrent_file.name
            shutil.move(str(torrent_file), str(new_path))
            
            print(f"✅ 已开始下载，种子文件已移动到: {new_path}")
            print("⚠️ 请手动确认下载对话框")
            return True
            
        except Exception as e:
            print(f"❌ 启动下载失败: {e}")
            return False
    
    def check_magnet_links(self):
        """检查磁力链接文件"""
        for txt_file in self.downloads_dir.glob("*.txt"):
            if txt_file.name in self.processed_files:
                continue
                
            try:
                with open(txt_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if 'magnet:' in content:
                        print(f"🧲 发现磁力链接: {txt_file.name}")
                        
                        # 查找BT客户端并打开磁力链接
                        client = self.find_torrent_client()
                        if client:
                            try:
                                # 提取磁力链接
                                lines = content.split('\n')
                                magnet_link = None
                                for line in lines:
                                    if line.strip().startswith('magnet:'):
                                        magnet_link = line.strip()
                                        break
                                
                                if magnet_link:
                                    print(f"🚀 使用 {client['name']} 打开磁力链接")
                                    subprocess.Popen(client['cmd'] + [magnet_link])
                                    
                                    # 移动文件
                                    processing_dir = self.downloads_dir / "processing"
                                    processing_dir.mkdir(exist_ok=True)
                                    new_path = processing_dir / txt_file.name
                                    shutil.move(str(txt_file), str(new_path))
                                    
                                    self.processed_files.add(txt_file.name)
                                    print(f"✅ 磁力链接已打开，文件已移动到: {new_path}")
                                else:
                                    print("❌ 未找到有效的磁力链接")
                            except Exception as e:
                                print(f"❌ 打开磁力链接失败: {e}")
                        else:
                            print("❌ 未找到可用的BT客户端来打开磁力链接")
                        
            except Exception as e:
                print(f"❌ 读取磁力链接文件失败: {e}")
    
    def monitor_downloads(self):
        """监控下载文件夹"""
        print("👀 开始监控下载文件夹...")
        print("按 Ctrl+C 停止监控")
        
        try:
            while self.running:
                # 检查种子文件
                torrent_files = list(self.downloads_dir.glob("*.torrent"))
                
                for torrent_file in torrent_files:
                    if torrent_file.name not in self.processed_files:
                        self.start_download(torrent_file)
                        self.processed_files.add(torrent_file.name)
                
                # 检查磁力链接文件
                self.check_magnet_links()
                
                # 等待一段时间再检查
                time.sleep(2)
                
        except KeyboardInterrupt:
            print("\n👋 监控已停止")
            self.running = False
    
    def start_monitoring(self):
        """开始监控"""
        # 检查初始文件
        initial_torrents = list(self.downloads_dir.glob("*.torrent"))
        initial_magnets = list(self.downloads_dir.glob("*.txt"))
        
        if initial_torrents:
            print(f"📁 发现 {len(initial_torrents)} 个种子文件:")
            for torrent in initial_torrents:
                print(f"   - {torrent.name}")
        
        if initial_magnets:
            print(f"🧲 发现 {len(initial_magnets)} 个磁力链接文件:")
            for magnet in initial_magnets:
                print(f"   - {magnet.name}")
        
        if initial_torrents or initial_magnets:
            choice = input("是否立即处理现有文件? (y/n): ").strip().lower()
            if choice == 'y':
                for torrent in initial_torrents:
                    self.start_download(torrent)
                    self.processed_files.add(torrent.name)
                
                self.check_magnet_links()
        
        # 开始监控
        self.monitor_downloads()

def main():
    """主函数"""
    print("=== 自动BT下载器 ===")
    
    # 获取脚本目录
    script_dir = Path(__file__).parent
    downloads_dir = script_dir / "downloads"
    completed_dir = script_dir / "completed"
    
    downloader = AutoBTDownloader(downloads_dir, completed_dir)
    
    print("\n📋 功能说明:")
    print("1. 自动监控 downloads 文件夹")
    print("2. 发现种子文件(.torrent)自动开始下载")
    print("3. 发现磁力链接文件(.txt)自动打开")
    print("4. 已处理的文件会移动到 processing 文件夹")
    print("5. 下载完成的文件请手动移动到 completed 文件夹")
    
    print("\n⚙️  支持的BT客户端:")
    print("- qBittorrent (推荐)")
    print("- uTorrent")
    print("- Transmission")
    
    print("\n🔧 使用建议:")
    print("1. 确保已安装BT客户端")
    print("2. 将BT客户端的默认下载目录设置为 completed 文件夹")
    print("3. 可以与 mikanani_scraper.py 同时使用")
    
    try:
        downloader.start_monitoring()
    except KeyboardInterrupt:
        print("\n👋 程序已退出")

if __name__ == "__main__":
    main()
