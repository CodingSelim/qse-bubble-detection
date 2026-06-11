"""Qatar Stock Exchange universe: candidate tickers, sectors, and index proxy.

Yahoo Finance lists QSE (Doha, "DOH") equities with a ``.QA`` suffix. The list
below is a broad candidate set; the fetcher validates each against live data and
keeps only those that actually return history, so unknown/renamed tickers fail
gracefully rather than breaking the pipeline.
"""
from __future__ import annotations

# Tradable proxy for the QE All Share / QE Index (Doha Bank QE Index ETF, since 2018).
INDEX_PROXY = "QETF.QA"

# ticker -> (company name, GICS-ish sector)
CANDIDATES: dict[str, tuple[str, str]] = {
    # Banks & Financial Services
    "QNBK.QA": ("Qatar National Bank", "Banks"),
    "QIBK.QA": ("Qatar Islamic Bank", "Banks"),
    "CBQK.QA": ("Commercial Bank of Qatar", "Banks"),
    "MARK.QA": ("Masraf Al Rayan", "Banks"),
    "QIIK.QA": ("Qatar International Islamic Bank", "Banks"),
    "DHBK.QA": ("Doha Bank", "Banks"),
    "ABQK.QA": ("Ahli Bank", "Banks"),
    "KCBK.QA": ("Al Khalij Commercial Bank", "Banks"),
    "QFBQ.QA": ("Lesha Bank (QFB)", "Banks"),
    "NLCS.QA": ("National Leasing (Alijarah)", "Financial Services"),
    "DBIS.QA": ("Dlala Brokerage", "Financial Services"),
    "QOIS.QA": ("Qatar Oman Investment", "Financial Services"),
    "IHGS.QA": ("Islamic Holding Group", "Financial Services"),
    # Insurance
    "QATI.QA": ("Qatar Insurance", "Insurance"),
    "QISI.QA": ("Qatar Islamic Insurance", "Insurance"),
    "QGRI.QA": ("Qatar General Insurance", "Insurance"),
    "DOHI.QA": ("Doha Insurance Group", "Insurance"),
    "AKHI.QA": ("Al Khaleej Takaful", "Insurance"),
    "QLMI.QA": ("QLM Life & Medical Insurance", "Insurance"),
    "BEMA.QA": ("Damaan Islamic Insurance (Beema)", "Insurance"),
    # Real Estate
    "BRES.QA": ("Barwa Real Estate", "Real Estate"),
    "ERES.QA": ("Ezdan Holding", "Real Estate"),
    "UDCD.QA": ("United Development", "Real Estate"),
    "MRDS.QA": ("Mazaya Qatar Real Estate", "Real Estate"),
    "GISS.QA": ("Gulf International Services", "Energy Services"),
    # Industrials / Basic Materials
    "IQCD.QA": ("Industries Qatar", "Industrials"),
    "MPHC.QA": ("Mesaieed Petrochemical Holding", "Basic Materials"),
    "QAMC.QA": ("Qatar Aluminium Manufacturing (Qamco)", "Basic Materials"),
    "QNCD.QA": ("Qatar National Cement", "Basic Materials"),
    "QIMD.QA": ("Qatar Industrial Manufacturing", "Industrials"),
    "QEWS.QA": ("Qatar Electricity & Water", "Utilities"),
    "AHCS.QA": ("Aamal Company", "Industrials"),
    "MCGS.QA": ("Mannai Corporation", "Industrials"),
    "GWCS.QA": ("Gulf Warehousing", "Industrials"),
    "QNNS.QA": ("Qatar Navigation (Milaha)", "Industrials"),
    "QGTS.QA": ("Qatar Gas Transport (Nakilat)", "Energy"),
    "ESTH.QA": ("Estithmar Holding", "Industrials"),
    "MEZA.QA": ("Meeza", "Technology"),
    # Consumer / Telecom / Transport
    "ORDS.QA": ("Ooredoo", "Telecom"),
    "VFQS.QA": ("Vodafone Qatar", "Telecom"),
    "QFLS.QA": ("Qatar Fuel (Woqod)", "Consumer"),
    "BLDN.QA": ("Baladna", "Consumer Staples"),
    "ZHCD.QA": ("Zad Holding", "Consumer Staples"),
    "WDAM.QA": ("Widam Food", "Consumer Staples"),
    "MCCS.QA": ("Mannai/Medicare Group", "Healthcare"),
    "MERS.QA": ("Al Meera Consumer Goods", "Consumer Staples"),
    "QCFS.QA": ("Qatar Cinema & Film", "Consumer"),
    "SIIS.QA": ("Salam International Investment", "Industrials"),
    "QGMD.QA": ("Qatar German Medical Devices", "Healthcare"),
    "QATR.QA": ("Al Rayan Qatar ETF", "ETF"),
}


def sector_of(ticker: str) -> str:
    return CANDIDATES.get(ticker, ("", "Unknown"))[1]


def name_of(ticker: str) -> str:
    return CANDIDATES.get(ticker, (ticker, ""))[0]
