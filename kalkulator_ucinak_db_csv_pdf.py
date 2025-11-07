#!/usr/bin/env python3
# kalkulator_ucinka_db_csv_pdf.py
# Autor: Mirnes 
# Opis: Kalkulator učinka sa SQLite bazom, CSV listom radnika i PDF mesečnim izveštajem

import sqlite3
import csv
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import os

DB_NAME = "zarade.db"
CSV_FILE = "radnici.csv"

# ==============================
# 🔹 KREIRANJE BAZE
# ==============================
def kreiraj_bazu():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS radnici (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ime TEXT UNIQUE NOT NULL
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS ucinci (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            radnik_id INTEGER,
            model TEXT,
            komada INTEGER,
            cena REAL,
            prihod_firme REAL,
            zarada_radnika REAL,
            datum TEXT,
            FOREIGN KEY (radnik_id) REFERENCES radnici (id)
        )
    ''')

    conn.commit()
    conn.close()

# ==============================
# 🔹 UČITAVANJE RADNIKA IZ CSV
# ==============================
def ucitaj_radnike_iz_csv():
    if not os.path.exists(CSV_FILE):
        print(f"⚠️ CSV fajl '{CSV_FILE}' ne postoji! Kreiram prazan primer...")
        with open(CSV_FILE, "w", newline="") as f:
            f.write("ime\n")
        return

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    with open(CSV_FILE, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for red in reader:
            ime = red["ime"].strip()
            if ime:
                try:
                    c.execute("INSERT OR IGNORE INTO radnici (ime) VALUES (?)", (ime,))
                except sqlite3.Error as e:
                    print("❌ Greška pri unosu u bazu:", e)

    conn.commit()
    conn.close()

# ==============================
# 🔹 UNOS UČINKA RADNIKA
# ==============================
def unesi_ucinak():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, ime FROM radnici ORDER BY ime")
    radnici = c.fetchall()
    conn.close()

    if not radnici:
        print("⚠️ Nema radnika u bazi. Dodaj ih u 'radnici.csv' i ponovo pokreni program.")
        return

    print("\n=== LISTA RADNIKA ===")
    for i, (rid, ime) in enumerate(radnici, start=1):
        print(f"{i}. {ime}")

    try:
        izbor = int(input("Izaberi radnika po broju: "))
        if izbor < 1 or izbor > len(radnici):
            print("❌ Pogrešan izbor.")
            return
    except ValueError:
        print("❌ Moraš uneti broj.")
        return

    radnik_id, ime = radnici[izbor - 1]
    procenat_radnika = 0.20
    modeli = []

    while True:
        print("\n--- Unos modela ---")
        model = input("Naziv modela (ili ENTER za kraj): ").strip()
        if model == "":
            break
        try:
            broj_komada = int(input(f"Unesi broj komada za {model}: "))
            cena_po_komadu = float(input(f"Unesi cenu po komadu (€): "))
        except ValueError:
            print("❌ Pogrešan unos. Pokušaj ponovo.")
            continue

        prihod_firme = broj_komada * cena_po_komadu
        zarada_radnika = prihod_firme * procenat_radnika
        modeli.append((model, broj_komada, cena_po_komadu, prihod_firme, zarada_radnika))

        sacuvaj_ucinak(radnik_id, model, broj_komada, cena_po_komadu, prihod_firme, zarada_radnika)

    if not modeli:
        print("⚠️ Nije unet nijedan model.")
        return

    ukupno_prihod = sum(m[3] for m in modeli)
    ukupno_zarada = sum(m[4] for m in modeli)

    print(f"\n=== OBRACUN ZA RADNIKA: {ime.upper()} ===")
    for m in modeli:
        print(f"{m[0]}: {m[1]} kom × {m[2]:.2f} € = {m[3]:.2f} € → Radnik: {m[4]:.2f} €")

    print("---------------------------------")
    print(f"Ukupna zarada radnika: {ukupno_zarada:.2f} €")
    print(f"Ukupan prihod firme:  {ukupno_prihod:.2f} €")
    print("---------------------------------\n")

def sacuvaj_ucinak(radnik_id, model, komada, cena, prihod, zarada):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    datum = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''
        INSERT INTO ucinci (radnik_id, model, komada, cena, prihod_firme, zarada_radnika, datum)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (radnik_id, model, komada, cena, prihod, zarada, datum))
    conn.commit()
    conn.close()

# ==============================
# 🔹 MESEČNI IZVEŠTAJ + PDF
# ==============================
def mesecni_izvestaj():
    print("\n=== MESEČNI IZVEŠTAJ ===")
    godina = input("Unesi godinu (npr. 2025): ").strip()
    mesec = input("Unesi mesec (01-12): ").strip()

    if not (godina.isdigit() and mesec.isdigit()):
        print("❌ Pogrešan unos.")
        return

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        SELECT r.ime, SUM(u.komada), SUM(u.prihod_firme), SUM(u.zarada_radnika)
        FROM ucinci u
        JOIN radnici r ON u.radnik_id = r.id
        WHERE strftime('%Y', u.datum) = ? AND strftime('%m', u.datum) = ?
        GROUP BY r.ime
    ''', (godina, mesec))
    redovi = c.fetchall()
    conn.close()

    if not redovi:
        print("⚠️ Nema podataka za taj mesec.")
        return

    ukupni_prihod = sum(r[2] for r in redovi)
    ukupne_zarade = sum(r[3] for r in redovi)
    zarada_firme = ukupni_prihod - ukupne_zarade

    # ✅ Generisanje PDF izveštaja
    generisi_pdf(godina, mesec, redovi, ukupni_prihod, ukupne_zarade, zarada_firme)
    print(f"📄 PDF izveštaj generisan: izvestaj_{godina}_{mesec}.pdf")

def generisi_pdf(godina, mesec, podaci, prihod, zarade, firma):
    fajl = f"izvestaj_{godina}_{mesec}.pdf"
    doc = SimpleDocTemplate(fajl, pagesize=A4)
    elementi = []
    stilovi = getSampleStyleSheet()

    naslov = Paragraph(f"Mesečni izveštaj - {mesec}/{godina}", stilovi["Title"])
    elementi.append(naslov)
    elementi.append(Spacer(1, 20))

    tabela_data = [["Radnik", "Komada", "Prihod (€)", "Zarada radnika (€)"]]
    for r in podaci:
        ime, komada, prihod_r, zarada_r = r
        tabela_data.append([ime, int(komada), f"{prihod_r:.2f}", f"{zarada_r:.2f}"])

    tabela = Table(tabela_data, hAlign="LEFT")
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.gray),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))
    elementi.append(tabela)
    elementi.append(Spacer(1, 20))

    rezime = Paragraph(
        f"<b>Ukupan prihod firme:</b> {prihod:.2f} €<br/>"
        f"<b>Ukupno isplaćeno radnicima:</b> {zarade:.2f} €<br/>"
        f"<b>Čista zarada firme:</b> {firma:.2f} €",
        stilovi["Normal"]
    )
    elementi.append(rezime)
    doc.build(elementi)

# ==============================
# 🔹 GLAVNI PROGRAM
# ==============================
def main():
    kreiraj_bazu()
    ucitaj_radnike_iz_csv()

    while True:
        print("\n=== GLAVNI MENI ===")
        print("1. Novi učinak radnika")
        print("2. Mesečni izveštaj (PDF)")
        print("3. Izlaz")
        izbor = input("Izaberi opciju (1-3): ")

        if izbor == "1":
            unesi_ucinak()
        elif izbor == "2":
            mesecni_izvestaj()
        elif izbor == "3":
            print("Zatvaram program... 👋")
            break
        else:
            print("❌ Pogrešan unos. Pokušaj ponovo.")

if __name__ == "__main__":
    main()
