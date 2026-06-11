"""State-linked vs private classification of QSE names (public ownership knowledge).

Approximate, based on publicly reported major shareholders: the Qatar Investment
Authority (QIA) / Qatar Holding, QatarEnergy, and government/pension stakes. This
is used only to compare two baskets statistically — it is a coarse label, not a
claim about any specific trade. Misclassification weakens (not fabricates) signal.
"""
from __future__ import annotations

# Names with well-known QIA / QatarEnergy / government / state-pension ownership.
STATE_LINKED = {
    "QNBK.QA",  # QIA / Qatar Holding ~50%
    "IQCD.QA",  # Industries Qatar — QatarEnergy
    "ORDS.QA",  # Ooredoo — QIA majority
    "QEWS.QA",  # Qatar Electricity & Water — state / Qatar Petroleum
    "QGTS.QA",  # Nakilat — state-linked
    "MPHC.QA",  # Mesaieed Petrochemical — QatarEnergy
    "QAMC.QA",  # Qamco — Industries Qatar / QatarEnergy
    "QFLS.QA",  # Woqod — state
    "QNNS.QA",  # Milaha — state-linked
    "BRES.QA",  # Barwa — Qatari Diar / state
    "GISS.QA",  # Gulf International Services — QatarEnergy-linked
    "QATI.QA",  # Qatar Insurance — state-pension / QIA holdings
}

# Clearly private / family-controlled / non-state majority (control group).
PRIVATE = {
    "QIBK.QA", "MARK.QA", "CBQK.QA", "DHBK.QA", "QIIK.QA", "ABQK.QA",
    "ERES.QA", "MRDS.QA", "UDCD.QA", "BLDN.QA", "ZHCD.QA", "MERS.QA",
    "MCCS.QA", "WDAM.QA", "DBIS.QA", "SIIS.QA", "AHCS.QA", "MCGS.QA",
    "DOHI.QA", "AKHI.QA", "QISI.QA", "QGRI.QA", "IHGS.QA", "QNCD.QA",
    "QIMD.QA", "VFQS.QA", "GWCS.QA", "NLCS.QA", "QOIS.QA",
}


def classify(ticker: str) -> str:
    if ticker in STATE_LINKED:
        return "state"
    if ticker in PRIVATE:
        return "private"
    return "other"
