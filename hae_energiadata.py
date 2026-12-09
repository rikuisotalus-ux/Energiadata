import os
from datetime import datetime
from io import StringIO
import pandas as pd
import requests
import yfinance as yf

def hae_ice_eua_dec():
    url = "https://ice.com"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    taulukot = pd.read_html(StringIO(response.text))

    nykyinen_vuosi = datetime.now().year
    # Kokeillaan ensin kuluvaa vuotta (esim. Dec26) ja erääntymisen jälkeen seuraavaa vuotta (esim. Dec27)
    kohde_sopimukset = [
        f"Dec{str(nykyinen_vuosi)[-2:]}",
        f"Dec{str(nykyinen_vuosi + 1)[-2:]}"
    ]

    for df in taulukot:
        # Normalisoidaan sarakkeiden nimet varmuuden vuoksi
        df.columns = [str(c).strip() for c in df.columns]
        if "Contract" in df.columns and "Last" in df.columns:
            for sopimus in kohde_sopimukset:
                rivi = df[df["Contract"].astype(str).str.strip() == sopimus]
                if not rivi.empty:
                    arvo = rivi["Last"].iloc[0]
                    if pd.notna(arvo):
                        print(f"Löytyi ICE EUA -sopimus: {sopimus}")
                        return float(arvo)

    return None


data_rivit = []
nykyhetki = datetime.now().strftime("%Y-%m-%d %H:%M")

# --- PÄÄSTÖOIKEUS (ICE Endex Dec) ---
eua_nimi = "EUA Carbon (Päästöoikeus)"
try:
    eua_hinta = hae_ice_eua_dec()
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

# Määritetään pörssisymbolit
tuotteet = {
    "WTI Crude Oil (Öljy)": "CL=F",            
    "Brent Crude Oil (Öljy)": "BZ=F",          
    "API2 Coal (Hiili)": "MTF=F",              
    "Dutch TTF Gas (Kaasu)": "TTF=F"           
}

data_rivit = []
nykyhetki = datetime.now().strftime("%Y-%m-%d %H:%M")

# Haetaan hinnat yfinance-kirjaston kautta
for nimi, symboli in tuotteet.items():
    try:
        ticker = yf.Ticker(symboli)
        hinta = ticker.info.get('regularMarketPrice')
        
        if hinta is None:
            historia = ticker.history(period="1d")
            if not historia.empty:
                hinta = historia['Close'].iloc[-1]
                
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

if data_rivit:
    uusi_df = pd.DataFrame(data_rivit)
    
    # --- TIEODSTO 1: Historiadata (Kasvava tiedosto) ---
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
    uusi_df.to_csv(tiedosto_viimeisin, index=False) # Tämä ylikirjoittaa tiedoston aina automaattisesti
    
    print("Molemmat tiedostot päivitetty onnistuneesti!")
else:
    print("Datan nouto epäonnistui, tiedostoja ei päivitetty.")
