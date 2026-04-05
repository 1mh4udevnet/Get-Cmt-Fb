import time
import hashlib
import os
import re
import random
from seleniumbase import Driver
from selenium.webdriver.common.by import By
from database import JsonStorage

class FBScraper:
    def __init__(self, profile_path="./fb_profile", log_callback=None, headless=False, reload_interval=0):
        self.db = JsonStorage()
        self.profile_path = os.path.abspath(profile_path)
        self.log_callback = log_callback
        self.stop_flag = False
        self.headless = headless
        self.driver = None
        self.reload_interval = reload_interval # Giây, 0 là tắt
        self.last_reload_time = time.time()

    def _log(self, message, type="info"):
        if self.log_callback:
            self.log_callback(message, type)
        else:
            print(f"[{type.upper()}] {message}")

    def _init_driver(self):
        self._log(f"Đang kích hoạt ANTI-BAN Pro (Vui lòng chờ giây lát)...", "status")
        
        try:
            # Chỉ giữ lại cấu hình tối thiểu để tránh lỗi phiên bản
            driver = Driver(
                uc=True,
                user_data_dir=self.profile_path,
                headless=self.headless
            )
            
            self._log("Trình duyệt đã sẵn sàng.", "status")
            return driver
        except Exception as e:
            self._log(f"Lỗi khởi tạo: {e}", "error")
            raise e

    def generate_id(self, user, text):
        """Tạo ID duy nhất từ tên và nội dung để chống trùng khi Reload"""
        raw = f"{user}-{text}"
        return hashlib.md5(raw.encode('utf-8')).hexdigest()

    def extract_phone(self, text):
        phones = re.findall(r'(0[3|5|7|8|9][0-9]{8})\b', text)
        return phones

    def is_live(self):
        try:
            indicators = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'TRỰC TIẾP') or contains(text(), 'LIVE')]")
            return len(indicators) > 0
        except:
            return False

    def random_behavior(self):
        try:
            chance = random.random()
            if chance < 0.3:
                scroll_amt = random.randint(100, 300)
                self.driver.execute_script(f"window.scrollBy(0, {scroll_amt});")
                time.sleep(1)
                self.driver.execute_script(f"window.scrollBy(0, -{scroll_amt});")
        except:
            pass

    def _activate_live_chat(self):
        """Tự động Click vào khung Live để kích hoạt chế độ Chat mượt mà nhất"""
        try:
            selectors = [
                "//div[@aria-label='Video']",
                "//div[contains(@class, 'x1n2onr6')]", 
                "//h1",
                "//div[@role='main']"
            ]
            for sel in selectors:
                elems = self.driver.find_elements(By.XPATH, sel)
                if elems:
                    elems[0].click()
                    self._log("⚡ Đã kích hoạt Live Chat thành công.", "status")
                    return True
        except:
            pass
        return False

    def _fetch_history(self):
        """Tự động chuyển sang chế độ 'Tất cả bình luận' và cuộn ngược để tải lịch sử"""
        try:
            # 1. Tìm và Click vào Dropdown lọc comment (thường là "Phù hợp nhất")
            dropdown_selectors = [
                "//div[contains(@class, 'x1n2onr6')]//span[contains(text(), 'phù hợp')]",
                "//div[contains(@aria-label, 'lọc')]",
                "//span[contains(text(), 'Relevant')]"
            ]
            for sel in dropdown_selectors:
                elems = self.driver.find_elements(By.XPATH, sel)
                if elems:
                    elems[0].click()
                    time.sleep(1)
                    # 2. Chọn "Tất cả bình luận" (All comments)
                    option_selectors = [
                        "//span[contains(text(), 'Tất cả')]",
                        "//span[contains(text(), 'All comments')]",
                        "//div[@role='menuitem']//span[contains(text(), 'Tất cả')]"
                    ]
                    for o_sel in option_selectors:
                        o_elems = self.driver.find_elements(By.XPATH, o_sel)
                        if o_elems:
                            o_elems[0].click()
                            self._log("⚡ Đã chuyển sang chế độ 'Tất cả bình luận'.", "status")
                            break
                    break
            
            # 3. Cuộn ngược một đoạn để kích hoạt FB nạp thêm cmt cũ
            self.driver.execute_script("window.scrollBy(0, -500);")
            time.sleep(1)
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        except:
            pass

    def auto_scroll(self):
        """Tự động cuộn khung comment xuống dưới cùng để FB tải dữ liệu mới"""
        try:
            js_scroll = """
            var chat_containers = document.querySelectorAll('div[role="log"], div[aria-label*="Cuộc trò chuyện"], div[aria-label*="Bình luận"]');
            chat_containers.forEach(function(el) {
                if (el.scrollHeight > el.clientHeight) {
                    el.scrollTop = el.scrollHeight;
                }
            });
            window.scrollBy(0, 300);
            """
            self.driver.execute_script(js_scroll)
        except:
            pass

    def start_scraping(self, url):
        try:
            self.driver = self._init_driver()
            self._log(f"Đang mở Live: {url}", "info")
            self.current_url = url
            self.driver.get(url)
            
            video_id = url.split('/')[-1].split('?')[0]
            
            # Kích hoạt thông minh & Lấy lịch sử
            self._log("Đang dò tìm khung Live để kích hoạt...", "warning")
            for _ in range(10):
                if self._activate_live_chat():
                    self._fetch_history() # Thực hiện lấy lịch sử ngay sau khi kích hoạt
                    break
                time.sleep(1)
            
            self.last_reload_time = time.time()

            self.page_scanned = False
            while not self.stop_flag:
                try:
                    # 1. Tự động cuộn khung comment
                    self.auto_scroll()
                    
                    if not self.is_live():
                        self._log("Không tìm thấy trạng thái LIVE (Đang tiếp tục quét...)", "warning")

                    # 2. Tìm và quét comment
                    comments = self.driver.find_elements(By.XPATH, "//div[@role='article']")
                    if comments:
                        # Quét xuôi theo thứ tự thời gian (Thứ tự đúng từ trên xuống)
                        for comment in comments:
                            if self.stop_flag: break
                            try:
                                # 1. Tìm tên (Xpath ổn định cho FB 2025/2026)
                                user_elem = comment.find_elements(By.XPATH, ".//span[contains(@class, 'x1lliihq')] | .//strong")
                                if not user_elem: continue
                                user_name = user_elem[0].text
                                
                                # 2. Tìm nội dung (Bắt cả thẻ div và span cho comment cực ngắn) 
                                content_elems = comment.find_elements(By.XPATH, ".//div[@dir='auto'] | .//span[@dir='auto']")
                                comment_text = ""
                                for elem in content_elems:
                                    text = elem.text.strip()
                                    if not text: continue
                                    
                                    # Nếu comment là số đơn thuần (mã hàng 1, 2, 3), lấy ngay
                                    if text.isdigit() and text != user_name:
                                        comment_text = text
                                        break
                                    
                                    # Lọc rác nhưng không chặn số
                                    is_garbage = any(x in text for x in ["Thích", "Trả lời", " phút", " giờ", " h"])
                                    if text != user_name and not is_garbage:
                                        comment_text = text
                                        break
                                
                                if not comment_text: continue
                                c_id = self.generate_id(user_name, comment_text)
                                timestamp = str(int(time.time())) 
                                saved = self.db.save_comment(c_id, user_name, comment_text, timestamp, "", video_id)
                                if saved:
                                    self._log(f"{user_name}: {comment_text}", "comment")
                                    
                            except:
                                continue
                            
                        self.page_scanned = True # Đánh dấu đã quét xong ít nhất 1 lần

                    # 3. KIỂM TRA RELOAD (Chỉ làm sau khi đã quét xong 1 lượt)
                    if self.reload_interval > 0 and self.page_scanned:
                        if (time.time() - self.last_reload_time > self.reload_interval):
                            self._log(f"--- ĐANG MỞ LẠI LINK ({self.reload_interval}s) ---", "warning")
                            self.driver.get(self.current_url) 
                            time.sleep(1.5) 
                            self._activate_live_chat()
                            self.last_reload_time = time.time()
                            self.page_scanned = False
                            continue

                    # Tốc độ quét SIÊU TỐC: ~1.5 giây/lần
                    time.sleep(random.uniform(1.2, 1.8))
                    
                except Exception as e:
                    self._log(f"Lỗi vòng lặp: {e}", "error")
                    time.sleep(5)
        except Exception as startup_error:
            self._log(f"Lỗi khởi động: {startup_error}", "error")
        finally:
            self._log("Phiên làm việc kết thúc.", "status")

    def stop(self):
        self.stop_flag = True

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
