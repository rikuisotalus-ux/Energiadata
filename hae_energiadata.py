import os
from datetime import datetime
from urllib.parse import unquote
from curl_cffi import requests as cffi_requests
import pandas as pd
import yfinance as yf


def hae_barchart_eua_dec():
    nykyinen_vuosi = datetime.now().year
    symbolit = [
        f"CKZ{str(nykyinen_vuosi)[-2:]}",
        f"CKZ{str(nykyinen_vuosi + 1)[-2:]}"
    ]

    # Impersonoidaan aitoa Chrome-selainta TLS-tasolla
    session = cffi_requests.Session(impersonate="chrome")

    for symboli in symbolit:
        try:
            sivu_url = "/".join([
                "https://",
                "https://barchart.com",
                "futures",
                "quotes",
                symboli,
                "futures-prices"
            ])
            res = session.get(sivu_url, timeout=30)
            res.raise_for_status()

            xsrf_token = session.cookies.get("XSRF-TOKEN")
            if not xsrf_token:
                print(f"XSRF-TOKEN puuttui edelleen symbolille {symboli}")
                continue

            api_url = "/".join([
                "https:/",
                "https://barchart.com",
                "proxies",
                "core-api",
                "v1",
                "quotes",
                "get"
            ])
            api_headers = {
                "Accept": "application/json",
                "Referer": sivu_url,
                "X-XSRF-TOKEN": unquote(xsrf_token)
            }
            params = {
                "symbols": symboli,
                "fields": "symbol,contractName,lastPrice,previousPrice,tradeTime",
                "raw": "1"
            }

            api_res = session.get(api_url, headers=api_headers, params=params, timeout=30)
            api_res.raise_for_status()
            json_data = api_res.json()

            data_lista = json_data.get("data", [])
            if data_lista:
                raw_data = data_lista[0].get("raw", data_lista[0])
                hinta = raw_data.get("lastPrice") or raw_data.get("previousPrice")
                if hinta is not None:
                    print(f"Löytyi Barchart EUA ({symboli}): {hinta}")
                    return float(hinta)

        except Exception as e:
            print(f"Barchart-haku epäonnistui symbolille {symboli}: {e}")
            continue

    return None


data_rivit = []
nykyhetki = datetime.now().strftime("%Y-%m-%d %H:%M")

# --- 1. PÄÄSTÖOIKEUS (Barchart CKZ26 / CKZ27) ---
eua_nimi = "EUA Carbon (Päästöoikeus)"
try:
    eua_hinta = hae_barchart_eua_dec()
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

    tiedosto_historia = "energiatietueet.csv"
    if os.path.exists(tiedosto_historia):
        vanha_df = pd.read_csv(tiedosto_historia)
        vanha_df = vanha_df[~vanha_df["Tuote"].str.contains("VIRHE", na=False)]
        yhdistetty_df = pd.concat([vanha_df, uusi_df], ignore_index=True)
        yhdistetty_df.to_csv(tiedosto_historia, index=False)
    else:
        uusi_df.to_csv(tiedosto_historia, index=False)

    tiedosto_viimeisin = "energiatietueet_viimeisin.csv"
    uusi_df.to_csv(tiedosto_viimeisin, index=False)

    print("Molemmat tiedostot päivitetty onnistuneesti!")
else:
    print("Datan nouto epäonnistui, tiedostoja ei päivitetty.")
