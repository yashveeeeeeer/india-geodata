"""Read ministry tables and link district labels to the pinned LGD reference map."""
import re

import pandas as pd
import pdfplumber

from layers import districts

# Normalised spellings in the housing and product lists, keyed by state LGD.
# Match alternate spellings only within that state. Never use nearest strings.
SPELLINGS = {
    (28, "ALLURISITARAMARAJU"): "ALLURISITHARAMARAJU",
    (28, "ANANTHAPURAMU"): "ANANTAPUR",
    (28, "ANANTHPURAMANANTAPUR"): "ANANTAPUR",
    (28, "ANNAMAYYARAYACHOTY"): "ANNAMAYYA",
    (28, "DRBRAMBEDKARKONASEEMA"): "KONASEEMA",
    (28, "NANDYALA"): "NANDYAL",
    (28, "NTRAMARAONTR"): "NTR",
    (28, "NTRVIJAYWADA"): "NTR",
    (28, "PALNADUNARASARAOPETA"): "PALNADU",
    (28, "SRIPOTTISRIRAMULUNELLORE"): "SPSRNELLORE",
    (28, "SRISATHYASAIPUTTAPARTHI"): "SRISATHYASAI",
    (28, "VISAKHAPATNAM"): "VISAKHAPATANAM",
    (28, "WESTGODAVARIDISTRICT"): "WESTGODAVARI",
    (28, "YSRKADAPA"): "YSR",
    (18, "KAMRUPM"): "KAMRUPMETRO",
    (18, "KAMRUPR"): "KAMRUP",
    (18, "MORIGAON"): "MARIGAON",
    (18, "SOUTHSALAMARAMANKACHAR"): "SOUTHSALMARAMANCACHAR",
    (10, "EASTCHAMPARAN"): "PURBICHAMPARAN",
    (10, "KAIMUR"): "KAIMURBHABUA",
    (10, "PURNEA"): "PURNIA",
    (10, "WESTCHAMPARAN"): "PASHCHIMCHAMPARAN",
    (22, "BALODABAZARBHATAPARA"): "BALODABAZAR",
    (22, "BALRAMPURRAMANUJGANJ"): "BALRAMPUR",
    (22, "DAKSHINBASTARDANTEWADA"): "DANTEWADA",
    (22, "GARIABAND"): "GARIYABAND",
    (22, "GAURELAPENDRAMARWAHI"): "GAURELLAPENDRAMARWAHI",
    (22, "JANJAGIRCHAMPA"): "JANJGIRCHAMPA",
    (22, "KABEERDHAM"): "KABIRDHAM",
    (22, "KHAIRAGARHCHHUIKHADANGANDAI"): "KHAIRGARHCHHUIKHADANGANDAI",
    (22, "KORIYA"): "KOREA",
    (22, "MANENDRAGARHCHIRMIRIBHARATPUR"): "MANENDRAGARHCHIRIMIRIBHARATPUR",
    (22, "MANPURMOHLAAMBAGADCHOWKI"): "MOHLAMANPURAMBAGARHCHOUKI",
    (22, "UTTARBASTARKANKER"): "KANKER",
    (7, "CENTRALDELHI"): "CENTRAL",
    (7, "EASTDELHI"): "EAST",
    (7, "NORTHDELHI"): "NORTH",
    (7, "NORTHEASTDELHI"): "NORTHEAST",
    (7, "NORTHWESTDELHI"): "NORTHWEST",
    (7, "SOUTHDELHI"): "SOUTH",
    (7, "SOUTHEASTDELHI"): "SOUTHEAST",
    (7, "SOUTHWESTDELHI"): "SOUTHWEST",
    (7, "WESTDELHI"): "WEST",
    (24, "AHMEDABAD"): "AHMADABAD",
    (24, "ARAVALLI"): "ARVALLI",
    (24, "CHHOTAUDAIPUR"): "CHHOTAUDEPUR",
    (24, "DAHOD"): "DOHAD",
    (24, "DANGS"): "DANG",
    (24, "DEVBHOOMIDWARKA"): "DEVBHUMIDWARKA",
    (24, "HIMMATNAGARSABARKANTHA"): "SABARKANTHA",
    (24, "KHEDANADIAD"): "KHEDA",
    (24, "MEHSANA"): "MAHESANA",
    (24, "PANCHMAHAL"): "PANCHMAHALS",
    (6, "CHARKHIDADRI"): "CHARKIDADRI",
    (6, "MEWATNUH"): "NUH",
    (6, "NUHMEWAT"): "NUH",
    (2, "LAHAULANDSPITI"): "LAHULANDSPITI",
    (20, "DEOGARH"): "DEOGHAR",
    (20, "EASTSINGHBHUMJAMSHEDPUR"): "EASTSINGHBUM",
    (20, "GARGHWA"): "GARHWA",
    (20, "PALAMAU"): "PALAMU",
    (20, "SAHIBGANJ"): "SAHEBGANJ",
    (20, "WESTSINGHBHUMCHAIBASA"): "WESTSINGHBHUM",
    (29, "BALLARY"): "BALLARI",
    (29, "CHAMARAJANAGAR"): "CHAMARAJANAGARA",
    (29, "DAVANAGERE"): "DAVANGERE",
    (29, "KALBURGI"): "KALABURAGI",
    (29, "KOPPALA"): "KOPPAL",
    (29, "MYSORE"): "MYSURU",
    (29, "RAICHURU"): "RAICHUR",
    (29, "VIJAYANAGARA"): "VIJAYANAGAR",
    (29, "YADAGIRI"): "YADGIR",
    (37, "LEH"): "LEHLADAKH",
    (31, "LAKSHADWEEP"): "LAKSHADWEEPDISTRICT",
    (23, "BADHWANI"): "BARWANI",
    (23, "DHARPITHAMPUR"): "DHAR",
    (23, "HOSHANGABAD"): "NARMADAPURAM",
    (23, "KHANDWA"): "EASTNIMAR",
    (23, "KHANDWAEASTNIMAR"): "EASTNIMAR",
    (23, "KHARGONEWESTNIMAR"): "KHARGONE",
    (27, "AHILYANAGAR"): "AHMEDNAGAR",
    (27, "CHHATRAPATISAMBHAJINAGAR"): "AURANGABAD",
    (27, "DHARASHIV"): "OSMANABAD",
    (27, "MUMBAICITY"): "MUMBAI",
    (15, "SIAHA"): "SAIHA",
    (13, "CHUMUKEDIMA"): "CHUMOUKEDIMA",
    (21, "ANGUL"): "ANUGUL",
    (21, "BALASORE"): "BALESHWAR",
    (21, "BOLANGIR"): "BALANGIR",
    (21, "JAGATSINGHPUR"): "JAGATSINGHAPUR",
    (21, "JAJPUR"): "JAJAPUR",
    (21, "KENDUJHARKEONJHAR"): "KENDUJHAR",
    (21, "KHURDA"): "KHORDHA",
    (21, "SONEPURSUBARNAPUR"): "SONEPUR",
    (21, "SUNDERGARH"): "SUNDARGARH",
    (34, "PUDUCHERRY"): "PONDICHERRY",
    (3, "SAHIBZADAAJITSINGHNAGARSASNAGARMOHALI"): "SASNAGAR",
    (3, "SHAHIDBHAGATSINGHNAGARNAWANSHAHAR"): "SHAHIDBHAGATSINGHNAGAR",
    (8, "DEEDWANAKUCHAMAN"): "DIDWANAKUCHAMAN",
    (8, "SALUMBER"): "SALUMBAR",
    (8, "SRIGANGANAGAR"): "GANGANAGAR",
    (11, "EASTSIKKIMGANGTOK"): "GANGTOK",
    (11, "NORTHSIKKIMMANGAN"): "MANGAN",
    (11, "SOUTHSIKKIMNAMCHI"): "NAMCHI",
    (11, "WESTSIKKIMGEYZING"): "GYALSHING",
    (33, "KANCHEEPURAM"): "KANCHIPURAM",
    (33, "KANYAKUMARI"): "KANNIYAKUMARI",
    (33, "NILGIRIS"): "THENILGIRIS",
    (33, "RAMNADRAMANATHAPURAM"): "RAMANATHAPURAM",
    (33, "SIVAGANGAI"): "SIVAGANGA",
    (33, "THOOTHUKKUDI"): "TUTICORIN",
    (33, "TIRUCHITHIRUCHIRAPPALLI"): "TIRUCHIRAPPALLI",
    (33, "TUTICORINTHOOTHUKUDI"): "TUTICORIN",
    (33, "VILUPPURAM"): "VILLUPURAM",
    (36, "JAGTIAL"): "JAGITIAL",
    (36, "JANGAON"): "JANGOAN",
    (36, "JAYASHANKERBHUPALPALLY"): "JAYASHANKARBHUPALAPALLY",
    (36, "KARIMNAGER"): "KARIMNAGAR",
    (36, "KHAMMAN"): "KHAMMAM",
    (36, "KUMARAMBHEEMASIFABAD"): "KUMURAMBHEEMASIFABAD",
    (36, "MAHABUBNAGER"): "MAHABUBNAGAR",
    (36, "MHABUBABAD"): "MAHABUBABAD",
    (36, "WARANGALRURAL"): "WARANGAL",
    (36, "WARANGALURBANHANUMAKONDA"): "HANUMAKONDA",
    (5, "NANITAL"): "NAINITAL",
    (5, "PAURIGARWAL"): "PAURIGARHWAL",
    (5, "UDHAMSINGHNAGAR"): "UDAMSINGHNAGAR",
    (9, "AYODHYAFAIZABAD"): "AYODHYA",
    (9, "BHADOHISANTRAVIDASNAGAR"): "BHADOHI",
    (9, "BULANDSHAHAR"): "BULANDSHAHR",
    (9, "GAUTAMBUDDHNAGAR"): "GAUTAMBUDDHANAGAR",
    (9, "LAKHIMPURKHERI"): "KHERI",
    (9, "MAHRAJGANJ"): "MAHARAJGANJ",
    (9, "SANTKABIRNAGAR"): "SANTKABEERNAGAR",
    (9, "SHRAWASTI"): "SHRAVASTI",
    (19, "DAKSHINDINAJPUR"): "DINAJPURDAKSHIN",
    (19, "MALDA"): "MALDAH",
    (19, "NORTH24PARGANAS"): "24PARAGANASNORTH",
    (19, "PASCHIMMEDINIPUR"): "MEDINIPURWEST",
    (19, "PASCHIMMEDINIPURWESTMEDINIPUR"): "MEDINIPURWEST",
    (19, "PURBAMEDINIPUR"): "MEDINIPUREAST",
    (19, "PURBAMEDINIPUREASTMEDINIPUR"): "MEDINIPUREAST",
    (19, "SOUTH24PARGANAS"): "24PARAGANASSOUTH",
    (19, "UTTARDINAJPUR"): "DINAJPURUTTAR",
    (19, "UTTARDINAJPURNORTHDINAJPUR"): "DINAJPURUTTAR",
}

STATES = {
    "AANDNISLAND": "ANDAMANANDNICOBAR",
    "ANDAMANANDNICOBARISLANDS": "ANDAMANANDNICOBAR",
    "UTOFDNHANDDD": "DADRANAGARHAVELIDAMANANDDIU",
    "DADRAANDNAGARHAVELIANDDAMANANDDIU": "DADRANAGARHAVELIDAMANANDDIU",
}


def normal(text):
    return re.sub("[^A-Z0-9]", "", str(text).upper().replace("&", "AND"))


def state_name(label):
    name = normal(label.removesuffix(" (UT)"))
    return STATES.get(name, name)


def tables(path):
    with pdfplumber.open(path) as doc:
        for page in doc.pages:
            for table in page.extract_tables():
                for row in table:
                    yield [" ".join((cell or "").split()) for cell in row]
            page.close()


def link(source, table):
    areas = districts(source)
    states = dict(zip(areas.stname.map(normal), areas.state_lgd))
    lookup = {(int(row.state_lgd), normal(row.dtname)): int(row.dist_lgd)
              for row in areas.itertuples()}
    assert len(lookup) == len(areas)
    # The reference polygons predate these splits or contain retired districts.
    # Keep the source totals in the CSV without assigning the old footprints.
    changed = {
        12: {"EASTKAMENG", "WESTKAMENG", "LOWERSUBANSIRI"},
        23: {"REWA", "SATNA", "CHHINDWARA"},
        13: {"PHEK"},
        8: {"JAIPUR", "JODHPUR", "AJMER", "TONK", "BHILWARA", "SIKAR", "JHUNJHUNU",
            "JALORE", "GANGANAGAR", "SAWAIMADHOPUR", "KARAULI", "ALWAR"},
    }
    matches = []
    for row in table.itertuples():
        state = int(states[state_name(row.state)])
        label = normal(row.district)
        name = SPELLINGS.get((state, label), label)
        code = lookup.get((state, name))
        status = "spelling" if name != label else "name"
        if name in changed.get(state, set()):
            code, status = None, "boundary_change"
        elif code is None:
            status = "ambiguous" if label == "RAIGARHBILAIGARH" else "no_polygon"
        matches.append((state, code, status))
    table[["state_lgd", "dist_lgd", "match"]] = pd.DataFrame(matches, index=table.index)
    table["dist_lgd"] = table.dist_lgd.astype("Int64")
    print(table.match.value_counts().to_dict())
    return areas[["state_lgd", "dist_lgd", "dtname", "repaired", "geometry"]]
