import sys
import time
from config import get_chrome_driver
from fb_scraper import FBScraper
from rich.console import Console

console = Console()

def main():
    driver = None
    try:
        console.print("[bold cyan]Khoi tao FB Comment Crawler (ULTIMATE - V18.2)...[/bold cyan]")
        driver = get_chrome_driver()
        scraper = FBScraper(driver)

        url = console.input("[bold yellow]Nhap link Facebook Live: [/bold yellow]")
        if not url.strip():
            console.print("[red]Link khong hop le![/red]")
            return

        scraper.navigate_to_live(url)
        scraper.run()

    except KeyboardInterrupt:
        console.print("\n[bold green]✅ Đã dừng bộ cào và lưu dữ liệu thành công![/bold green]")
    except Exception as e:
        console.print(f"\n[bold red]Lỗi hệ thống: {e}[/bold red]")
    finally:
        if driver:
            console.print("[dim]Đang đóng trình duyệt...[/dim]")
            try:
                driver.quit()
            except:
                pass
        sys.exit(0)

if __name__ == "__main__":
    main()