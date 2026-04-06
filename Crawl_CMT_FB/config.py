import os
import undetected_chromedriver as uc

def get_chrome_driver():
    options = uc.ChromeOptions()

    user_data_dir = os.path.abspath(os.path.join(os.getcwd(), 'chrome_profile'))
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir)

    options.add_argument(f"--user-data-dir={user_data_dir}")
    options.add_argument("--disable-notifications")
    options.add_argument("--start-maximized")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-first-run")

    try:
        driver = uc.Chrome(options=options, version_main=146)
    except:
        driver = uc.Chrome(options=options)

    return driver