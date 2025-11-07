import streamlit as st
import sqlite3
from datetime import datetime

# ---- LOGIN ZAŠTITA ----
# Korisnici i lozinke
users = {
    "mirnes": "1234",
    "direktor": "firma2025"
}

# Provera da li je korisnik već prijavljen
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
    st.session_state["username"] = ""

# Ako nije prijavljen, prikaži login formu
if not st.session_state["logged_in"]:
    st.sidebar.title("🔐 Prijava")
    username = st.sidebar.text_input("Korisničko ime")
    password = st.sidebar.text_input("Lozinka", type="password")

    if username in users and users[username] == password:
        st.session_state["logged_in"] = True
        st.session_state["username"] = username
        st.sidebar.success(f"✅ Dobrodošao, {username}!")
        st.rerun()
    elif username or password:
        st.sidebar.error("❌ Pogrešno korisničko ime ili lozinka.")
        st.stop()
    else:
        st.stop()
else:
    # Ako je prijavljen, prikaži status i dugme za odjavu
    st.sidebar.success(f"👋 Prijavljen kao: {st.session_state['username']}")
    if st.sidebar.button("🚪 Odjavi se"):
        st.session_state.clear()
        st.rerun()


DB_PATH = "zarade.db"
PROCENAT_RADNIKA = 0.20

# --- Baza ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS radnici (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ime TEXT NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS ucinci (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        radnik_id INTEGER,
        model TEXT,
        komada INTEGER,
        cena REAL,
        zarada_radnika REAL,
        prihod_firme REAL,
        datum TEXT,
        FOREIGN KEY(radnik_id) REFERENCES radnici(id)
    )''')
    conn.commit()
    conn.close()

def dodaj_radnika(ime):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO radnici (ime) VALUES (?)", (ime,))
    conn.commit()
    conn.close()

def ucitaj_radnike():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM radnici")
    radnici = c.fetchall()
    conn.close()
    return radnici

def dodaj_ucinak(radnik_id, model, komada, cena):
    zarada_radnika = komada * cena * PROCENAT_RADNIKA
    prihod_firme = komada * cena
    datum = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO ucinci 
                 (radnik_id, model, komada, cena, zarada_radnika, prihod_firme, datum)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
              (radnik_id, model, komada, cena, zarada_radnika, prihod_firme, datum))
    conn.commit()
    conn.close()

def ucitaj_ucinak_po_radniku(radnik_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT model, komada, cena, zarada_radnika, prihod_firme, datum FROM ucinci WHERE radnik_id=?", (radnik_id,))
    podaci = c.fetchall()
    conn.close()
    return podaci

# --- Streamlit UI ---
st.set_page_config(page_title="Kalkulator učinka", layout="centered")
st.title("📊 Kalkulator učinka radnika")

init_db()

st.sidebar.header("Opcije")

stranica = st.sidebar.radio("Izaberi prikaz:", ["Dodaj radnika", "Unos učinka", "Pregled zarade"])

if stranica == "Dodaj radnika":
    st.subheader("➕ Dodaj novog radnika")
    ime = st.text_input("Ime radnika:")
    if st.button("Sačuvaj"):
        if ime.strip():
            dodaj_radnika(ime.strip())
            st.success(f"Radnik '{ime}' dodat uspešno!")
        else:
            st.warning("Unesi ime radnika.")

elif stranica == "Unos učinka":
    st.subheader("🧮 Unos učinka radnika")
    radnici = ucitaj_radnike()
    if not radnici:
        st.warning("Nema radnika u bazi. Dodaj nekog prvo.")
    else:
        imena = [r[1] for r in radnici]
        izbor = st.selectbox("Izaberi radnika:", imena)
        model = st.text_input("Model / opis posla:")
        komada = st.number_input("Broj komada:", min_value=1, step=1)
        cena = st.number_input("Cena po komadu (€):", min_value=0.0, step=0.01)

        if st.button("Sačuvaj učinak"):
            radnik_id = radnici[imena.index(izbor)][0]
            dodaj_ucinak(radnik_id, model, komada, cena)
            st.success("Učinak uspešno sačuvan!")

elif stranica == "Pregled zarade":
    st.subheader("💰 Pregled zarade radnika")
    radnici = ucitaj_radnike()
    if not radnici:
        st.info("Još nema radnika u bazi.")
    else:
        imena = [r[1] for r in radnici]
        izbor = st.selectbox("Izaberi radnika:", imena)
        radnik_id = radnici[imena.index(izbor)][0]
        podaci = ucitaj_ucinak_po_radniku(radnik_id)

        if podaci:
            st.table(podaci)
            ukupno = sum(p[3] for p in podaci)
            st.success(f"Ukupna zarada: {ukupno:.2f} €")
        else:
            st.info("Nema unosa za ovog radnika.")
