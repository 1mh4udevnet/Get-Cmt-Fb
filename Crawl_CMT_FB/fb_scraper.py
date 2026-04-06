import time
import os
import pandas as pd
from selenium.webdriver.common.by import By

class FBScraper:
    def __init__(self, driver):
        self.driver = driver
        self.data = []
        self.filename = "comments.csv"
        self.is_first_run = True 
        # Bộ nhớ đệm để chống "Bình luận ảo" trong vòng 3 giây
        self.recent_cache = [] 

    def navigate_to_live(self, url):
        print(f"Navigating to {url}...")
        self.driver.get(url)
        time.sleep(5)

    def is_ghost_comment(self, author, content):
        """Kiểm tra xem đây có phải là tin nhắn ảo (duplicate trong 3 giây) không."""
        current_time = time.time()
        # Chỉ giữ lại các tin nhắn trong 3 giây gần nhất trong cache
        self.recent_cache = [c for c in self.recent_cache if current_time - c['time'] < 3]
        
        for c in self.recent_cache:
            if c['author'] == author and c['content'] == content:
                return True
        
        # Nếu không trùng, thêm vào cache
        self.recent_cache.append({'author': author, 'content': content, 'time': current_time})
        return False

    def scrape_comments(self):
        try:
            elements = self.driver.find_elements(By.CSS_SELECTOR, "div[role='article']")
            
            if self.is_first_run:
                for el in elements:
                    self.driver.execute_script("arguments[0].dataset.scraped = 'true';", el)
                self.is_first_run = False
                print(f"--- Đã bỏ qua {len(elements)} bình luận cũ ---")
                return 0

            new_count = 0
            for element in elements:
                try:
                    is_scraped = self.driver.execute_script("return arguments[0].dataset.scraped == 'true';", element)
                    if is_scraped: continue

                    raw_text = element.text.strip()
                    # Đóng dấu ngay để không quét lại phần tử này
                    self.driver.execute_script("arguments[0].dataset.scraped = 'true';", element)

                    if not raw_text or len(raw_text) < 2: continue

                    lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                    if len(lines) < 2: continue
                    
                    author = lines[0]
                    content_lines = []
                    garbage_keywords = ["Thích", "Trả lời", "phút", "giờ", "giây", "Đang viết", "Xem bản dịch", "Xem câu trả lời"]
                    
                    for line in lines[1:]:
                        if not any(kw in line for kw in garbage_keywords):
                            content_lines.append(line)
                    
                    content = " ".join(content_lines).strip()
                    if not content and "." in raw_text: content = "."
                    if not content or content == "Đang viết...": continue

                    # --- CHỐNG BÌNH LUẬN ẢO (V18.2) ---
                    if self.is_ghost_comment(author, content):
                        continue

                    link_fb = ""
                    try:
                        link_el = element.find_element(By.CSS_SELECTOR, "a[role='link'], a.x1i10hfl")
                        link_fb = link_el.get_attribute("href")
                        if link_fb:
                            link_fb = link_fb.split("?")[0].strip()
                            if link_fb.startswith("/"): link_fb = "https://www.facebook.com" + link_fb
                    except: pass

                    timestamp = time.strftime("%H:%M:%S")
                    print(f"[{timestamp}] {author}: {content}")

                    self.data.append({
                        "STT": 0, 
                        "Thời gian": timestamp,
                        "Tên Facebook": author,
                        "Nội dung": content,
                        "Link Profile": link_fb
                    })
                    new_count += 1
                except: continue

            self.driver.execute_script("""
            let chat = document.querySelector('[role="feed"]') || document.querySelector('[scrollable="true"]');
            if (chat) { chat.scrollTop = chat.scrollHeight; }
            """)
            return new_count
        except: return 0

    def save_to_csv(self):
        if not self.data: return
        try:
            start_stt = 1
            if os.path.exists(self.filename):
                try:
                    old_df = pd.read_csv(self.filename)
                    if not old_df.empty: start_stt = old_df['STT'].max() + 1
                except: pass

            new_df = pd.DataFrame(self.data)
            new_df['STT'] = range(start_stt, start_stt + len(new_df))
            new_df = new_df[["STT", "Thời gian", "Tên Facebook", "Nội dung", "Link Profile"]]
            new_df.to_csv(self.filename, mode='a', header=not os.path.exists(self.filename), index=False, encoding="utf-8-sig")
            self.data = []
        except: pass

    def run(self, poll_interval=1):
        print("🚀 Scraper v18.2 Active... [Chống bình luận ảo]")
        try:
            while True:
                new_count = self.scrape_comments()
                if new_count > 0: self.save_to_csv()
                time.sleep(poll_interval)
        except KeyboardInterrupt: raise 