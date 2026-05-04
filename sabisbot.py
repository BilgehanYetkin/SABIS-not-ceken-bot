import time
import json
import os
import getpass
import requests
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box

console = Console()

# ==========================================
# MODÜL 1: YAPILANDIRMA VE SABİTLER
# ==========================================
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
SABIS_USERNAME = os.getenv("SABIS_USERNAME", "")
SABIS_PASSWORD = os.getenv("SABIS_PASSWORD", "")

# SABİS URL'leri
SABIS_BASE_URL = "https://obs.sabis.sakarya.edu.tr"
SABIS_DERS_URL = SABIS_BASE_URL + "/Ders"

DATA_FILE = "onceki_notlar.json"
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "1800"))  # varsayılan 30 dakika


# ==========================================
# MODÜL 2: TELEGRAM BİLDİRİM SİSTEMİ
# ==========================================
def test_telegram_connection():
    """Telegram bot token'ının geçerli olup olmadığını test eder."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False, "Token veya Chat ID boş"
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getMe"
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get("ok"):
            bot_name = data["result"].get("first_name", "Bilinmeyen")
            return True, bot_name
        else:
            return False, data.get("description", "Geçersiz token")
    except Exception as e:
        return False, str(e)


def send_telegram_message(message, parse_mode="HTML"):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": parse_mode
    }
    try:
        response = requests.post(url, data=payload, timeout=10)
        response.raise_for_status()
        return True
    except Exception as e:
        console.print(f"  [dim red]Telegram hatası: {e}[/]")
        return False


def build_grades_summary(grades):
    """Notları güzel formatlanmış Telegram HTML mesajına çevirir."""
    lines = []
    lines.append("📊 <b>SABİS Not Özeti</b>")
    lines.append(f"🕐 {time.strftime('%d.%m.%Y %H:%M')}")
    lines.append("")
    
    for i, (ders_key, notlar) in enumerate(grades.items(), 1):
        ders_kodu = notlar.get('Ders Kodu', '')
        ders_adi = notlar.get('Ders Adı', ders_key)
        sinavlar = notlar.get('Sınavlar', [])
        
        lines.append(f"📘 <b>{ders_kodu} {ders_adi}</b>")
        for sinav in sinavlar:
            not_val = sinav.get('Not', '') or '–'
            tip = sinav.get('Tip', '')
            oran = sinav.get('Oran', '')
            lines.append(f"    %{oran} {tip}: <code>{not_val}</code>")
        lines.append("")
    
    lines.append(f"📚 Toplam: <b>{len(grades)}</b> ders")
    return "\n".join(lines)


def send_update_notification(ders_key, sinav_tip, eski, yeni, oran):
    """Tek bir not değişikliği için güzel bildirim gönderir."""
    msg = (
        f"🔔 <b>Not Güncellendi!</b>\n"
        f"\n"
        f"📚 <b>{ders_key}</b>\n"
        f"📝 %{oran} {sinav_tip}: <code>{eski or '–'}</code> → <code>{yeni}</code>\n"
        f"\n"
        f"🕐 {time.strftime('%d.%m.%Y %H:%M')}"
    )
    return send_telegram_message(msg)


# ==========================================
# MODÜL 3: SELENIUM TARAYICI YÖNETİMİ
# ==========================================
def create_driver(headless=True):
    """Edge tarayıcı oluşturur."""
    edge_options = Options()
    if headless:
        edge_options.add_argument("--headless=new")
    edge_options.add_argument("--no-sandbox")
    edge_options.add_argument("--disable-dev-shm-usage")
    edge_options.add_argument("--disable-gpu")
    edge_options.add_argument("--window-size=1920,1080")
    edge_options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    edge_options.add_argument("--ignore-certificate-errors")

    driver = webdriver.Edge(options=edge_options)
    driver.implicitly_wait(10)
    return driver


# ==========================================
# MODÜL 4: SABİS GİRİŞ VE VERİ ÇEKME
# ==========================================
def sabis_login(driver, username, password):
    """SABİS'e Selenium ile giriş yapar."""
    driver.get(SABIS_DERS_URL)
    time.sleep(3)
    current_url = driver.current_url

    if "login" in current_url.lower() or "account" in current_url.lower():
        pass  # Login sayfasına yönlendirildi, devam et
    elif "obs.sabis" in current_url and "/Ders" in current_url:
        return True  # Zaten giriş yapılmış
    
    try:
        wait = WebDriverWait(driver, 15)

        username_input = wait.until(
            EC.presence_of_element_located((By.ID, "Username"))
        )
        username_input.clear()
        username_input.send_keys(username)

        password_input = driver.find_element(By.ID, "Password")
        password_input.clear()
        password_input.send_keys(password)

        # Giriş butonunu bul    
        login_button = None
        button_selectors = [
            (By.CSS_SELECTOR, "button[type='submit']"),
            (By.CSS_SELECTOR, "input[type='submit']"),
            (By.XPATH, "//button[contains(text(),'Giriş')]"),
            (By.XPATH, "//button[contains(text(),'Login')]"),
            (By.CSS_SELECTOR, ".btn-primary"),
        ]
        for selector_type, selector_value in button_selectors:
            try:
                login_button = driver.find_element(selector_type, selector_value)
                if login_button:
                    break
            except Exception:
                continue

        if not login_button:
            console.print("  [red]✗[/] Giriş butonu bulunamadı!")
            with open("debug_login_sayfasi.html", "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            return False

        login_button.click()

        wait.until(
            lambda d: "obs.sabis" in d.current_url or "login" not in d.current_url.lower()
        )
        time.sleep(3)

        final_url = driver.current_url

        if "login" in final_url.lower():
            page_text = driver.page_source.lower()
            if any(k in page_text for k in ["hatalı", "yanlış", "invalid", "error"]):
                console.print("  [red]✗[/] Giriş başarısız! Kullanıcı adı veya şifre yanlış.")
                return False

        return True

    except Exception as e:
        console.print(f"  [red]✗[/] Giriş hatası: {e}")
        with open("debug_login_hata.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        return False


def navigate_to_ders(driver):
    """Giriş yaptıktan sonra /Ders sayfasına gider."""
    if "/Ders" in driver.current_url:
        return True

    driver.get(SABIS_DERS_URL)
    time.sleep(3)

    if "login" in driver.current_url.lower():
        console.print("  [red]✗[/] Oturum süresi dolmuş.")
        return False
    return True


def parse_grades_from_page(driver):
    """
    /Ders sayfasındaki not verilerini parse eder.
    SABİS yapısı: Her ders bir card-body içinde.
    card-body'de önce ders bilgisi (kod + ad + grup), sonra tablo var.
    Tablo sütunları: Oran | Çalışma Tipi | Not
    """
    page_source = driver.page_source

    with open("debug_ders_sayfasi.html", "w", encoding="utf-8") as f:
        f.write(page_source)

    from bs4 import BeautifulSoup
    import re
    soup = BeautifulSoup(page_source, 'html.parser')
    current_grades = {}

    # SABİS'te her ders bir card-body içinde
    cards = soup.find_all('div', class_='card-body')

    for card in cards:
        table = card.find('table')
        if not table:
            continue

        # Ders bilgisini al (tablonun üstündeki metin)
        full_text = card.get_text(strip=True)
        table_text = table.get_text(strip=True)
        ders_info = full_text.replace(table_text, '').strip()

        if not ders_info:
            continue

        # Ders kodu ve adını ayır
        # Format: "FIZ112FİZİK II1. Öğretim B Grubu"
        # Ders kodu: baştaki harf+rakam kombinasyonu
        match = re.match(r'^([A-ZİÜÖÇŞĞa-zıüöçşğ]{2,4}\d{2,4})(.*)', ders_info)
        if match:
            ders_kodu = match.group(1)
            kalan = match.group(2).strip()
            # Ders adı: grup bilgisinden önceki kısım
            grup_match = re.search(r'(\d+\.\s*Öğretim.*)', kalan)
            if grup_match:
                ders_adi = kalan[:grup_match.start()].strip()
                grup = grup_match.group(1).strip()
            else:
                ders_adi = kalan
                grup = ""
        else:
            ders_kodu = ""
            ders_adi = ders_info
            grup = ""

        # Tablodaki sınav bilgilerini al
        sinavlar = []
        rows = table.find_all('tr')
        for row in rows[1:]:  # İlk satır başlık (Oran, Çalışma Tipi, Not)
            cells = row.find_all('td')
            if len(cells) >= 3:
                oran = cells[0].get_text(strip=True)
                tip = cells[1].get_text(strip=True)
                not_degeri = cells[2].get_text(strip=True)
                sinavlar.append({
                    "Oran": oran,
                    "Tip": tip,
                    "Not": not_degeri
                })

        key = f"{ders_kodu} - {ders_adi}" if ders_kodu else ders_adi
        current_grades[key] = {
            "Ders Kodu": ders_kodu,
            "Ders Adı": ders_adi,
            "Grup": grup,
            "Sınavlar": sinavlar
        }

    if not current_grades:
        console.print("  [yellow]![/] Ders verisi bulunamadı.")
        console.print("  [dim]→ 'debug_ders_sayfasi.html' dosyasını kontrol edin.[/]")

    return current_grades if current_grades else None


def fetch_current_grades(username, password):
    """Ana fonksiyon: SABİS'e giriş yap ve /Ders sayfasından notları çek."""
    driver = None
    try:
        with Progress(
            SpinnerColumn("dots"),
            TextColumn("[bold cyan]{task.description}"),
            console=console,
            transient=True
        ) as progress:
            # Tarayıcı başlat
            task = progress.add_task("Edge tarayıcı başlatılıyor...", total=None)
            driver = create_driver(headless=True)
            
            # Giriş yap
            progress.update(task, description="SABİS'e giriş yapılıyor...")
            if not sabis_login(driver, username, password):
                return None

            # /Ders sayfasına git
            progress.update(task, description="/Ders sayfasına gidiliyor...")
            if not navigate_to_ders(driver):
                return None

            # Verileri çek
            progress.update(task, description="Not verileri çekiliyor...")
            grades = parse_grades_from_page(driver)

        return grades

    except Exception as e:
        console.print(f"  [red]✗ Hata:[/] {e}")
        if driver:
            with open("debug_hata_sayfasi.html", "w", encoding="utf-8") as f:
                f.write(driver.page_source)
        return None

    finally:
        if driver:
            driver.quit()


# ==========================================
# MODÜL 5: VERİ KAYIT SİSTEMİ
# ==========================================
def load_previous_grades():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    return {}


def save_current_grades(grades):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(grades, file, ensure_ascii=False, indent=4)


# ==========================================
# MODÜL 6: DEĞİŞİKLİK TESPİT SİSTEMİ
# ==========================================
def check_for_updates(previous, current):
    updates_found = False
    for ders_key, notlar in current.items():
        if ders_key not in previous:
            # Yeni ders eklendi
            msg_lines = [f"🆕 <b>Yeni Ders:</b> {ders_key}"]
            for s in notlar.get('Sınavlar', []):
                not_val = s.get('Not', '') or '–'
                msg_lines.append(f"  %{s['Oran']} {s['Tip']}: <code>{not_val}</code>")
            if send_telegram_message("\n".join(msg_lines)):
                console.print(f"  [green]📨 Telegram: {ders_key} eklendi[/]")
            updates_found = True
        else:
            # Mevcut derste not değişikliği var mı?
            eski_sinavlar = previous[ders_key].get('Sınavlar', [])
            yeni_sinavlar = notlar.get('Sınavlar', [])
            
            for j, yeni_s in enumerate(yeni_sinavlar):
                eski_not = ""
                if j < len(eski_sinavlar):
                    eski_not = eski_sinavlar[j].get('Not', '')
                yeni_not = yeni_s.get('Not', '')
                
                if eski_not != yeni_not and yeni_not != '':
                    if send_update_notification(
                        ders_key, yeni_s['Tip'], eski_not, yeni_not, yeni_s['Oran']
                    ):
                        console.print(
                            f"  [green]📨 Telegram: {ders_key} - "
                            f"%{yeni_s['Oran']} {yeni_s['Tip']} güncellendi[/]"
                        )
                    updates_found = True
    return updates_found


def colorize_not(val):
    """Nota göre renk kodu döndürür."""
    if not val or val == '–':
        return "[dim]–[/]"
    try:
        num = float(val.replace(',', '.'))
        if num >= 70:
            return f"[bold green]{val}[/]"
        elif num >= 50:
            return f"[bold yellow]{val}[/]"
        else:
            return f"[bold red]{val}[/]"
    except ValueError:
        return f"[cyan]{val}[/]"


def display_grades(grades):
    """Notları güzel tablolar halinde gösterir. Her ders ayrı bir panel."""
    console.print()
    
    for i, (ders_key, notlar) in enumerate(grades.items(), 1):
        ders_kodu = notlar.get('Ders Kodu', '')
        ders_adi = notlar.get('Ders Adı', ders_key)
        grup = notlar.get('Grup', '')
        sinavlar = notlar.get('Sınavlar', [])
        
        # Her ders için küçük bir tablo
        table = Table(
            box=box.SIMPLE_HEAVY,
            header_style="bold white on dark_blue",
            border_style="bright_blue",
            padding=(0, 1),
            show_edge=False
        )
        table.add_column("Oran", justify="center", width=6)
        table.add_column("Çalışma Tipi", min_width=15)
        table.add_column("Not", justify="center", width=8)
        
        for sinav in sinavlar:
            oran = sinav.get('Oran', '')
            tip = sinav.get('Tip', '')
            not_val = sinav.get('Not', '') or '–'
            table.add_row(
                f"%{oran}",
                tip,
                colorize_not(not_val)
            )
        
        # Başlık
        title_text = f"[bold bright_cyan]{ders_kodu}[/] [bold white]{ders_adi}[/]"
        if grup:
            title_text += f" [dim]({grup})[/]"
        
        console.print(Panel(
            table,
            title=title_text,
            title_align="left",
            border_style="bright_blue",
            box=box.ROUNDED,
            padding=(0, 1)
        ))
    
    console.print()


# ==========================================
# MODÜL 7: ANA PROGRAM
# ==========================================
def main():
    # Başlık
    title = Text()
    title.append("SABİS ", style="bold bright_cyan")
    title.append("Not Kontrol Botu", style="bold white")
    
    subtitle = Text()
    subtitle.append("Sakarya Üniversitesi • ", style="dim")
    subtitle.append("/Ders", style="bold bright_yellow")
    subtitle.append(" sayfası takip ediliyor", style="dim")
    
    console.print()
    console.print(Panel(
        Text.assemble(title, "\n", subtitle),
        border_style="bright_cyan",
        box=box.DOUBLE,
        padding=(1, 3)
    ))

    # Telegram kontrolü
    console.print()
    tg_ok, tg_info = test_telegram_connection()
    if tg_ok:
        console.print(f"  [green]✓[/] Telegram bağlantısı başarılı [dim](Bot: {tg_info})[/]")
    else:
        console.print(f"  [red]✗[/] Telegram bağlantı hatası: [dim]{tg_info}[/]")
        console.print("  [yellow]![/] Token'ınızı kontrol edin. Bildirimler devre dışı.")
        console.print()
        console.print("  [dim]Token almak için:[/]")
        console.print("  [dim]1. Telegram'da @BotFather'a gidin[/]")
        console.print("  [dim]2. /newbot yazın ve adımları takip edin[/]")
        console.print("  [dim]3. Aldığınız token'ı koda yapıştırın[/]")

    # Kullanıcı bilgileri (.env'den veya konsoldan)
    console.print()
    username = SABIS_USERNAME
    password = SABIS_PASSWORD
    
    if username and password:
        console.print(f"  [green]✓[/] SABİS kimlik bilgileri .env'den yüklendi [dim]({username})[/]")
    else:
        if not username:
            username = console.input("  [bright_cyan]📋 Öğrenci Numarası:[/] ")
        if not password:
            password = getpass.getpass("  🔑 Şifre: ")

    console.print()
    console.print(f"  [dim]⏱  Kontrol aralığı: Her {CHECK_INTERVAL // 60} dakika[/]")
    console.print(f"  [dim]⛔ Durdurmak için: Ctrl+C[/]")

    while True:
        console.print()
        console.rule(
            f"[bold bright_cyan]🔍 Kontrol — {time.strftime('%H:%M:%S')}[/]",
            style="bright_blue"
        )

        current_grades = fetch_current_grades(username, password)

        if current_grades:
            console.print(f"  [green]✓[/] [bold]{len(current_grades)}[/] ders bulundu")
            display_grades(current_grades)

            previous_grades = load_previous_grades()
            if not previous_grades:
                save_current_grades(current_grades)
                console.print("  [dim]💾 İlk çalıştırma — notlar kaydedildi.[/]")
                # İlk çalıştırmada Telegram'a özet gönder
                summary = build_grades_summary(current_grades)
                if send_telegram_message(summary):
                    console.print("  [green]📨 Telegram'a not özeti gönderildi![/]")
            else:
                if check_for_updates(previous_grades, current_grades):
                    save_current_grades(current_grades)
                    console.print("  [bold green]🔔 Yeni not değişiklikleri tespit edildi![/]")
                    # Güncel özeti de gönder
                    summary = build_grades_summary(current_grades)
                    send_telegram_message(summary)
                else:
                    console.print("  [dim]— Değişiklik yok.[/]")
        else:
            console.print("  [red]✗[/] Veri çekilemedi.")
            console.print("  [dim]→ debug_ders_sayfasi.html dosyasını kontrol edin.[/]")

        next_time = time.strftime('%H:%M', time.localtime(time.time() + CHECK_INTERVAL))
        console.print(f"\n  [dim]Sonraki kontrol: {next_time}[/]")
        
        try:
            time.sleep(CHECK_INTERVAL)
        except KeyboardInterrupt:
            console.print("\n")
            console.print(Panel(
                "[bold]Bot durduruldu. Hoşça kalın! 👋[/]",
                border_style="bright_yellow",
                box=box.ROUNDED
            ))
            break


if __name__ == "__main__":
    main()