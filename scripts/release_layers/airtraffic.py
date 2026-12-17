"""Annual airport activity from AAI Annexures II C and III C."""
import re
import geopandas as gpd
import pandas as pd
import pymupdf
import shapely as sh

from layers import country, csv, districts, export, inputs, locate

# AAI reporting label to OurAirports ident. Match airports, not municipalities.
AIRPORTS = {
    "ADAMPUR (JALANDHAR)": "VIAX",
    "AGARTALA": "VEAT",
    "AGATTI": "VOAT",
    "AGRA": "VIAG",
    "AHMEDABAD": "VAAH",
    "AIZAWL(LENGPUI)": "VELP",
    "ALIGARH": "VIAH",
    "AMBIKAPUR": "IN-0393",
    "AMRAVATI": "IN-0065",
    "AMRITSAR": "VIAR",
    "AURANGABAD": "VAAU",
    "AYODHYA": "IN-0025",
    "AZAMGARH": "VEAH",
    "BAGDOGRA": "VEBD",
    "BARAPANI (SHILLONG)": "VEBI",
    "BAREILLY": "VIBY",
    "BELAGAVI": "VABM",
    "BENGALURU (BIAL)": "VOBL",
    "BENGALURU (HAL)": "VOBG",
    "BHATINDA": "VIBT",
    "BHAVNAGAR": "VABV",
    "BHOPAL": "VABP",
    "BHUBANESWAR": "VEBS",
    "BHUJ": "VABJ",
    "BHUNTAR (KULLU MANALI)": "VIBR",
    "BIDAR": "VOBR",
    "BIKANER": "VIBK",
    "BILASPUR": "VEBU",
    "CHANDIGARH": "VICG",
    "CHENNAI": "VOMM",
    "CHITRAKOOT": "VECT",
    "COIMBATORE": "VOCB",
    "COOCHBEHER": "VECO",
    "CUDDAPAH": "VOCP",
    "DARBHANGA": "VEDH",
    "DATIA": "IN-0410",
    "DEHRADUN": "VIDN",
    "DELHI": "VIDP",
    "DEOGHAR": "VEDO",
    "DIMAPUR": "VEMR",
    "DIU": "VA1P",
    "DURGAPUR": "VEDG",
    "GAGGAL (KANGRA)": "VIGG",
    "GAYA": "VEGY",
    "GOA": "VOGO",
    "GOA (MOPA)": "VOGA",
    "GONDIA": "VA2C",
    "GORAKHPUR": "VEGK",
    "GUWAHATI": "VEGT",
    "GWALIOR": "VIGR",
    "HINDON": "VIDX",
    "HISAR": "VIHR",
    "HUBBALI": "VAHB",
    "HYDERABAD (BEGUMPET)": "VOHY",
    "HYDERABAD (GHIAL)": "VOHS",
    "IMPHAL": "VEIM",
    "INDORE": "VAID",
    "ITANAGAR (HOLONGI)": "IN-0308",
    "JABALPUR": "VAJB",
    "JAGDALPUR": "IN-JGB",
    "JAIPUR": "VIJP",
    "JAISALMER": "VIJR",
    "JALGAON": "VAJL",
    "JAMMU": "VIJU",
    "JAMNAGAR": "VAJM",
    "JAMSHEDPUR": "VEJS",
    "JEYPORE": "VEJP",
    "JHARSUGUDA": "VEJH",
    "JODHPUR": "VIJO",
    "JORHAT": "VEJT",
    "JUHU": "VAJJ",
    "KALABURAGI (GULBARGA)": "VOGB",
    "KANDLA": "VAKE",
    "KANNUR (KIAL)": "VOKN",
    "KANPUR (CHAKERI)": "VICX",
    "KANPUR (CIVIL)": "VIKA",
    "KESHOD (JUNAGARH)": "VAKS",
    "KHAJURAHO": "VAKJ",
    "KISHANGARH": "VIKG",
    "KOCHI": "VOCI",
    "KOLHAPUR": "VAKP",
    "KOLKATA": "VECC",
    "KOTA": "VIKO",
    "KOZHIKODE": "VOCL",
    "KURNOOL": "VOKU",
    "KUSHINAGAR": "VEKI",
    "LAKHIMPUR (LILABARI)": "VELR",
    "LEH": "VILH",
    "LUCKNOW": "VILK",
    "LUDHIANA": "VILD",
    "MADURAI": "VOMD",
    "MANGALURU": "VOML",
    "MOHANBARI (DIBRUGARH)": "VEMN",
    "MORADABAD": "VIMB",
    "MUMBAI (MIAL)": "VABB",
    "MUNDRA": "VAMA",
    "MYSURU": "VOMY",
    "NAGPUR": "VANP",
    "NANDED": "VAND",
    "NASIK (HAL OZAR)": "VAOZ",
    "NAVI MUMBAI (NMIAL)": "IN-0276",
    "PAKYONG": "IN-0012",
    "PANTNAGAR": "VIPT",
    "PASIGHAT": "VEPG",
    "PATNA": "VEPT",
    "PITHORAGARH": "VIDF",
    "PORBANDAR": "VAPR",
    "PORT BLAIR": "VOPB",
    "PRAYAGRAJ": "VIAL",
    "PUDUCHERRY": "VOPC",
    "PUNE": "VAPO",
    "PURNEA": "VEPU",
    "RAIPUR": "VARP",
    "RAJAHMUNDRY": "VORY",
    "RAJKOT (HIRASAR)": "VAHS",
    "RANCHI": "VERC",
    "REWA": "VA1G",
    "ROURKELA": "VERK",
    "RUPSI": "VERU",
    "SAFDARJUNG": "VIDD",
    "SALEM": "VOSM",
    "SATNA": "VIST",
    "SHIMLA": "VISM",
    "SHIRDI": "VASD",
    "SHIVAMOGGA": "IN-0301",
    "SHOLAPUR": "VASL",
    "SHRAVASTI": "VISV",
    "SILCHAR": "VEKU",
    "SINDHUDURG": "IN-0107",
    "SRINAGAR": "VISR",
    "SURAT": "VASU",
    "TEZPUR": "VETZ",
    "TEZU": "VETJ",
    "THIRUVANANTHAPURAM": "VOTV",
    "TIRUCHIRAPPALLI": "VOTR",
    "TIRUPATI": "VOTP",
    "TUTICORIN": "VOTK",
    "UDAIPUR": "VAUD",
    "UTKELA": "VEUK",
    "VADODARA": "VABO",
    "VARANASI": "VEBN",
    "VIJAYANAGAR": "VOJV",
    "VIJAYAWADA": "VOBZ",
    "VISAKHAPATNAM": "VOVI",
    "ZIRO": "VEZO",
}


def annual(source, name, count):
    rows = []
    with pymupdf.open(source / ("raw-" + name + ".pdf")) as doc:
        for number in (5, 6, 7):
            lines = [s.strip() for s in doc[number - 1].get_text().splitlines()]
            for i, text in enumerate(lines):
                if re.match(r"^\d+\s+[^\d%.-]", text):
                    label = re.sub("^[^A-Z]*", "", text)
                    # Two monthly values and one change column precede the annual pair.
                    rows.append((label, int(lines[i + 4]), int(lines[i + 5]), number))
    tab = pd.DataFrame(rows, columns=["aai_airport", "latest", "previous", "page"])
    assert tab.aai_airport.is_unique and len(tab) == count
    if name.endswith("2026"):
        tab = tab.rename(columns={"latest": "2025-26", "previous": "2024-25"})
    return tab.set_index("aai_airport")


def build(source, out):
    people = annual(source, "passengers-2026", 145)
    flights = annual(source, "movements-2026", 145)
    assert set(people.index) == set(flights.index) == AIRPORTS.keys()
    assert len(set(AIRPORTS.values())) == 145
    # The earlier table has a different roster and one fewer fiscal year of coverage.
    earlier = annual(source, "passengers-2025", 140).iloc[:, 0]
    assert earlier.sum() == 411784852 and earlier.loc["RAJKOT"] == 0
    revisions = pd.concat([earlier.rename("march_2025"), people["2024-25"].rename("march_2026")],
                          axis=1).astype("Int64")
    revisions["change"] = revisions.march_2026 - revisions.march_2025
    assert revisions.loc["GOA", "change"] == -15905
    assert revisions.loc["HYDERABAD (GHIAL)", "change"] == 317164
    csv(out, "passenger-revisions-2024-25", revisions.reset_index())

    air = pd.read_csv(source / "raw-airports.csv", dtype=str, keep_default_na=False)
    air = air[air.iso_country.eq("IN") & air.ident.isin(AIRPORTS.values())].copy()
    assert len(air) == 145 and air.ident.is_unique and air.type.str.endswith("_airport").all()
    air["aai_airport"] = air.ident.map({v: k for k, v in AIRPORTS.items()})
    assert air.set_index("aai_airport").loc[["GOA", "GOA (MOPA)", "MUMBAI (MIAL)",
           "NAVI MUMBAI (NMIAL)"], "iata_code"].tolist() == ["GOI", "GOX", "BOM", "NMI"]
    coords = gpd.points_from_xy(air.longitude_deg.astype(float), air.latitude_deg.astype(float))
    index = air[["ident", "aai_airport", "name", "iata_code", "icao_code", "municipality"]].copy()
    areas = districts(source)
    matches = locate(coords.to_numpy(), areas)
    assert sh.contains(country(), coords.to_numpy()).all() and len(set(coords)) == 145
    index["state_lgd"] = pd.array(matches // 10000, dtype="Int64")
    index["dist_lgd"] = pd.array(matches % 10000, dtype="Int64")
    index.loc[matches == 0, ["state_lgd", "dist_lgd"]] = pd.NA
    assert index.loc[matches == 0, "ident"].tolist() == ["VOAT"]
    frame = gpd.GeoDataFrame(index, geometry=coords, crs=4326).sort_values("ident")
    annual_rows = []
    for year, passengers, movements in [("2024-25", 412086111, 2886809), ("2025-26", 420089356, 2906241)]:
        assert people[year].sum() == passengers and flights[year].sum() == movements
        result = frame[["ident", "aai_airport"]].copy()
        result["financial_year"] = year
        for measure, table in [("passengers", people), ("movements", flights)]:
            result[measure] = result.aai_airport.map(table[year])
            result[measure + "_page"] = result.aai_airport.map(table.page)
            assert result[measure].ge(0).all()
            frame[measure + "_" + year[:4]] = result[measure]
        annual_rows.append(result)
    csv(out, "airport-traffic", pd.concat(annual_rows, ignore_index=True))
    export(out, "airports", frame)


if __name__ == "__main__":
    build(*inputs("infrastructure/airport-traffic"))
