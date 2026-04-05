import json
import os
import re

class JsonStorage:
    def __init__(self, file_path="temp_comments.json"):
        self.file_path = file_path
        self.comments = []
        self._load()

    def _load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    self.comments = json.load(f)
            except:
                self.comments = []

    def save_comment(self, comment_id, user_name, text, timestamp, avatar_url, video_id):
        # Kiểm tra trùng lặp trong list
        if any(c['id'] == comment_id for c in self.comments):
            return False
        
        new_comment = {
            "id": comment_id,
            "user_name": user_name,
            "comment_text": text,
            "timestamp": timestamp,
            "avatar_url": avatar_url,
            "video_id": video_id
        }
        self.comments.append(new_comment)
        
        # Ghi đè vào file JSON
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.comments, f, ensure_ascii=False, indent=4)
        return True

    def clear(self):
        if os.path.exists(self.file_path):
            os.remove(self.file_path)
        self.comments = []
        print(f"[*] Đã xóa dữ liệu tạm thời tại {self.file_path}")

    def get_all(self):
        return self.comments
