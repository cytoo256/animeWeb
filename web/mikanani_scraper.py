#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mikanani动漫BT种子爬虫
功能：搜索动漫并获取BT种子下载链接
"""

import requests
import re
import os
import time
from urllib.parse import urljoin, quote
from bs4 import BeautifulSoup
import json

class MikananiScraper:
    def __init__(self):
        self.base_url = (os.environ.get("MIKANANI_BASE_URL") or "").rstrip("/")
        if not self.base_url:
            raise RuntimeError("MIKANANI_BASE_URL is required")
        self.search_url = f"{self.base_url}/Home/Search"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Referer': f'{self.base_url}/',
        })
        
    def search_anime(self, keyword):
        """搜索动漫"""
        try:
            print(f"正在搜索: {keyword}")
            
            # 使用正确的搜索URL格式
            results = []
            try:
                search_url = f"{self.base_url}/Home/Search?searchstr={quote(keyword)}"
                response = self.session.get(search_url, timeout=10)
                response.raise_for_status()
                results = self._parse_search_results(response.text)
                if results:
                    print("搜索成功")
                    return results
            except Exception as e:
                print(f"搜索失败: {e}")
                return []
            
            return results
            
        except Exception as e:
            print(f"搜索过程中出错: {e}")
            return []
    
    def _parse_search_results(self, html_content):
        """解析搜索结果"""
        soup = BeautifulSoup(html_content, 'html.parser')
        results = []
        
        # 尝试多种选择器
        selectors = [
            'tr.js-search-results-row',
            'div.js-search-results-row',
            'tr.search-result',
            'div.search-result',
            'table tbody tr',
            '.anime-item',
            '.result-item'
        ]
        
        for selector in selectors:
            anime_items = soup.select(selector)
            if anime_items:
                print(f"使用选择器找到结果: {selector}")
                break
        else:
            anime_items = []
        
        for item in anime_items:
            try:
                # 获取动漫名称和链接
                title_elem = item.find('a', class_='title-link') or item.find('a')
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    link = urljoin(self.base_url, title_elem.get('href'))
                    
                    # 获取其他信息
                    info_elem = item.find('td', class_='episode') or item.find('span', class_='episode')
                    episode_info = info_elem.get_text(strip=True) if info_elem else ""
                    
                    # 获取发布时间
                    time_elem = item.find('td', class_='date') or item.find('span', class_='date')
                    publish_time = time_elem.get_text(strip=True) if time_elem else ""
                    
                    # 获取字幕组信息
                    group_elem = item.find('td', class_='subgroup') or item.find('span', class_='subgroup')
                    subgroup = group_elem.get_text(strip=True) if group_elem else ""
                    
                    results.append({
                        'title': title,
                        'link': link,
                        'episode': episode_info,
                        'publish_time': publish_time,
                        'subgroup': subgroup
                    })
                    
            except Exception as e:
                print(f"解析单个结果时出错: {e}")
                continue
        
        return results
    
    def get_torrent_links(self, anime_url):
        """获取动漫详情页的BT种子链接"""
        try:
            print(f"正在获取种子链接: {anime_url}")
            
            response = self.session.get(anime_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            torrent_links = []
            
            # 查找种子下载链接
            torrent_elems = soup.find_all('a', href=re.compile(r'\.torrent$'))
            
            for elem in torrent_elems:
                torrent_url = urljoin(self.base_url, elem.get('href'))
                torrent_name = elem.get_text(strip=True) or f"种子_{len(torrent_links)+1}"
                
                torrent_links.append({
                    'name': torrent_name,
                    'url': torrent_url
                })
            
            # 如果没有找到直接的种子链接，尝试查找磁力链接
            if not torrent_links:
                magnet_links = soup.find_all('a', href=re.compile(r'magnet:\?'))
                for elem in magnet_links:
                    magnet_url = elem.get('href')
                    magnet_name = elem.get_text(strip=True) or f"磁力链接_{len(torrent_links)+1}"
                    
                    torrent_links.append({
                        'name': magnet_name,
                        'url': magnet_url,
                        'type': 'magnet'
                    })
            
            return torrent_links
            
        except requests.RequestException as e:
            print(f"获取种子链接失败: {e}")
            return []
        except Exception as e:
            print(f"解析种子链接时出错: {e}")
            return []
    
    def download_torrent(self, torrent_url, save_path, filename=None):
        """下载种子文件"""
        try:
            print(f"正在下载: {torrent_url}")
            
            response = self.session.get(torrent_url, timeout=30, stream=True)
            response.raise_for_status()
            
            if not filename:
                # 从URL中提取文件名
                filename = torrent_url.split('/')[-1]
                if not filename.endswith('.torrent') and not filename.startswith('magnet:'):
                    filename += '.torrent'
            
            # 确保种子文件有正确的扩展名
            if not torrent_url.startswith('magnet:') and not filename.endswith('.torrent'):
                filename += '.torrent'
            
            # 生成唯一文件名
            if not torrent_url.startswith('magnet:'):
                # 添加时间戳和随机数确保文件名唯一
                import random
                timestamp = int(time.time())
                random_num = random.randint(1000, 9999)
                
                # 分离文件名和扩展名
                name_part = filename[:-8] if filename.endswith('.torrent') else filename
                filename = f"{name_part}_{timestamp}_{random_num}.torrent"
            
            # 确保保存目录存在
            os.makedirs(save_path, exist_ok=True)
            
            file_path = os.path.join(save_path, filename)
            
            # 如果是磁力链接，保存为文本文件
            if torrent_url.startswith('magnet:'):
                # 为磁力链接也生成唯一文件名
                import random
                timestamp = int(time.time())
                random_num = random.randint(1000, 9999)
                
                # 使用更简洁的磁力链接文件名
                magnet_filename = f"magnet_{timestamp}_{random_num}.txt"
                file_path = os.path.join(save_path, magnet_filename)
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"磁力链接: {torrent_url}\n")
                    f.write(f"保存时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                print(f"磁力链接已保存到: {file_path}")
            else:
                # 下载种子文件
                with open(file_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                print(f"种子文件已下载到: {file_path}")
            
            return file_path
            
        except requests.RequestException as e:
            print(f"下载失败: {e}")
            return None
        except Exception as e:
            print(f"下载过程中出错: {e}")
            return None
    
    def debug_mode(self):
        """调试模式，查看网站结构"""
        print("\n=== 调试模式 ===")
        print("正在分析网站结构...")
        
        try:
            # 获取首页
            response = self.session.get(self.base_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            print(f"网站标题: {soup.title.string if soup.title else '无标题'}")
            
            # 查找搜索表单
            forms = soup.find_all('form')
            print(f"\n找到 {len(forms)} 个表单:")
            for i, form in enumerate(forms, 1):
                action = form.get('action', '无action')
                method = form.get('method', 'GET')
                print(f"  表单{i}: action='{action}', method='{method}'")
                
                # 查找输入框
                inputs = form.find_all(['input', 'select', 'textarea'])
                for inp in inputs:
                    name = inp.get('name', '无name')
                    inp_type = inp.get('type', inp.name)
                    placeholder = inp.get('placeholder', '')
                    print(f"    输入框: name='{name}', type='{inp_type}', placeholder='{placeholder}'")
            
            # 查找可能的搜索相关元素
            search_elements = soup.find_all(attrs={'class': re.compile(r'search', re.I)})
            print(f"\n找到 {len(search_elements)} 个包含'search'的元素:")
            for elem in search_elements[:5]:  # 只显示前5个
                tag = elem.name
                classes = elem.get('class', [])
                print(f"  {tag}: class='{classes}'")
            
            # 查找链接
            links = soup.find_all('a', href=True)
            search_links = [link for link in links if 'search' in link.get('href', '').lower()]
            print(f"\n找到 {len(search_links)} 个搜索相关链接:")
            for link in search_links[:5]:  # 只显示前5个
                href = link.get('href')
                text = link.get_text(strip=True)[:50]
                print(f"  链接: href='{href}', text='{text}'")
            
        except Exception as e:
            print(f"调试模式出错: {e}")
        
        input("\n按回车键继续...")
    
    def interactive_search(self):
        """交互式搜索和下载"""
        print("=== Mikanani动漫BT种子爬虫 ===")
        print("输入动漫名称进行搜索，输入 'quit' 退出程序")
        print("输入 'debug' 进入调试模式查看网站结构")
        
        while True:
            keyword = input("\n请输入动漫名称: ").strip()
            
            if keyword.lower() == 'quit':
                print("再见！")
                break
            
            if not keyword:
                print("请输入有效的动漫名称")
                continue
            
            if keyword.lower() == 'debug':
                self.debug_mode()
                continue
            
            # 搜索动漫
            results = self.search_anime(keyword)
            
            if not results:
                print("未找到相关动漫，请尝试其他关键词")
                continue
            
            print(f"\n找到 {len(results)} 个结果:")
            for i, result in enumerate(results, 1):
                print(f"{i}. {result['title']}")
                if result['episode']:
                    print(f"   集数: {result['episode']}")
                if result['subgroup']:
                    print(f"   字幕组: {result['subgroup']}")
                if result['publish_time']:
                    print(f"   发布时间: {result['publish_time']}")
                print()
            
            # 选择动漫
            while True:
                try:
                    choice = input("请选择动漫序号 (输入0返回搜索): ").strip()
                    
                    if choice == '0':
                        break
                    
                    choice_idx = int(choice) - 1
                    if 0 <= choice_idx < len(results):
                        selected_anime = results[choice_idx]
                        print(f"\n已选择: {selected_anime['title']}")
                        
                        # 获取种子链接
                        torrent_links = self.get_torrent_links(selected_anime['link'])
                        
                        if not torrent_links:
                            print("未找到种子链接")
                            break
                        
                        print(f"\n找到 {len(torrent_links)} 个种子:")
                        for i, link in enumerate(torrent_links, 1):
                            link_type = "磁力链接" if link.get('type') == 'magnet' else "种子文件"
                            print(f"{i}. {link['name']} ({link_type})")
                        
                        # 选择种子
                        while True:
                            try:
                                torrent_choice = input("请选择种子序号 (输入0返回): ").strip()
                                
                                if torrent_choice == '0':
                                    break
                                
                                torrent_idx = int(torrent_choice) - 1
                                if 0 <= torrent_idx < len(torrent_links):
                                    selected_torrent = torrent_links[torrent_idx]
                                    
                                    # 询问下载位置
                                    script_dir = os.path.dirname(os.path.abspath(__file__))
                                    default_dir = os.path.join(script_dir, "downloads")
                                    save_dir = input(f"请输入保存目录 (默认: {default_dir}): ").strip()
                                    if not save_dir:
                                        save_dir = default_dir
                                    
                                    # 下载种子
                                    downloaded_file = self.download_torrent(
                                        selected_torrent['url'], 
                                        save_dir,
                                        selected_torrent['name']
                                    )
                                    
                                    if downloaded_file:
                                        print(f"下载完成: {downloaded_file}")
                                    
                                    break
                                else:
                                    print("无效的序号")
                                    
                            except ValueError:
                                print("请输入有效的数字")
                        
                        break
                    else:
                        print("无效的序号")
                        
                except ValueError:
                    print("请输入有效的数字")

def main():
    """主函数"""
    scraper = MikananiScraper()
    
    # 检查网络连接
    try:
        response = scraper.session.get(scraper.base_url, timeout=5)
        print("网络连接正常")
    except requests.RequestException as e:
        print(f"网络连接失败: {e}")
        print("请检查网络连接或网站是否可访问")
        return
    
    # 启动交互式搜索
    scraper.interactive_search()

if __name__ == "__main__":
    main()
