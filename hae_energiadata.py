import os
import re
from datetime import datetime
from curl_cffi import requests as cffi_requests
import pandas as pd
import yfinance as yf


def hae_eua_dec():
    session = cffi_requests.Session(impersonate="chrome")
    k = chr(47)
    url = f"https:{k}{k}tradingeconomics.com{k}commodity{k}carbon"

    try:
        res = session.get(url, timeout=30)
        res.raise_for_status()
        html = res.text

        # Poimitaan sivun JSON-rakenteesta tai taulukosta tuorein ICE EUA -kurssi
        osuma = re.search(r'"last"\s*:\s*([0-9]+\.[0-9]+)', html)
        if not osuma:
            osuma = re.search(r'EU Carbon Permits.*?([0-9]{2,3}\.[0-9]{2})', html, re.DOTALL)

        if osuma:
            hinta = float(osuma.group(1))
            print(f"Löytyi ICE EUA -hinta: {hinta}")
            return hinta

    except Exception as e:
        print(f"EUA-haku epäonnistui: {e}")

    return None


data_rivit = []
nykyhetki = datetime.now().strftime("%Y-%m-%d %H:%M")

# --- 1. PÄÄSTÖOIKEUS (ICE Endex EUA Futures) ---
eua_nimi = "EUA Carbon (Päästöoikeus)"
try:
    eua_hinta = hae_eua_dec()
    if eua_hinta is not None:
        print(f"Onnistui! {eua_nimi}: {eua_hinta}")
        data_rivit.append({
            "Aikaleima": nykyhetki,
            "Tuote": eua_nimi,
            "Hinta": float(eua_hinta)
        })
    else:
        print(f"Hintaa ei saatu tuotteelle {eua_nimi}")
except Exception as e:
    print(f"Virhe tuotteen {eua_nimi} kohdalla: {e}")

# --- 2. MUUT ENERGIATUOTTEET (yfinance) ---
tuotteet = {
    "WTI Crude Oil (Öljy)": "CL=F",
    "Brent Crude Oil (Öljy)": "BZ=F",
    "API2 Coal (Hiili)": "MTF=F",
    "Dutch TTF Gas (Kaasu)": "TTF=F"
}

for nimi, symboli in tuotteet.items():
    try:
        ticker = yf.Ticker(symboli)
        hinta = ticker.info.get("regularMarketPrice")

        if hinta is None:
            historia = ticker.history(period="1d")
            if not historia.empty:
                hinta = historia["Close"].iloc[-1]

        if hinta is not None:
            print(f"Onnistui! {nimi}: {hinta}")
            data_rivit.append({
                "Aikaleima": nykyhetki,
                "Tuote": nimi,
                "Hinta": float(hinta)
            })
        else:
            print(f"Hintaa ei saatu tuotteelle {nimi}")

    except Exception as e:
        print(f"Virhe tuotteen {nimi} kohdalla: {e}")

# --- 3. TALLENNUS CSV-TIEDOSTOIHIN ---
if data_rivit:
    uusi_df = pd.DataFrame(data_rivit)

    # --- TIEDOSTO 1: Historiadata (Kasvava tiedosto) ---
    tiedosto_historia = "energiatietueet.csv"
    if os.path.exists(tiedosto_historia):
        vanha_df = pd.read_csv(tiedosto_historia)
        vanha_df = vanha_df[~vanha_df["Tuote"].str.contains("VIRHE", na=False)]
        yhdistetty_df = pd.concat([vanha_df, uusi_df], ignore_index=True)
        yhdistetty_df.to_csv(tiedosto_historia, index=False)
    else:
        uusi_df.to_csv(tiedosto_historia, index=False)

    # --- TIEDOSTO 2: Vain viimeisin ajo (Ylikirjoittava tiedosto) ---
    tiedosto_viimeisin = "energiatietueet_viimeisin.csv"
    uusi_df.to_csv(tiedosto_viimeisin, index=False)

    print("Molemmat tiedostot päivitetty onnistuneesti!")
else:
    print("Datan nouto epäonnistui, tiedostoja ei päivitetty.")
