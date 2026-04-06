# FB Live Comment Crawler

Tool cào comment từ Facebook Live stream sử dụng Selenium và Chrome.

## Yêu cầu hệ thống
- Python 3.x
- Google Chrome browser

## Cài đặt
1. Mở terminal tại thư mục này.
2. Cài đặt các thư viện cần thiết:
   ```bash
   pip install -r requirements.txt
   ```

## Cách sử dụng
1. Chạy file `main.py`:
   ```bash
   python main.py
   ```
2. Nhập URL của video Facebook Live khi được yêu cầu.
3. Một cửa sổ Chrome sẽ mở ra. Nếu bạn chưa đăng nhập, hãy đăng nhập Facebook thủ công trong cửa sổ đó.
4. Sau khi đã vào trang livestream và sẵn sàng, quay lại terminal và nhấn **ENTER** để bắt đầu cào comment.
5. Comment sẽ được in ra màn hình và tự động lưu vào file `comments.csv` sau mỗi 10 comment mới.
6. Nhấn **Ctrl + C** trong terminal để dừng và lưu dữ liệu cuối cùng.

## Lưu ý quan trọng
- **Profile Chrome:** Tool này sử dụng thư mục `chrome_profile` trong dự án để lưu thông tin đăng nhập. Bạn chỉ cần đăng nhập một lần, lần sau tool sẽ tự nhận diện session.
- **Selector:** Facebook thay đổi giao diện thường xuyên. Nếu tool không cào được comment, có thể cần cập nhật lại CSS Selector trong file `fb_scraper.py`.
