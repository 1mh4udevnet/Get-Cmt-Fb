import customtkinter as ctk
import threading
import queue
import time
from scraper import FBScraper
import os

# Cấu hình giao diện
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("FB Live Scraper - Ultimate Pro v2.1")
        self.geometry("1100x850")

        self.scraper = None
        self.scraping_thread = None
        self.message_queue = queue.Queue()
        
        # Lưu trữ lịch sử tất cả comment trong phiên này (Ẩn để phục vụ bộ lọc)
        self.all_comments_history = [] 

        self._load_ui()
        self._check_queue()

    def _load_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=3) 
        self.grid_rowconfigure(2, weight=1) 

        # 1. Header (Row 0)
        self.top_frame = ctk.CTkFrame(self, height=160)
        self.top_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.top_frame.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(self.top_frame, text="FACEBOOK LIVE SCRAPER", font=ctk.CTkFont(size=20, weight="bold"))
        self.title_label.grid(row=0, column=0, sticky="w", padx=20, pady=5)

        self.url_entry = ctk.CTkEntry(self.top_frame, placeholder_text="Dán link livestream tại đây...", height=35)
        self.url_entry.grid(row=1, column=0, columnspan=3, sticky="ew", padx=20, pady=5)

        self.options_frame = ctk.CTkFrame(self.top_frame, fg_color="transparent")
        self.options_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=0)
        
        self.headless_var = ctk.BooleanVar(value=False)
        self.headless_cb = ctk.CTkCheckBox(self.options_frame, text="Chạy nền", text_color="#e67e22", variable=self.headless_var)
        self.headless_cb.pack(side="left", padx=0)

        self.reload_var = ctk.BooleanVar(value=True)
        self.reload_cb = ctk.CTkCheckBox(self.options_frame, text="Auto-Reload", variable=self.reload_var)
        self.reload_cb.pack(side="left", padx=20)

        ctk.CTkLabel(self.options_frame, text="Mỗi (giây):", font=ctk.CTkFont(size=11)).pack(side="left")
        self.reload_entry = ctk.CTkEntry(self.options_frame, width=50, height=25)
        self.reload_entry.insert(0, "45")
        self.reload_entry.pack(side="left", padx=5)

        self.antiban_label = ctk.CTkLabel(self.options_frame, text="🛡️ ANTI-BAN: READY", text_color="#2ecc71", font=ctk.CTkFont(size=10, weight="bold"))
        self.antiban_label.pack(side="right", padx=10)

        self.start_btn = ctk.CTkButton(self.top_frame, text="BẮT ĐẦU", fg_color="#2ecc71", command=self._start_btn_clicked, width=100)
        self.start_btn.grid(row=2, column=1, sticky="e", padx=10)
        self.stop_btn = ctk.CTkButton(self.top_frame, text="DỪNG", fg_color="#e74c3c", command=self._stop_btn_clicked, state="disabled", width=100)
        self.stop_btn.grid(row=2, column=2, sticky="e", padx=20)

        # 2. Main Comment Display (Row 1)
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 5))
        self.main_container.grid_columnconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(1, weight=1)
        self.main_container.grid_rowconfigure(0, weight=1)

        # Cột TRÁI: Bộ lọc từ khóa v2.1
        self.left_panel = ctk.CTkFrame(self.main_container)
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.left_filter_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.left_filter_frame.pack(fill="x", padx=10, pady=5)
        
        self.keyword_entry = ctk.CTkEntry(self.left_filter_frame, placeholder_text="Lọc từ khóa (vd: mã1, chốt)...", height=28)
        self.keyword_entry.pack(side="left", expand=True, fill="x", padx=(0, 5))
        # Ràng buộc lọc tức thì khi đang gõ
        self.keyword_entry.bind("<KeyRelease>", lambda e: self._trigger_left_filter())
        self.keyword_entry.bind("<Return>", lambda e: self._trigger_left_filter())

        self.clear_left_btn = ctk.CTkButton(self.left_filter_frame, text="XÓA LOG", fg_color="#95a5a6", width=70, height=28, command=self._clear_logs)
        self.clear_left_btn.pack(side="right")
        
        ctk.CTkLabel(self.left_panel, text="BỘ LỌC TỪ KHÓA (GÕ ĐỂ LỌC NGAY)", font=ctk.CTkFont(weight="bold")).pack(pady=0)
        self.log_all = ctk.CTkTextbox(self.left_panel, font=ctk.CTkFont(family="Consolas", size=12))
        self.log_all.pack(expand=True, fill="both", padx=10, pady=10)
        self.log_all._textbox.tag_config("user_click", foreground="#3498db", underline=True)
        self.log_all._textbox.tag_bind("user_click", "<Button-1>", self._on_name_click)
        self.log_all._textbox.tag_bind("user_click", "<Enter>", lambda e: self.log_all._textbox.configure(cursor="hand2"))
        self.log_all._textbox.tag_bind("user_click", "<Leave>", lambda e: self.log_all._textbox.configure(cursor="xterm"))

        # Cột PHẢI
        self.right_panel = ctk.CTkFrame(self.main_container)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        self.right_filter_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.right_filter_frame.pack(fill="x", padx=10, pady=5)
        self.filter_entry = ctk.CTkEntry(self.right_filter_frame, placeholder_text="Tên khách...", height=28)
        self.filter_entry.pack(side="left", expand=True, fill="x", padx=(0, 5))
        self.filter_entry.bind("<Return>", lambda e: self._trigger_filter())
        self.filter_btn = ctk.CTkButton(self.right_filter_frame, text="LỌC", width=60, height=28, command=self._trigger_filter)
        self.filter_btn.pack(side="right")
        ctk.CTkLabel(self.right_panel, text="CHI TIẾT COMMENT KHÁCH HÀNG", font=ctk.CTkFont(weight="bold")).pack(pady=(0, 5))
        self.log_filter = ctk.CTkTextbox(self.right_panel, font=ctk.CTkFont(family="Consolas", size=12), text_color="#f1c40f")
        self.log_filter.pack(expand=True, fill="both", padx=10, pady=10)

        # 3. System Log
        self.system_panel = ctk.CTkFrame(self)
        self.system_panel.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        ctk.CTkLabel(self.system_panel, text="THÔNG BÁO HỆ THỐNG", font=ctk.CTkFont(size=10, weight="bold")).pack(anchor="w", padx=10)
        self.log_system = ctk.CTkTextbox(self.system_panel, height=80, font=ctk.CTkFont(family="Consolas", size=10), text_color="#95a5a6")
        self.log_system.pack(expand=True, fill="both", padx=10, pady=(0, 10))

    def _clear_logs(self):
        # Khi nhấn xóa log, chúng ta cũng cần xóa lịch sử ẩn để không bị hiện lại khi sửa filter
        self.all_comments_history = []
        self.log_all.delete("1.0", "end")
        self.log_filter.delete("1.0", "end")
        self._log_callback("Đã dọn dẹp lịch sử comment.", "info")

    def _trigger_left_filter(self):
        """Làm mới bảng log trái dựa trên từ khóa mới nhất"""
        kws_str = self.keyword_entry.get().strip().lower()
        self.log_all.delete("1.0", "end")
        
        kws = [k.strip() for k in kws_str.split(",") if k.strip()]
        
        for timestamp, message in self.all_comments_history:
            show = True
            if kws:
                msg_content = message.lower()
                show = any(kw in msg_content for kw in kws)
            
            if show:
                self._insert_into_left_log(timestamp, message)

    def _insert_into_left_log(self, timestamp, message):
        """Hàm phụ để chèn comment vào bảng trái với tag click-to-filter"""
        self.log_all.insert("end", f"{timestamp}")
        try:
            user_part = message.split(":")[0]
            other_part = ":" + ":".join(message.split(":")[1:]) + "\n"
            self.log_all.insert("end", user_part, "user_click")
            self.log_all.insert("end", other_part)
        except:
            self.log_all.insert("end", f"{message}\n")
        self.log_all.see("end")

    def _on_name_click(self, event):
        idx = self.log_all._textbox.index(f"@{event.x},{event.y}")
        tags = self.log_all._textbox.tag_names(idx)
        if "user_click" in tags:
            # Lấy vùng tag quanh vị trí click
            start, end = self.log_all._textbox.tag_prevrange("user_click", idx + " + 1 char")
            user_name = self.log_all._textbox.get(start, end).replace(":", "").strip()
            self.filter_entry.delete(0, "end")
            self.filter_entry.insert(0, user_name)
            self._trigger_filter()

    def _trigger_filter(self):
        name = self.filter_entry.get().strip().lower()
        self.log_filter.delete("1.0", "end")
        if not name: return
        for ts, msg in self.all_comments_history:
            try:
                user = msg.split(":")[0].lower()
                if name in user:
                    msg_only = ":".join(msg.split(":")[1:]).strip()
                    self.log_filter.insert("end", f"{ts}{msg_only}\n")
            except: continue
        self.log_filter.see("end")

    def _log_callback(self, message, type):
        self.message_queue.put((message, type))

    def _check_queue(self):
        try:
            while True:
                message, type = self.message_queue.get_nowait()
                self._update_logs(message, type)
                self.message_queue.task_done()
        except queue.Empty: pass
        self.after(100, self._check_queue)

    def _update_logs(self, message, type):
        timestamp = time.strftime("[%H:%M:%S] ")
        if type == "comment":
            # Luôn lưu vào lịch sử ẩn để có thể lọc lại
            self.all_comments_history.append((timestamp, message))
            
            # Kiểm tra xem có khớp bộ lọc hiện tại không trước khi hiện lên
            kws_str = self.keyword_entry.get().strip().lower()
            kws = [k.strip() for k in kws_str.split(",") if k.strip()]
            show = True
            if kws:
                msg_content = message.lower()
                show = any(kw in msg_content for kw in kws)
            
            if show:
                self._insert_into_left_log(timestamp, message)

            # Bảng PHẢI (Lọc tên khách)
            filter_name = self.filter_entry.get().strip().lower()
            if filter_name:
                try:
                    user = message.split(":")[0].lower()
                    if filter_name in user:
                        msg_only = ":".join(message.split(":")[1:]).strip()
                        self.log_filter.insert("end", f"{timestamp}{msg_only}\n")
                        self.log_filter.see("end")
                except: pass
        else:
            self.log_system.insert("end", f"{timestamp}>>> {message}\n")
            self.log_system.see("end")

    def _start_btn_clicked(self):
        url = self.url_entry.get()
        if not url: return
        reload_int = 0
        if self.reload_var.get():
            try: 
                reload_int = int(self.reload_entry.get())
                if reload_int < 3:
                    self._log_callback("CẢNH BÁO: Reload tối thiểu là 3s! Đã đưa về 3s.", "warning")
                    reload_int = 3
                    self.reload_entry.delete(0, "end")
                    self.reload_entry.insert(0, "3")
            except: reload_int = 45
        
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.url_entry.configure(state="disabled")
        
        self.scraper = FBScraper(log_callback=self._log_callback, headless=self.headless_var.get(), reload_interval=reload_int)
        self.scraping_thread = threading.Thread(target=self.scraper.start_scraping, args=(url,), daemon=True)
        self.scraping_thread.start()

    def _stop_btn_clicked(self):
        if self.scraper:
            self.scraper.stop()
            self.stop_btn.configure(state="disabled")
            self.start_btn.configure(state="normal")
            self.url_entry.configure(state="normal")

if __name__ == "__main__":
    app = App()
    app.mainloop()
