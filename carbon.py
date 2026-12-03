"""kWh as carbon: what the electricity a room wasted put into the air.

3 Dec 2026 (Shamroze: "international level"): every climate programme and
award asks for CO2, not only rupees. The factor is the grid's, from a
source a reviewer can check:

    The IFI Dataset of Default Grid Factors v2.0 (July 2019), the
    International Financial Institutions' harmonised dataset hosted by
    the UNFCCC -- Pakistan, "Firm Energy (e.g., Hydro, Geothermal, Energy
    Efficiency)": 453 gCO2/kWh (intermittent -- solar, wind -- 594).
    https://unfccc.int/sites/default/files/resource/Harmonized_Grid_Emission_factor_data_set.pdf

Energy efficiency (an AC switched off) takes the "firm" column. Said as
"about", always: a grid factor is an average, not a measurement of this
building's own electricity (and the solar behind 140-H's ground-floor
meter is left out of it on purpose -- a kWh not used is a grid kWh).
"""
GRID_KG_PER_KWH = 0.453
SOURCE = ("IFI Dataset of Default Grid Factors v2.0 (2019), Pakistan, "
          "energy efficiency: 453 g CO2 a kWh")


def kg(kwh, factor=GRID_KG_PER_KWH):
    """kg CO2e of `kwh` of grid electricity; None for None."""
    if kwh is None:
        return None
    return float(kwh) * factor


def label(kwh, factor=GRID_KG_PER_KWH):
    """'about 12 kg CO2' / 'about 1.3 t CO2'; '' for None or nothing."""
    k = kg(kwh, factor)
    if not k or k < 0.5:
        return ""
    if k >= 1000:
        return "about %.1f t CO₂" % (k / 1000.0)
    return "about %d kg CO₂" % round(k)
