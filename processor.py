import pandas as pd
from database import JsonStorage
import os
import re

def filter_phones(text):
    return ", ".join(re.findall(r'(0[3|5|7|8|9][0-9]{8})\b', text))

def export_to_excel(db_path="temp_comments.json", output_file="fb_comments.xlsx"):
    db = JsonStorage(db_path)
    comments = db.get_all()
    
    if not comments:
        print("[!] Không có dữ liệu để xuất!")
        return

    # Chuyển đổi sang DataFrame của Pandas
    df = pd.DataFrame(comments)
    
    # Đổi tên cột cho đẹp
    df.columns = ['ID', 'Tên khách hàng', 'Nội dung', 'Thời gian quét', 'Avatar', 'Video ID']
    
    # Thêm cột số điện thoại trích xuất được
    df['Số điện thoại'] = df['Nội dung'].apply(filter_phones)
    
    # Sắp xếp theo số điện thoại (đưa các comment có sđt lên đầu hoặc ngược lại)
    df = df.sort_values(by='Số điện thoại', ascending=False)
    
    if os.path.exists(output_file):
        os.remove(output_file)
        
    df.to_excel(output_file, index=False)
    print(f"[*] Đã xuất thành công: {len(comments)} comment ra file '{output_file}'")

if __name__ == "__main__":
    export_to_excel()
