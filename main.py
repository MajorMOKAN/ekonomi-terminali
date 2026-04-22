"""
Global Ekonomi Terminali — Web Backend
FastAPI + yfinance + feedparser
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import feedparser
import pandas as pd
import numpy as np
from textblob import TextBlob
from datetime import datetime, date
import urllib.request
import urllib.parse
import json
import asyncio
import os

app = FastAPI(title="Global Ekonomi Terminali")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# ── Semboller ────────────────────────────────────────────
SYMBOLS = {
    "Hisse": {
        "S&P 500":"^GSPC","NASDAQ":"^IXIC","Dow Jones":"^DJI",
        "DAX":"^GDAXI","FTSE 100":"^FTSE","Nikkei":"^N225",
        "BIST 100":"XU100.IS","Hang Seng":"^HSI","CAC 40":"^FCHI",
    },
    "Döviz": {
        "USD/TRY":"USDTRY=X","EUR/TRY":"EURTRY=X","EUR/USD":"EURUSD=X",
        "GBP/USD":"GBPUSD=X","USD/JPY":"USDJPY=X","DXY":"DX-Y.NYB",
    },
    "Emtia": {
        "Altın":"GC=F","Gümüş":"SI=F","Ham Petrol":"CL=F",
        "Brent":"BZ=F","Doğalgaz":"NG=F","Bakır":"HG=F","Platin":"PL=F",
    },
    "Kripto": {
        "Bitcoin":"BTC-USD","Ethereum":"ETH-USD","BNB":"BNB-USD",
        "XRP":"XRP-USD","Solana":"SOL-USD","ADA":"ADA-USD","DOGE":"DOGE-USD",
    },
    "Tahvil": {
        "ABD 10Y":"^TNX","ABD 2Y":"^IRX","VIX":"^VIX",
    },
}

NEWS_FEEDS = {
    "Reuters":      "https://feeds.reuters.com/reuters/businessNews",
    "CNBC":         "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "MarketWatch":  "https://feeds.marketwatch.com/marketwatch/marketpulse/",
    "Yahoo Fin":    "https://finance.yahoo.com/news/rssindex",
    "CoinTelegraph":"https://cointelegraph.com/rss",
    "Investing":    "https://www.investing.com/rss/news.rss",
    "Bloomberg":    "https://feeds.bloomberg.com/markets/news.rss",
}

KAYNAK_LOGO = {
    "Reuters":      {"renk":"#ff8000","metin":"#fff","sembol":"R"},
    "Bloomberg":    {"renk":"#000000","metin":"#fff","sembol":"B"},
    "CNBC":         {"renk":"#0e2e82","metin":"#e4ac00","sembol":"C"},
    "FT":           {"renk":"#fff1e0","metin":"#cc0000","sembol":"FT"},
    "MarketWatch":  {"renk":"#e8f5e9","metin":"#00875a","sembol":"MW"},
    "Investing":    {"renk":"#ec3131","metin":"#fff","sembol":"●"},
    "CoinTelegraph":{"renk":"#253746","metin":"#f7931a","sembol":"₿"},
    "Yahoo Fin":    {"renk":"#400090","metin":"#fff","sembol":"Y!"},
}

# ── Yardımcı ─────────────────────────────────────────────
def get_quote(symbol: str) -> dict:
    try:
        t = yf.Ticker(symbol)
        i = t.fast_info
        price   = getattr(i, "last_price", None)
        prev    = getattr(i, "previous_close", None)
        chg_pct = ((price-prev)/prev*100) if price and prev else None
        return {
            "price":      round(price, 6) if price else None,
            "change_pct": round(chg_pct, 3) if chg_pct else None,
            "high":       getattr(i, "day_high", None),
            "low":        getattr(i, "day_low", None),
            "volume":     getattr(i, "regular_market_volume", None),
        }
    except Exception:
        return {"price": None, "change_pct": None}

def sentiment(text: str) -> dict:
    try:
        p = TextBlob(text).sentiment.polarity
        if p > 0.08:    return {"skor": round(p,3), "etiket": "Olumlu",  "renk": "#26d97f"}
        elif p < -0.08: return {"skor": round(p,3), "etiket": "Olumsuz", "renk": "#f04e5e"}
        else:           return {"skor": round(p,3), "etiket": "Nötr",    "renk": "#f5c842"}
    except Exception:
        return {"skor": 0, "etiket": "Nötr", "renk": "#f5c842"}

def cevir_turkce(metin: str) -> str:
    if not metin or len(metin) < 5:
        return metin
    try:
        if any(c in metin for c in "şğüöçıŞĞÜÖÇİ"):
            return metin
        encoded = urllib.parse.quote(metin[:200])
        url = (f"https://translate.googleapis.com/translate_a/single"
               f"?client=gtx&sl=auto&tl=tr&dt=t&q={encoded}")
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as r:
            data = json.loads(r.read().decode())
        return "".join(p[0] for p in data[0] if p[0])
    except Exception:
        return metin

def hesapla_sinyal(closes):
    if len(closes) < 20:
        return {"label":"—","color":"#888","score":0}
    cs = pd.Series(closes)
    score = 0
    # RSI
    delta = cs.diff()
    gain  = delta.clip(lower=0).rolling(14).mean()
    loss  = (-delta.clip(upper=0)).rolling(14).mean()
    rsi   = float(100 - 100/(gain/loss.replace(0,1e-9)+1).iloc[-1])
    if rsi < 30:   score += 35
    elif rsi < 45: score += 15
    elif rsi > 70: score -= 35
    elif rsi > 55: score -= 15
    # MACD
    e12  = cs.ewm(span=12,adjust=False).mean()
    e26  = cs.ewm(span=26,adjust=False).mean()
    macd = e12-e26
    sig  = macd.ewm(span=9,adjust=False).mean()
    if macd.iloc[-1] > sig.iloc[-1]: score += 20
    else: score -= 20
    # SMA20
    sma20 = cs.rolling(20).mean().iloc[-1]
    if cs.iloc[-1] > sma20: score += 15
    else: score -= 15
    # SMA50
    if len(closes) >= 50:
        sma50 = cs.rolling(50).mean().iloc[-1]
        if cs.iloc[-1] > sma50: score += 15
        else: score -= 15

    score = max(-100, min(100, score))
    if score >= 60:    return {"label":"⬆ Güçlü Al", "color":"#00ffcc","score":score}
    elif score >= 25:  return {"label":"↑ Al",        "color":"#26d97f","score":score}
    elif score <= -60: return {"label":"⬇ Güçlü Sat","color":"#ff0055","score":score}
    elif score <= -25: return {"label":"↓ Sat",       "color":"#f04e5e","score":score}
    else:              return {"label":"→ Nötr",      "color":"#f5c842","score":score}

# ── API Endpoint'leri ─────────────────────────────────────

@app.get("/")
async def index():
    with open("templates/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())

@app.get("/api/quotes")
async def api_quotes():
    """Tüm piyasa verileri"""
    sonuc = {}
    for kat, syms in SYMBOLS.items():
        sonuc[kat] = {}
        for isim, sym in syms.items():
            sonuc[kat][isim] = get_quote(sym)
    return JSONResponse(sonuc)

@app.get("/api/quote/{symbol}")
async def api_single_quote(symbol: str):
    return JSONResponse(get_quote(symbol))

@app.get("/api/history/{symbol}")
async def api_history(symbol: str, period: str = "3mo", interval: str = "1d"):
    try:
        df = yf.Ticker(symbol).history(period=period, interval=interval)
        if df.empty:
            return JSONResponse({"error": "Veri yok"})
        # OHLCV + Teknik göstergeler
        closes = df["Close"].values.tolist()
        cs     = pd.Series(closes)

        # RSI
        delta = cs.diff()
        gain  = delta.clip(lower=0).rolling(14).mean()
        loss  = (-delta.clip(upper=0)).rolling(14).mean()
        rsi   = (100 - 100/(gain/loss.replace(0,1e-9)+1)).fillna(50).tolist()

        # MACD
        e12   = cs.ewm(span=12,adjust=False).mean()
        e26   = cs.ewm(span=26,adjust=False).mean()
        macd  = (e12-e26).tolist()
        signal= (e12-e26).ewm(span=9,adjust=False).mean().tolist()
        hist  = [(m-s) for m,s in zip(macd,signal)]

        # Stoch RSI
        rsi_s  = pd.Series(rsi)
        rmin   = rsi_s.rolling(14).min()
        rmax   = rsi_s.rolling(14).max()
        stoch_k= (100*(rsi_s-rmin)/(rmax-rmin+1e-9)).fillna(50).tolist()
        stoch_d= pd.Series(stoch_k).rolling(3).mean().fillna(50).tolist()

        # Bollinger
        sma20  = cs.rolling(20).mean()
        std20  = cs.rolling(20).std()
        bb_up  = (sma20+2*std20).tolist()
        bb_lo  = (sma20-2*std20).tolist()
        bb_mid = sma20.tolist()

        # SMA & EMA
        sma20_l = cs.rolling(20).mean().tolist()
        sma50_l = cs.rolling(50).mean().tolist()
        ema8    = cs.ewm(span=8,adjust=False).mean().tolist()
        ema21   = cs.ewm(span=21,adjust=False).mean().tolist()
        ema55   = cs.ewm(span=55,adjust=False).mean().tolist()

        # Fibonacci
        yuksek = float(max(df["High"].values[-60:]) if len(df)>=60 else max(df["High"]))
        dusuk  = float(min(df["Low"].values[-60:]) if len(df)>=60 else min(df["Low"]))
        aralik = yuksek - dusuk
        fib = {
            "0":    round(dusuk, 4),
            "23.6": round(dusuk+aralik*0.764, 4),
            "38.2": round(dusuk+aralik*0.618, 4),
            "50":   round(dusuk+aralik*0.5, 4),
            "61.8": round(dusuk+aralik*0.382, 4),
            "78.6": round(dusuk+aralik*0.214, 4),
            "100":  round(yuksek, 4),
        }
        # Pivot
        ph = float(df["High"].iloc[-1])
        pl = float(df["Low"].iloc[-1])
        pc = float(df["Close"].iloc[-1])
        pp = (ph+pl+pc)/3
        pivot = {
            "PP": round(pp,4),
            "R1": round(2*pp-pl,4), "R2": round(pp+(ph-pl),4),
            "S1": round(2*pp-ph,4), "S2": round(pp-(ph-pl),4),
        }

        return JSONResponse({
            "tarihler": [str(t)[:10] for t in df.index],
            "open":     df["Open"].round(4).tolist(),
            "high":     df["High"].round(4).tolist(),
            "low":      df["Low"].round(4).tolist(),
            "close":    closes,
            "volume":   df["Volume"].tolist() if "Volume" in df.columns else [],
            "rsi":      [round(v,2) for v in rsi],
            "macd":     [round(v,4) for v in macd],
            "signal":   [round(v,4) for v in signal],
            "hist":     [round(v,4) for v in hist],
            "stoch_k":  [round(v,2) for v in stoch_k],
            "stoch_d":  [round(v,2) for v in stoch_d],
            "bb_up":    [round(v,4) for v in bb_up],
            "bb_lo":    [round(v,4) for v in bb_lo],
            "bb_mid":   [round(v,4) for v in bb_mid],
            "sma20":    [round(v,4) if not pd.isna(v) else None for v in sma20_l],
            "sma50":    [round(v,4) if not pd.isna(v) else None for v in sma50_l],
            "ema8":     [round(v,4) for v in ema8],
            "ema21":    [round(v,4) for v in ema21],
            "ema55":    [round(v,4) for v in ema55],
            "fib":      fib,
            "pivot":    pivot,
            "sinyal":   hesapla_sinyal(closes),
        })
    except Exception as e:
        return JSONResponse({"error": str(e)})

@app.get("/api/news")
async def api_news():
    """Haberler + Türkçe çeviri + sentiment"""
    haberler = []
    for kaynak, url in NEWS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            for e in feed.entries[:6]:
                baslik  = getattr(e,"title","")
                link    = getattr(e,"link","")
                pub     = getattr(e,"published","")
                sent    = sentiment(f"{baslik} {getattr(e,'summary','')[:150]}")
                baslik_tr = cevir_turkce(baslik)
                logo    = KAYNAK_LOGO.get(kaynak,
                          {"renk":"#444","metin":"#fff","sembol":kaynak[:2]})
                haberler.append({
                    "kaynak":    kaynak,
                    "baslik":    baslik,
                    "baslik_tr": baslik_tr,
                    "link":      link,
                    "published": pub,
                    "sent_skor": sent["skor"],
                    "sent_etiket":sent["etiket"],
                    "sent_renk": sent["renk"],
                    "logo":      logo,
                })
        except Exception:
            pass
    haberler.sort(key=lambda x: x.get("published",""), reverse=True)
    return JSONResponse(haberler)

@app.get("/api/flow")
async def api_flow():
    """Para akışı radar verisi"""
    gruplar = {
        "Hisse":    ["^GSPC","^IXIC","^GDAXI","XU100.IS","^N225"],
        "Kripto":   ["BTC-USD","ETH-USD","BNB-USD","SOL-USD"],
        "Emtia":    ["GC=F","SI=F","PL=F","HG=F"],
        "Enerji":   ["CL=F","BZ=F","NG=F"],
        "Güvenli":  ["^TNX","GC=F"],
        "Döviz":    ["DX-Y.NYB","USDTRY=X","EURUSD=X"],
    }
    flow = {}
    for kat, syms in gruplar.items():
        degisimler = []
        for s in syms:
            q = get_quote(s)
            if q.get("change_pct") is not None:
                degisimler.append(q["change_pct"])
        avg = round(sum(degisimler)/len(degisimler),3) if degisimler else 0
        flow[kat] = avg

    # Risk iştahı
    skor = flow.get("Hisse",0)*0.4 + flow.get("Kripto",0)*0.3 - flow.get("Emtia",0)*0.3
    if skor > 0.5:
        risk = {"metin":"↑ Risk Açık — Büyüme Varlıkları Güçlü","renk":"#26d97f"}
    elif skor < -0.5:
        risk = {"metin":"↓ Risk Kapalı — Güvenli Limana Kaçış","renk":"#f04e5e"}
    else:
        risk = {"metin":"→ Karışık Sinyaller — Temkinli Seyir","renk":"#f5c842"}

    return JSONResponse({"flow": flow, "risk": risk})

@app.get("/api/takvim")
async def api_takvim():
    bugun = date.today()
    takvim = [
        {"olay":"Fed Faiz Kararı","acik":"FOMC toplantısı","ulke":"ABD","onem":"yuksek","tarih":"2025-05-07"},
        {"olay":"NFP İstihdam","acik":"Tarım dışı istihdam","ulke":"ABD","onem":"yuksek","tarih":"2025-05-02"},
        {"olay":"PCE Enflasyon","acik":"Fed'in tercih ettiği gösterge","ulke":"ABD","onem":"yuksek","tarih":"2025-04-30"},
        {"olay":"ABD GDP Q1","acik":"1. çeyrek büyüme","ulke":"ABD","onem":"yuksek","tarih":"2025-04-30"},
        {"olay":"CPI Enflasyon","acik":"Tüketici fiyat endeksi","ulke":"ABD","onem":"yuksek","tarih":"2025-05-13"},
        {"olay":"TCMB Faiz Kararı","acik":"Türkiye Merkez Bankası","ulke":"TRY","onem":"yuksek","tarih":"2025-05-22"},
        {"olay":"Türkiye TÜFE","acik":"Türkiye enflasyon verisi","ulke":"TRY","onem":"yuksek","tarih":"2025-05-05"},
        {"olay":"ECB Faiz Kararı","acik":"Avrupa Merkez Bankası","ulke":"EUR","onem":"yuksek","tarih":"2025-06-05"},
        {"olay":"ISM İmalat","acik":"Sanayi aktivitesi","ulke":"ABD","onem":"orta","tarih":"2025-05-01"},
        {"olay":"Japonya BOJ","acik":"Japonya Merkez Bankası","ulke":"JPY","onem":"orta","tarih":"2025-05-01"},
        {"olay":"İngiltere BoE","acik":"Bank of England faizi","ulke":"GBP","onem":"orta","tarih":"2025-05-08"},
        {"olay":"Michigan Güven","acik":"Tüketici güven endeksi","ulke":"ABD","onem":"orta","tarih":"2025-05-09"},
        {"olay":"Çin CPI","acik":"Çin enflasyon verisi","ulke":"CNY","onem":"orta","tarih":"2025-05-11"},
        {"olay":"ABD Perakende","acik":"Tüketici harcama verisi","ulke":"ABD","onem":"orta","tarih":"2025-05-15"},
        {"olay":"ABD EIA Petrol","acik":"Haftalık petrol stoku","ulke":"ABD","onem":"dusuk","tarih":"2025-04-23"},
        {"olay":"Euro GDP Q1","acik":"Avrupa büyüme verisi","ulke":"EUR","onem":"orta","tarih":"2025-04-30"},
    ]
    for t in takvim:
        try:
            d = date.fromisoformat(t["tarih"])
            t["gun_kalan"] = (d - bugun).days
            t["tarih_goster"] = d.strftime("%d %b %Y")
        except Exception:
            t["gun_kalan"] = 999
            t["tarih_goster"] = t["tarih"]
    takvim.sort(key=lambda x: x["gun_kalan"])
    return JSONResponse(takvim)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
