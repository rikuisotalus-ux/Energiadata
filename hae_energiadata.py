import os
from datetime import datetime
import pandas as pd
import yfinance as yf


def hae_eua_hinta():
    nykyinen_vuosi = datetime.now().year
    # Kokeillaan ensin kuluvaa vuotta (esim. ECFZ26.NYM) ja erääntymisen jälkeen seuraavaa vuotta (ECFZ27.NYM)
    symbolit = [
        f"ECFZ{str(nykyinen_vuosi)[-2:]}.NYM",
        f"ECFZ{str(nykyinen_vuosi + 1)[-2:]}.NYM"
    ]

    for symboli in symbolit:
        try:
            ticker = yf.Ticker(symboli)
            hinta = ticker.info.get("regularMarketPrice")

            if hinta is None:
                historia = ticker.history(period="5d")
                if not historia.empty:
                    hinta = historia["Close"].iloc[-1]

            if hinta is not None and pd.notna(hinta):
                print(f"Löytyi EUA-futuuri {symboli}: {hinta}")
                return float(hinta)
        except Exception:
            continue

    return None


data_rivit = []
nykyhetki = datetime.now().strftime("%Y-%m-%d %H:%M")

# 1. Haetaan EUA Carbon (Dec-futuuri)
eua_nimi = "EUA Carbon (Päästöoikeus)"
try:
    eua_hinta = hae_eua_hinta()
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

# 2. Haetaan muut energiatuotteet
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

# 3. Tallennus CSV-tiedostoihin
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
