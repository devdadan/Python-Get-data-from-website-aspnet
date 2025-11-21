import requests
from bs4 import BeautifulSoup
import pymysql
import time
import imgkit
from datetime import datetime
import os
from PIL import Image
import socket
# ======================================================
#  KONFIGURASI
# ======================================================
DB_HOST = "192.168.190.100"
DB_USER = "root"
DB_PASS = "15032012"
DB_NAME = "db_scrap"
DB_CONFIG = {
    "user": "root",
    "password": "15032012",
    "host": "192.168.190.100",
    "database": "db_scrap",
    "port": 3306
}

# ============================
# CONFIGURASI BOT
# ============================
BOT_TOKEN = "6679164847:AAH3-Rl-imKvdpB5MYDE186FGFOF3weOGp8"
CHAT_ID = "-1002457947652"
TOPICS = 626

# ========== KONFIGURASI URL ============ 
URL_POSRT = "http://172.24.16.161:8910/posrt.aspx"
URL_POSRT_INV = "http://172.24.16.161:8910/posrt_inventory.aspx"
URL_LOGIN = "http://172.24.16.161:8910/Login.aspx"

# ========== HEADER UNTUK REQUEST ===========
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Upgrade-Insecure-Requests": "1",
}
HEADERS_LOGIN = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Encoding": "gzip, deflate",
    "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
    "Cache-Control": "max-age=0",
    "Connection": "keep-alive",
    "Content-Type": "application/x-www-form-urlencoded",
    "Host": "172.24.16.161:8910",
    "Origin": "http://172.24.16.161:8910",
    "Referer": "http://172.24.16.161:8910/Login.aspx?ReturnUrl=%2fDefault.aspx",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
}


# ======================================================
#  KONEKSI DATABASE
# ======================================================
conn = pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASS, database=DB_NAME, charset="utf8mb4")
cur = conn.cursor()

def get_hidden_value(soup, name):
    tag = soup.find("input", {"name": name})
    return tag["value"] if tag else ""

POSRT_TYPE = ["MTRAN","MSTRAN","STOCKOL"]
rows_total = 0
saved_png_files = []
CUTOFF = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def getCookie():
    session = requests.Session()
    res = session.get(URL_LOGIN,headers=HEADERS_LOGIN)
    soup = BeautifulSoup(res.text, "html.parser")
    viewstate = soup.find("input", {"name": "__VIEWSTATE"})["value"]
    viewstategen = soup.find("input", {"name": "__VIEWSTATEGENERATOR"})["value"]
    eventvalidation = soup.find("input", {"name": "__EVENTVALIDATION"})["value"]

    payload = {
        "__EVENTTARGET":"",
        "__EVENTARGUMENT":"",
        "__VIEWSTATE": viewstate,
        "__VIEWSTATEGENERATOR": viewstategen,
        "__SCROLLPOSITIONX": "0",
        "__SCROLLPOSITIONY": "0",
        "__EVENTVALIDATION": eventvalidation,
        "Login1$UserName": "edp_reg_02",
        "Login1$Password": "123",
        "Login1$LoginButton": "Log In"
    }
    res = session.post(URL_LOGIN, headers=HEADERS, data=payload)
    aspxauth = session.cookies.get(".ASPXAUTH")
    return aspxauth
def save_png_with_timestamp(html_file, tables):
    now = datetime.now()
    folder_name = "REPORT"
    CUTOFF_CLEAN = CUTOFF.replace("-", "").replace(":", "").replace(" ", "_")
    filename = now.strftime(f"{tables}_{CUTOFF_CLEAN}.png")
    full_path = os.path.join(folder_name, filename)

    os.makedirs(folder_name, exist_ok=True)

    options = {
        'enable-local-file-access': None,
        'quiet': '',
        'width': '900',        # perkecil “lebar viewport”
        'quality': '60',       # kompresi internal wkhtmltoimage
        'disable-smart-width': None
    }

    try:
        imgkit.from_file(html_file, full_path, options=options)
    except Exception as e:
        print("⚠️ wkhtmltoimage error diabaikan.")

    # Tunggu file benar2 selesai dibuat
    time.sleep(0.7)

    # Pastikan file benar-benar ada
    if not os.path.exists(full_path):
        trace_log(f"ERROR: File PNG tidak ditemukan di : {full_path}")
        print("[ERROR] : File PNG tidak ditemukan:" ,full_path)
        return None

    # --- Compress ulang dengan Pillow ---
    try:
        # Buka file
        img = Image.open(full_path)

        # Convert ke RGB jika PNG mode tidak mendukung optimize
        if img.mode != "RGB":
            img = img.convert("RGB")

        # Simpan ulang (overwrite)
        temp_path = full_path + ".tmp"
        img.save(temp_path, optimize=True)

        # Replace file asli
        os.replace(temp_path, full_path)

        print("[INFO] PNG berhasil di-compress:", full_path)
        trace_log(f"[INFO] PNG berhasil di-compress: {full_path}")
    except Exception as e:
        print("⚠️ Compress gagal:", e)

    saved_png_files.append(full_path)
    return full_path

def create_image_grid_auto(image_paths, output_file="GRID_RESULT.png", padding=10, bg_color=(255,255,255)):

    if not image_paths:
        trace_log("Create GRID : Tidak ada file gambar")
        print("❌ Tidak ada file gambar.")
        return None

    # Load semua gambar
    images = [Image.open(img) for img in image_paths]

    # Set kolom = jumlah gambar
    cols = len(images)
    rows = 1

    # Samakan lebar agar grid rapi
    max_width = max(img.width for img in images)
    uniform_imgs = []
    for img in images:
        if img.width != max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height))
        uniform_imgs.append(img)

    # Tinggi baris = gambar tertinggi
    row_height = max(img.height for img in uniform_imgs)

    # Hitung ukuran canvas
    grid_width = cols * max_width + (cols + 1) * padding
    grid_height = row_height + 2 * padding

    # Buat canvas
    grid_img = Image.new("RGB", (grid_width, grid_height), bg_color)

    # Tempel satu per satu
    x_offset = padding
    for img in uniform_imgs:
        grid_img.paste(img, (x_offset, padding))
        x_offset += max_width + padding

    # Simpan
    grid_img.save(output_file)
    print("✅ Grid tersimpan:", output_file)
    trace_log(f"Create GRID : Tersimpan di :  {output_file}")
    return output_file

def send_report_text_and_image(bot_token, chat_id, thread_id=None):
    
    QUERY = f"""
        SELECT 
            KODEGUDANG,
            SUM(CASE WHEN NAMATABLE = 'MTRAN' THEN 1 ELSE 0 END) AS MTRAN,
            SUM(CASE WHEN NAMATABLE = 'MSTRAN' THEN 1 ELSE 0 END) AS MSTRAN,
            SUM(CASE WHEN NAMATABLE = 'STOCKOL' THEN 1 ELSE 0 END) AS STOCKOL,
            COUNT(*) AS TOTAL
        FROM posrt
        WHERE CUT_OFF = '{CUTOFF}'
        GROUP BY KODEGUDANG
        ORDER BY KODEGUDANG;
    """

    cur.execute(QUERY)
    rows = cur.fetchall()

    QUERY2 = f"""
            SELECT 
            namatable,
            GROUP_CONCAT(
                CONCAT(TOKO, ' DIFF : ', DIFFMINUTE)
                ORDER BY DIFFMINUTE DESC 
                SEPARATOR '\n'
            ) AS top3
        FROM (
            SELECT 
                namatable,
                TOKO,
                DIFFMINUTE,
                @rn := IF(@prev = namatable, @rn + 1, 1) AS rn,
                @prev := namatable
            FROM posrt
            CROSS JOIN (SELECT @prev := '', @rn := 0) AS vars
            WHERE cut_off = '{CUTOFF}'
            ORDER BY namatable, DIFFMINUTE DESC
        ) AS ranked
        WHERE rn <= 3
        GROUP BY namatable;

        """
    cur.execute(QUERY2)
    rows2 = cur.fetchall()

    if not rows:
        trace_log("Data kosong untuk QUERY 1")
        print("Data kosong")
        return
    
    grid_file = create_image_grid_auto(saved_png_files)

    url_img = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
    with open(grid_file, "rb") as img:
        data = {"chat_id": chat_id}
        if thread_id:
            data["message_thread_id"] = thread_id
        requests.post(url_img, data=data, files={"photo": img})

    tabel_rapi = format_table(rows)
    table_rapi2 = format_diff_table(rows2)
    url_msg = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    data_msg = {
        "chat_id": chat_id,
        "parse_mode": "Markdown"
    }
    if thread_id:
        data_msg["message_thread_id"] = thread_id

    teks_header = (
        f"{tabel_rapi}\n"
        f"{table_rapi2}\n"
        f"📊 *Reminder pantau web posrt❗*\n"
        f"⏱️ Cut Off: {CUTOFF}\n"
        f"🔗 Dashboard: http://192.168.190.64:8080/rnd/posrealtime\n\n"
        
    )

    data_msg["text"] = teks_header
    requests.post(url_msg, data=data_msg)
    trace_log("Laporan dan image grid berhasil dikirim.")
    print("✔️ Laporan dan image grid berhasil dikirim.")

def format_table(rows):
    # Tentukan lebar kolom otomatis dari data tuple
    col1 = max(len("KODE"), max(len(str(r[0])) for r in rows))
    col2 = max(len("MTRAN"), max(len(str(r[1])) for r in rows))
    col3 = max(len("MSTRAN"), max(len(str(r[2])) for r in rows))
    col4 = max(len("STOCKOL"), max(len(str(r[3])) for r in rows))
    col5 = max(len("TOTAL"), max(len(str(r[4])) for r in rows))

    # header
    header = (
        f"{'KODE'.ljust(col1)}  "
        f"{'MTRAN'.rjust(col2)}  "
        f"{'MSTRAN'.rjust(col3)}  "
        f"{'STOCKOL'.rjust(col4)}  "
        f"{'TOTAL'.rjust(col5)}"
    )

    # isi baris
    lines = [header]
    lines.append("-" * len(header))

    for r in rows:
        line = (
            f"{str(r[0]).ljust(col1)}  "
            f"{str(r[1]).rjust(col2)}  "
            f"{str(r[2]).rjust(col3)}  "
            f"{str(r[3]).rjust(col4)}  "
            f"{str(r[4]).rjust(col5)}"
        )
        lines.append(line)
    return "```\n" + "\n".join(lines) + "\n```"

def format_diff_table(rows2):
    lines = []
    lines.append("---------------------------------")
    lines.append("DIFFMINUTE TERTINGGI")
    lines.append("---------------------------------")

    # rows2 bentuknya: [(namatable, top3_str), ...]
    for nama, top3 in rows2:
        lines.append(f"{nama} :")
        if top3:
            for item in top3.split("\n"):
                lines.append(f"  - {item}")
        else:
            lines.append("  (Tidak ada data)")
        lines.append("")  # spasi antar section

    return "```" + "\n".join(lines) + "```"

def trace_log(log_msg: str):
    try:
        cur = conn.cursor()

        appname = os.path.basename(__file__)
        ip = socket.gethostbyname(socket.gethostname())

        sql = """
            INSERT INTO tracelog (appname, log, addtime, addid)
            VALUES (%s, %s, NOW(), %s)
        """

        cur.execute(sql, (appname, log_msg, ip))

    except Exception as e:
        print("❌ Gagal menyimpan tracelog:", e)


ASPXAUTH_COOKIE = getCookie()

# ==================================
# SCRAPING DATA UTAMA
# ==================================
for types in POSRT_TYPE:
    print(f"🔍 Ambil data {types}...")
    idtable = ""
    if types == "STOCKOL" :
        URL_POSRT = "http://172.24.16.161:8910/posrt_inventory.aspx"
        idtable = "ContentPlaceHolder2_GridView35"
    else:
        URL_POSRT = "http://172.24.16.161:8910/posrt.aspx"
        idtable = "GridView35" 
    session = requests.Session()
    session.cookies.set(".ASPXAUTH",ASPXAUTH_COOKIE, domain="172.24.16.161")
    res = session.get(URL_POSRT, headers=HEADERS)
    
    soup = BeautifulSoup(res.text, "html.parser")

    def gv(name):
        tag = soup.find("input", {"name": name})
        return tag["value"] if tag else ""
    if types != "STOCKOL":
        payload = {
            "__EVENTTARGET": "ctl00$ContentPlaceHolder1$DDCabang1",
            "__EVENTARGUMENT": "",
            "__LASTFOCUS": "",
            "__VIEWSTATE": gv("__VIEWSTATE"),
            "__VIEWSTATEGENERATOR": gv("__VIEWSTATEGENERATOR"),
            "__SCROLLPOSITIONX": "0",
            "__SCROLLPOSITIONY": "0",
            "__EVENTVALIDATION": gv("__EVENTVALIDATION"),
            "ctl00$ContentPlaceHolder1$DDStatus": "NOK",
            "ctl00$ContentPlaceHolder1$DDLaporan": types,
            "ctl00$ContentPlaceHolder1$DDCabang1": "G001','G027','G080','G105','G137','G009','G218','G049','G116','G219','G259','G257",
            "ctl00$ContentPlaceHolder1$DDToko1": "SEMUA",
        }
    else:
        payload = {
            "__EVENTTARGET": "ctl00$ContentPlaceHolder1$DDCabang1",
            "__EVENTARGUMENT": "",
            "__LASTFOCUS": "",
            "__VIEWSTATE": gv("__VIEWSTATE"),
            "__VIEWSTATEGENERATOR": gv("__VIEWSTATEGENERATOR"),
            "__SCROLLPOSITIONX": "0",
            "__SCROLLPOSITIONY": "0",
            "__EVENTVALIDATION": gv("__EVENTVALIDATION"),
            "ctl00$ContentPlaceHolder1$DDStatus": "NOK",
            "ctl00$ContentPlaceHolder1$DDCabang1": "G001','G027','G080','G105','G137','G009','G218','G049','G116','G219','G259','G257",
            "ctl00$ContentPlaceHolder1$DDToko1": "SEMUA",
        }
    res2 = session.post(URL_POSRT, headers=HEADERS, data=payload)   
    soup2 = BeautifulSoup(res2.text, "html.parser")

    viewstate = get_hidden_value(soup2, "__VIEWSTATE")
    gen = get_hidden_value(soup2, "__VIEWSTATEGENERATOR")
    valid = get_hidden_value(soup2, "__EVENTVALIDATION")

    if types !="STOCKOL":
        payload = {
            "__EVENTTARGET": "",
            "__EVENTARGUMENT": "",
            "__LASTFOCUS": "",
            "__VIEWSTATE": viewstate,
            "__VIEWSTATEGENERATOR": gen,
            "__SCROLLPOSITIONX": "0",
            "__SCROLLPOSITIONY": "0",
            "__EVENTVALIDATION": valid,
            "ctl00$ContentPlaceHolder1$DDStatus": "NOK",
            "ctl00$ContentPlaceHolder1$DDLaporan": types,
        "ctl00$ContentPlaceHolder1$DDCabang1": "G001','G027','G080','G105','G137','G009','G218','G049','G116','G219','G259','G257",
            "ctl00$ContentPlaceHolder1$DDToko1": "SEMUA",
            "ctl00$ContentPlaceHolder1$Display": "Tampilkan"
        }
    else:
        payload = {
            "__EVENTTARGET": "",
            "__EVENTARGUMENT": "",
            "__LASTFOCUS": "",
            "__VIEWSTATE": viewstate,
            "__VIEWSTATEGENERATOR": gen,
            "__SCROLLPOSITIONX": "0",
            "__SCROLLPOSITIONY": "0",
            "__EVENTVALIDATION": valid,
            "ctl00$ContentPlaceHolder1$DDStatus": "NOK",
        "ctl00$ContentPlaceHolder1$DDCabang1": "G001','G027','G080','G105','G137','G009','G218','G049','G116','G219','G259','G257",
            "ctl00$ContentPlaceHolder1$DDToko1": "SEMUA",
            "ctl00$ContentPlaceHolder1$Display": "Tampilkan"
        }

    res3 = session.post(URL_POSRT, headers=HEADERS, data=payload)
    time.sleep(10)
    soup3 = BeautifulSoup(res3.text, "html.parser")
    html_content = res3.text
    table = soup3.find("table", {"id": idtable})

    if not table:
        trace_log(f"Gagal mendapatkan table untuk {types}")
        print(f"⚠️ Gagal mendapatkan tabel untuk {types}")
        continue

    rows = table.find_all("tr")[1:]
    for row in rows:
        cols = [td.text.strip() for td in row.find_all("td")]
        if not cols:
            continue
        cur.execute(f"""
            INSERT INTO posrt
            (toko, kodegudang, namatable, trxdate, serverdate, diffminute, status, cut_off)
            VALUES (%s,%s,%s,%s,%s,%s,%s,'{CUTOFF}')
        """, cols[:7])
        rows_total += 1

    conn.commit()
    print(f"✅ {len(rows)} baris tersimpan dari {types}")
    print(f"Generate Image from HTML")
    trace_log(f"Sukses simpan {len(rows)} rows dari {types}")
    time.sleep(1)
    options = {
        'enable-local-file-access': None
    }
    with open("posrt.html", "w", encoding="utf-8") as f:
        f.write(html_content)
    save_png_with_timestamp("posrt.html",types)

send_report_text_and_image(BOT_TOKEN,CHAT_ID,TOPICS)
print(f"🎯 SELESAI — Total {rows_total} baris tersimpan ke database.\n")

print("\n🎯 Semua proses selesai.")
conn.close()

