"""Build conservative, reproducible GIS derivatives without changing source files.

Inputs are the mirrored election files and the boundary editions in this catalog.
Only unique state/seat keys with independently agreeing names are joined. Unknown
vintages and unmatched names remain in a separate CSV, never a guessed polygon.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely

ROOT = Path(__file__).resolve().parents[1]
SANGHA_SOURCE = 'https://ceo.sikkim.gov.in/Home/ElectionLinkDesc?EID=10013'


def norm(value):
    return re.sub(r'[^a-z0-9]', '', str(value).lower())


STATE_ALIASES = {
    'chattisgarh': 'chhattisgarh', 'uttarkhand': 'uttarakhand',
    'orissa': 'odisha', 'tamilnadu': 'tamilnadu', 'uttaranchal': 'uttarakhand',
    'pondicherry': 'puducherry', 'andamannicobarislands': 'andamannicobar',
    'andamanandnicobarislands': 'andamannicobar', 'andamanandnicobar': 'andamannicobar',
    'jammuandkashmir': 'jammukashmir', 'nctofdelhi': 'delhi',
    'nationalcapitalterritoryofdelhi': 'delhi',
    'dadraandnagarhaveli': 'dadranagarhaveli', 'damananddiu': 'damandiu',
    'dadraandnagarhavelianddamananddiu': 'mergedut',
    'dadranagarhavelianddamandiu': 'mergedut', 'dadranagarhavelidamandiu': 'mergedut',
}


def state(value):
    return STATE_ALIASES.get(norm(value), norm(value))


def seat_name(value):
    # Reservation labels are not part of the constituency name.
    return norm(re.sub(r'\s*\((?:S\.?\s*[CT]\.?|GEN|ex\s+[^)]*)\)\s*', '', str(value), flags=re.I))


def is_nonterritorial(row):
    return (row['level'] == 'AC' and state(row['state']) == 'sikkim'
            and pd.notna(row['seat_no']) and float(row['seat_no']) == 32
            and seat_name(row['constituency']) == 'sangha')


# Reviewed spelling variants, scoped by state. No fuzzy matching is performed.
SEAT_ALIASES = {
    'andamannicobar': {'andamannicobarislands':'andamannicobar'},
    'andhrapradesh': {'ananthapur':'anantapur','kurnoolu':'kurnool',
                     'narsaraopet':'narasaraopet','thirupathi':'tirupati'},
    'assam': {'guwahati':'gauhati','bihali':'behali'}, 'bihar': {'patliputra':'pataliputra'},
    'mergedut': {'dadarnagarhaveli':'dadranagarhaveli'},
    'dadranagarhaveli': {'dadraandnagarhaveli':'dadranagarhaveli','dadarnagarhaveli':'dadranagarhaveli'},
    'maharashtra': {'hatkanangale':'hatkanangle','dhamangaonrailway':'dhamamgaonrailway'},
    'jammukashmir': {'channapora':'chanapora'},
    'telangana': {'secundrabad':'secunderabad','chelvella':'chevella'},
    'puducherry': {'puducherry':'pondicherry'},
    'uttarpradesh': {'baharaich':'bahraich'}, 'uttarakhand': {'haridwar':'hardwar'},
}

# Assembly spelling and translated direction variants reviewed against the
# numbered source rows and the matching 2014 boundary records.
ASSEMBLY_VARIANTS = {
    'madhyapradesh': [('Sumawali','Sumaoli'),('Bhitarwar','Bhitrwar'),('Dabra','Dabara'),
        ('Chachoura','Chachoda'),('Naryoli','Naryawali'),('Gunnaor','Gunnour'),
        ('Singrauli','Singarouli'),('Dhauhani','Dhouhani'),('Kotma','Kotama'),
        ('Pushprajgarh','Pusprajgarh'),('Manpur','Manapur'),('Barwara','Badwara'),
        ('Murwara','Mudwara'),('Jabalpur Purba','Jabalpur East'),('Jabalpur Uttar','Jabalpur North'),
        ('Jabalpur Paschim','Jabalpur West'),('Lakhnadon','Lakhanadon'),('Saunsar','Sausar'),
        ('Parasia','Parasiya'),('Ghoradongri','Ghodadongri'),('Bhopal Dakshin-Paschim','Bhopal Dakshina-Pashchim'),
        ('Bagali','Bagli'),('Badwah','Badwaha'),('Sendhawa','Sendhwa'),('Badwani','Barwani'),
        ('Nagada-Khachrod','Nagada-Khacharod'),('Ujjain Uttar','Ujjain North'),
        ('Ujjain Dakshin','Ujjain South'),('Alot','Alote')],
    'chhattisgarh': [('Raipur Rural','Raipur City Gramin'),('Dondi Lohara','Dondi Lahara'),
        ('Durg Rural','Durg Gramin'),('Nawagarh','Navagarh'),('Mohla-Manpur','Mohala-Manpur'),
        ('Narayanpur','Narainpur'),('Dantewada','Dantewara')],
    'andhrapradesh': [('Kukatpalle','Kukatpally'),('Maheswaram','Maheshwaram'),
        ('Vicarabad','Vikarabad'),('Nampally','Nampalli'),('Miryalaguda','Miryalguda'),
        ('Thungathurthi','Thungathurthy'),('Waradhanapet','Wardhanapet'),('Sathupalle','Sathupalli'),
        ('Bhimili','Bhimli'),('Madugula','V.Madugula'),('Anakapalle','Anakapalli'),
        ('Yelamanchili','Elamanchili'),('Payakaraopet','Payakaraopeta'),
        ('Rajahmundry Rural','Rajamundry Rural'),('Ungutur','Unguturu'),
        ('Vijayawada West','Vijaywada West'),('Sattenapalle','Sattenpalli'),
        ('Gurajala','Gurazala'),('Tadpatri','Tadipatri')],
    'haryana': [('Kalanwali','Kalawali'),('Ballabgarh','Ballabhgarh')],
    'jharkhand': [('Litipara','Littipara'),('Pakaur','Pakur'),('Sikaripara','Shikaripara'),
        ('Chandankiyari','Chandankyari'),('Seraikella','Saraikella'),('Majhgaon','Majhganon'),
        ('Kharsawan','Kharasawan'),('Chhatarpur','Chattarpur')],
    'maharashtra': [('Deolali','Devlali'),('Sangole','Sangola'),('Jat','Jath')],
    'odisha': [('Rajgangpur','Rajgangapur'),('Barachana','Barchana'),('Umerkote','Umarkote'),
        ('Dharamgarh','Dharmgarh'),('Balikuda-Erasama','Balikuda-Ersama'),
        ('Brahmagiri','Bramhagiri'),('Bhubaneswar Central','Bhubaneswar Central Madhya'),
        ('Bhubaneswar North','Bhubaneswar North Uttar'),('Kabisuryanagar','Kabisuryangar'),('Lakshmipur','Laxmipur')],
    'arunachalpradesh': [('Pakke-Kasang','Pakke Kessang'),('Damporijo','Dumporijo'),
        ('Mechuka','Mechukha'),('Bordumsa-Diyun','Bordumsa-Diyum')],
    'sikkim': [('Yuksom-Tashiding','Yoksam-Tashiding'),('Soreng-Chakung','Soreong-Chakung')],
    'bihar': [('Bochahan','Bochaha'),('Daraunda','Daraundha'),('Dhoraiya','Dhauraiya'),
        ('Jehanabad','Jahanabad'),('Makhdumpur','Makhadumapur')],
    'kerala': [('Thiruvambadi','Thiruvambady'),('Ernad','Eranad'),('Vallikunnu','Vallikkunnu'),
        ('Ottappalam','Ottapalam'),('Mannarkkad','Mannarkad'),('Nemmara','Nenmara'),
        ('Irinjalakuda','Irinjalakkuda'),('Pudukkad','Puthukkad'),('Chalakudy','Chalakkudy'),
        ('Ambalappuzha','Ambalapuzha'),('Mavelikkara','Mavelikara'),('Chathannoor','Chathannur'),
        ('Kazhakootam','Kazhakkootam'),('Kazhakoottam','KazhakkootTam')],
    'westbengal': [('Manikchak','Manickchak'),('Baisnabnagar','Baishnabnagar'),
        ('Bhagabangola','Bhagawangola'),('Bagda','Bagdah'),('Bangaon Uttar','Bongaon Uttar'),
        ('Bangaon Dakshin','Bongaon Dakshin'),('Satgachhia','Satgachia'),('Bhangar','Bhangore'),
        ('Tollyganj','Tollygunj'),('Kashipur-Belgachhia','Kashipur-Belgachia'),
        ('Chandannagar','Chandannagore'),('Arambag','Arambagh'),('Katulpur','Kotulpur'),
        ('Indus','Indas'),('Barabani','Barbani')],
    'uttarakhand': [('Manglore','Manglaur')],
    'tamilnadu': [('Tiruppattur','Tirupattur'),('Palacodu','Palacode'),
        ('Pappireddipatti','Pappireddippatti'),('Viluppuram','Villupuram'),
        ('Vriddhachalam','Vridhachalam'),('Colachal','Colachel')],
    'uttarpradesh': [('Suar Tanda','Suar'),('Sisamau','Sishamau'),('Dudhi','Duddhi')],
}
for _state, _pairs in ASSEMBLY_VARIANTS.items():
    SEAT_ALIASES.setdefault(_state, {}).update({norm(a):norm(b) for a,b in _pairs})


def comparable_name(st, value):
    n = seat_name(value)
    return SEAT_ALIASES.get(st, {}).get(n, n)


def polygonal(geometry):
    if geometry is None or geometry.is_empty:
        return None
    fixed = shapely.make_valid(geometry) if not geometry.is_valid else geometry
    if fixed.geom_type == 'Polygon':
        return shapely.MultiPolygon([fixed])
    if fixed.geom_type == 'MultiPolygon':
        return fixed
    parts = [polygonal(part) for part in getattr(fixed, 'geoms', [])]
    parts = [part for part in parts if part is not None]
    return polygonal(shapely.union_all(parts)) if parts else None


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


class Boundaries:
    def __init__(self, paths, reviewed_path=ROOT/'data/electoral/results/verified-joins.csv'):
        self.rows = []
        self.name_variants = {}
        self.reviewed = {}
        if reviewed_path is not None and Path(reviewed_path).exists():
            reviews = pd.read_csv(reviewed_path, keep_default_na=False)
            assert not reviews.duplicated(['source_file','source_row']).any()
            self.reviewed = {(r['source_file'],int(r['source_row'])):r for r in reviews.to_dict('records')}
        self.input_hashes = {}
        self.repairs = {}
        for edition, path in paths.items():
            path = Path(path)
            self.input_hashes[edition] = {'filename': path.name, 'sha256': digest(path)}
            if path.suffix == '.shp':
                self.input_hashes[edition]['sidecars'] = {
                    p.name: digest(p) for p in sorted(path.parent.glob(path.stem + '.*'))
                    if p.suffix in {'.shx', '.dbf', '.prj', '.cpg'}
                }
            frame = gpd.read_parquet(path) if path.suffix == '.parquet' else gpd.read_file(path)
            frame = frame.to_crs(4326)
            if 'is_constituency' in frame:
                frame = frame[frame.is_constituency]
            self.repairs[edition] = int((~frame.geometry.is_valid).sum())
            if edition == 'pc-wb2014':
                frame = frame[frame.state.map(state).eq('westbengal') & frame.pc.isin([1,2,3])]
                self.repairs[edition] = int((~frame.geometry.is_valid).sum())
            if edition == 'ac-datameet':
                # Only independently reviewed post-2008 states may fill missing
                # Susewind seats. Multipart rows must agree on their name.
                frame = frame[frame.ST_NAME.map(state).isin({
                    'andhrapradesh','karnataka','odisha','puducherry',
                    'uttarakhand','uttarpradesh','westbengal','gujarat'}) & frame.AC_NO.gt(0)].copy()
                frame['state'] = frame.ST_NAME.map(state)
                frame['name_key'] = frame.AC_NAME.map(seat_name)
                agreed = frame.groupby(['state','AC_NO']).name_key.transform('nunique').eq(1)
                frame = frame[agreed].copy()
                self.repairs[edition] = int((~frame.geometry.is_valid).sum())
                frame.geometry = frame.geometry.map(polygonal)
                frame = frame.dissolve(by=['state','AC_NO'], as_index=False)
            old_states = frame.groupby('ST_CODE').State.agg(lambda s: s.mode().iloc[0]).to_dict() if edition == 'ac-pre2008' else {}
            for _, row in frame.iterrows():
                if edition == 'pc-2024':
                    st, number, name = row.state_ut_name, row.ls_seat_code, row.ls_seat_name
                elif edition == 'pc-2019':
                    st, number, name = row.ST_NAME, row.PC_CODE, row.PC_NAME
                elif edition == 'pc-wb2014':
                    st, number, name = row.state, row.pc, row.pc_name
                elif edition in {'pc-pre2008', 'pc-pre2000', 'pc-post2000'}:
                    st, number, name = row.state, row.pc, row.pc_name
                elif edition == 'ac-2014':
                    st, number, name = row.state, row.ac, row.ac_name
                elif edition == 'ac-datameet':
                    st, number, name = row.state, row.AC_NO, row.AC_NAME
                elif edition == 'ac-pre2008':
                    st, number, name = old_states[row.ST_CODE], row.AC_NO, row.AC_NAME
                elif edition == 'ac-jk2022':
                    st, number, name = 'Jammu & Kashmir', row.seat_id, row.seat_name_en
                elif edition == 'ac-sikkim2024':
                    st, number, name = 'Sikkim', row.ac_num, row.ac_name
                elif edition in {'ac-assam2023', 'ac-wb2016'}:
                    st, number, name = row.ST_NAME, row.AC_NO, row.AC_NAME
                else:
                    raise ValueError(edition)
                number = int(number)
                if edition in {'pc-pre2008', 'pc-pre2000', 'pc-post2000', 'ac-assam2023', 'ac-wb2016'}:
                    self.name_variants[(edition, state(st), number)] = {
                        seat_name(n) for n in str(row.get('name_variants', '')).split('|') if n}
                if state(st) == 'sikkim' and edition.startswith('ac-') and number == 32:
                    continue  # Sangha is a non-territorial constituency.
                geom = polygonal(row.geometry)
                if geom is None or not geom.is_valid:
                    raise ValueError(f'Unusable geometry: {edition} {st} {number}')
                x0, y0, x1, y1 = geom.bounds
                if not (60 < x0 < x1 < 100 and 0 < y0 < y1 < 40):
                    raise ValueError(f'Out-of-region geometry: {edition} {st} {number}')
                self.rows.append(dict(boundary_id=f'{edition}:{state(st)}:{number}',
                    boundary_edition=edition, boundary_state=state(st), boundary_seat=number,
                    boundary_name=str(name).strip(), geometry=geom))
        self.frame = gpd.GeoDataFrame(self.rows, crs=4326)
        if self.frame.boundary_id.duplicated().any():
            raise ValueError('Non-unique boundary IDs')
        self.lookup = {(r['boundary_edition'], r['boundary_state'], r['boundary_seat']): r for r in self.rows}
        self.historical_ac = {}
        identities = ROOT/'data/electoral/results/historical-reorganisation-ac-crosswalk.csv'
        if identities.exists():
            for r in pd.read_csv(identities, keep_default_na=False).to_dict('records'):
                key = ('ac-pre2008', r['source_state'], int(r['source_ac_no']))
                boundary = self.lookup.get(key)
                if boundary is None:
                    continue
                if boundary['boundary_name'] != r['source_ac_name']:
                    raise ValueError(f'Reviewed assembly identity differs: {key}')
                self.name_variants.setdefault(key, set()).add(seat_name(r['official_ac_name']))
                self.historical_ac[(r['historical_state'], int(r['historical_ac']))] = boundary
        aliases = ROOT/'data/electoral/results/historical-ac-name-evidence.csv'
        if aliases.exists():
            for r in pd.read_csv(aliases, keep_default_na=False).to_dict('records'):
                key = (r['boundary_edition'], r['state'], int(r['seat_no']))
                boundary = self.lookup.get(key)
                if boundary is None:
                    continue
                if boundary['boundary_name'] != r['boundary_name']:
                    raise ValueError(f'Reviewed boundary spelling differs: {key}')
                self.name_variants.setdefault(key, set()).add(seat_name(r['verified_name']))
        self.by_name = {}
        for r in self.rows:
            key = (r['boundary_edition'], r['boundary_state'], comparable_name(r['boundary_state'], r['boundary_name']))
            self.by_name.setdefault(key, []).append(r)

    def match(self, r):
        st, year, level = state(r['state']), float(r['year']), r['level']
        number = int(r['seat_no']) if pd.notna(r['seat_no']) else None
        if level == 'AC' and st == 'sikkim' and number == 32:
            return None, ('non-territorial constituency' if is_nonterritorial(r)
                          else 'Sangha seat number and constituency name disagree')
        delim = r.get('delim_id')
        if level == 'PC':
            if year >= 2024:
                edition = 'pc-2024'
            elif year >= 2009 and (pd.isna(delim) or float(delim) >= 4):
                edition = 'pc-2019'
            elif 1977 <= year < 2009 and (pd.isna(delim) or float(delim) == 3):
                edition = 'pc-pre2008'
                if st in {'bihar','madhyapradesh','uttarpradesh','jharkhand','chhattisgarh'}:
                    if 2000 <= year < 2001:
                        return None, '2000 parliamentary reorganisation transition requires a verified election date'
                    edition = 'pc-pre2000' if year < 2000 else 'pc-post2000'
            else:
                return None, 'no verified parliamentary boundary edition for this election'
            if st == 'jammukashmir' and 2022 <= year < 2024:
                return None, 'boundary transition requires review'
            if st == 'westbengal' and 2009 <= year < 2016 and number in {1,2,3}:
                edition = 'pc-wb2014'
        else:
            if st == 'jammukashmir' and year >= 2024:
                edition = 'ac-jk2022'
            elif st == 'assam' and year == 2024 and number in {11,31,32,77,88} and delim == 4:
                # ECI/PN/150/2024 explicitly uses pre-delimitation ACs.
                edition = 'ac-2014'
            elif st == 'assam' and year >= 2023:
                if year >= 2026 and delim == 5:
                    edition = 'ac-assam2023'
                else:
                    return None, 'Assam election must identify the compatible boundary framework'
            elif st == 'westbengal' and year >= 2016 and number in {1,5,6,7,8,9}:
                if pd.isna(delim) or delim == 4:
                    edition = 'ac-wb2016'
                else:
                    return None, 'West Bengal election has an incompatible delimitation ID'
            elif st == 'sikkim' and year >= 2024:
                edition = 'ac-sikkim2024'
            elif pd.notna(delim):
                if float(delim) == 4:
                    edition = 'ac-2014'
                elif float(delim) == 3:
                    edition = 'ac-pre2008'
                else:
                    return None, 'no verified assembly boundary edition for this delimitation'
            else:
                # Bhavnani has no delimitation ID. Use the first general election
                # held under the 2008 orders, with separate retained arrangements.
                first = {'karnataka': 2008, 'madhyapradesh': 2008, 'chhattisgarh': 2008,
                         'rajasthan': 2008, 'delhi': 2008, 'mizoram': 2008,
                         'bihar': 2010, 'tamilnadu': 2011, 'kerala': 2011,
                         'puducherry': 2011, 'westbengal': 2011,
                         'punjab': 2012, 'uttarpradesh': 2012, 'uttarakhand': 2012,
                         'goa': 2012, 'gujarat': 2012, 'himachalpradesh': 2012,
                         'tripura': 2013, 'meghalaya': 2013}.get(st, 2009)
                edition = 'ac-2014' if year >= first else 'ac-pre2008'
            if edition == 'ac-pre2008':
                if year < 1977:
                    return None, 'historical state reorganisation or boundary vintage not verified'
                if (st == 'jammukashmir' and year < 1996) or (st == 'delhi' and year < 1993) or (st == 'arunachalpradesh' and year < 1990) or (st == 'mizoram' and year < 1989):
                    return None, 'earlier state-specific delimitation not represented'
        lookup_st, lookup_no = st, number
        corrected_seat = False
        historical_code_correction = (
            edition == 'pc-pre2008' and st == 'maharashtra' and year == 1981
            and number == 51 and r.get('source_file') == 'All_States_GE.csv.gz'
            and r.get('source_row') == 81507 and r.get('Poll_No') == 1
            and seat_name(r['constituency']) == 'nandrbar'
            and norm(r.get('candidate')) == 'gmhodlya' and r.get('party') == 'INC'
            and r.get('votes') == 188550)
        if historical_code_correction:
            # ECI 1976 schedule XIII identifies Nandurbar as PC 15, not 51.
            # The original number/name and result values remain in the output.
            lookup_no = 15
        if edition == 'ac-pre2008' and st == 'madhyapradesh' and year < 2000 and number is not None:
            # Madhya Pradesh Reorganisation Act 2000, Second Schedule.
            if 87 <= number <= 176:
                lookup_st, lookup_no = 'chhattisgarh', number - 86
            elif number >= 177:
                lookup_no = number - 90
        if edition == 'ac-pre2008' and st == 'bihar' and year <= 2000 and number is not None:
            # Bihar Reorganisation Act 2000, Second Schedule: old 147..164
            # and 262..324 form Jharkhand; the remaining 243 seats are retained.
            if 147 <= number <= 164:
                lookup_st, lookup_no = 'jharkhand', number - 146
            elif 262 <= number <= 324:
                lookup_st, lookup_no = 'jharkhand', number - 243
            elif 165 <= number <= 261:
                lookup_no = number - 18
        if edition == 'ac-pre2008' and st == 'uttarpradesh' and year < 2002 and number is not None:
            # The 2000 Act, Second Schedule, retains old ACs 17..419.
            # Their successor-state numbering is 1..403. The 22 transferred
            # seats cannot use Uttaranchal's subsequently redrawn 70-seat map.
            if not 17 <= number <= 419:
                return None, 'pre-2002 hill constituency geometry not available'
            lookup_no = number - 16
        if edition == 'ac-2014':
            if st == 'telangana':
                lookup_st = 'andhrapradesh'
            elif st == 'andhrapradesh' and year >= 2014 and number is not None and not r.get('undivided_ap', False):
                # The result tables use the successor state's 1..175 numbering.
                lookup_no = number + 119
            if (st == 'andhrapradesh' and year == 2015 and number == 48
                    and r.get('source_file') == 'All_States_AE.csv.gz'
                    and r.get('Poll_No') == 1 and seat_name(r['constituency']) == 'tirupati'):
                # The published 2015 by-election was for successor AC 167.
                # TCPD records the older 48 code. Susewind retains 167+119.
                lookup_no, corrected_seat = 286, True
        if edition == 'pc-2019' and st == 'andhrapradesh' and number is not None:
            if year < 2014 or r.get('undivided_ap', False):
                lookup_st = 'telangana' if number <= 17 else 'andhrapradesh'
            else:
                # DataMeet retains undivided AP numbers 18..42 for Andhra.
                lookup_no = number + 17
        if edition == 'pc-2024' and st in {'dadranagarhaveli', 'damandiu'}:
            lookup_st = 'mergedut'
            lookup_no = 2 if st == 'dadranagarhaveli' else 1
        if edition == 'pc-2019' and st == 'mergedut' and 2021 <= year < 2024 and number in {1,2}:
            # ECI's 2024 schedule confirms the retained 2008 extents after the
            # UT merger. The 2021 DNH by-election uses the successor code 2.
            lookup_st = 'damandiu' if number == 1 else 'dadranagarhaveli'
            lookup_no = 1
        row = self.lookup.get((edition, lookup_st, lookup_no)) if lookup_no is not None else None
        if edition == 'ac-pre2008' and (st, lookup_st) in {
            ('bihar','jharkhand'),('madhyapradesh','chhattisgarh')
        }:
            # Transferred seats were also reordered within the new state.
            # The Act identifies their membership; require a unique, exact
            # reviewed name within that successor state's retained geometry.
            candidates = self.by_name.get((edition, lookup_st, comparable_name(lookup_st, r['constituency'])), [])
            if len(candidates) == 1:
                row = candidates[0]
        historical_numbering = edition == 'ac-pre2008' and (
            (st == 'bihar' and year <= 2000) or
            (st == 'madhyapradesh' and year < 2000) or
            (st == 'uttarpradesh' and year < 2002))
        if historical_numbering:
            verified = getattr(self, 'historical_ac', {}).get((st, number))
            if verified:
                row = verified
                lookup_st, lookup_no = row['boundary_state'], row['boundary_seat']
        if row is None and edition == 'ac-2014':
            row = self.lookup.get(('ac-datameet', lookup_st, lookup_no))
        if number is None:
            matches = self.by_name.get((edition, lookup_st, comparable_name(lookup_st, r['constituency'])), [])
            row = matches[0] if len(matches) == 1 else None
        if row is None:
            return None, 'boundary key absent'
        variants = getattr(self, 'name_variants', {}).get((edition, lookup_st, lookup_no), set())
        if (comparable_name(lookup_st, row['boundary_name']) != comparable_name(lookup_st, r['constituency'])
                and seat_name(r['constituency']) not in variants and not historical_code_correction):
            review = getattr(self, 'reviewed', {}).get((r.get('source_file'),r.get('source_row')))
            if review and review['boundary_id'] == row['boundary_id']:
                fields = ['state','year','level','seat_no','constituency','candidate','party','votes']
                if all(review[k] == r[k] for k in fields):
                    return row, 'matched numbered boundary; name corroborated by independent result archive'
            return None, f"name mismatch: boundary is {row['boundary_name']}"
        transfer = st != lookup_st and edition == 'ac-pre2008'
        return row, ('matched reviewed Nandurbar 1981 seat-number correction (51 to 15)' if historical_code_correction else
            'matched verified Tirupati 2015 seat-number correction' if corrected_seat else
            'matched statutory transfer and unique successor-state name' if transfer else
            'matched state, seat and name' if number is not None else 'matched unique state and name')


def winners(path, collection):
    """Keep every contest; do not select arbitrary winners for bad or tied votes."""
    bhavnani = path.suffix == '.dta'
    d = pd.read_stata(path, convert_categoricals=False) if bhavnani else pd.read_csv(path, low_memory=False)
    d['source_row'] = np.arange(1, len(d) + 1)
    if bhavnani:
        level = 'PC' if 'pc_no' in d else 'AC'
        prefix = level.lower()
        d = d.rename(columns={'st_name':'state', 'year':'year', f'{prefix}_no':'seat_no',
            f'{prefix}_name':'constituency', 'cand_name':'candidate', 'partyabbre':'party', 'totvotpoll':'votes'})
        keys = ['state', 'year', 'seat_no']
    else:
        level = 'PC' if path.name.startswith(('GE_', 'All_States_GE')) else 'AC'
        d = d.rename(columns={'State_Name':'state','Year':'year','Constituency_No':'seat_no',
            'Constituency_Name':'constituency','Candidate':'candidate','Party':'party','Votes':'votes','DelimID':'delim_id'})
        keys = ['state', 'year', 'month', 'Assembly_No', 'Poll_No', 'seat_no']
    d['votes'] = pd.to_numeric(d.votes, errors='coerce')
    d['nota'] = d.candidate.map(norm).isin({'nota','noneoftheabove'}) | d.party.map(norm).isin({'nota','noneoftheabove'})
    output = []
    for key, group in d.groupby(keys, dropna=False, sort=False):
        eligible = group[~group.nota]
        if eligible.empty:
            continue
        ranked = eligible.sort_values('votes', ascending=False, na_position='last')
        top = ranked.iloc[0]
        issue = ''
        correction = ''
        # Parliament's September 2019 Journal records A. Maharajan (DMK) as
        # Andipatti's elected member. The archive also has a date-string row
        # with the same votes; retain the genuine candidate's source row.
        if (collection == 'tcpd' and path.name == 'All_States_AE.csv.gz'
                and state(top['state']) == 'tamilnadu' and top.year == 2019
                and top.seat_no == 198 and top.Poll_No == 1):
            tied = eligible[eligible.votes.eq(87079)]
            if (len(tied) == 2 and set(tied.candidate) == {'07/03/22','MAHARAJAN.A'}
                    and tied.party.eq('DMK').all() and eligible.votes.max() == 87079
                    and eligible.votes.notna().all() and eligible.votes.ge(0).all()):
                top = tied[tied.candidate.eq('MAHARAJAN.A')].iloc[0]
                correction = 'Andipatti 2019: duplicate date-string candidate excluded; winner confirmed in Parliament Journal September 2019'
        # A source-declared uncontested candidate has no polled vote count.
        # Missing/zero votes alone do not prove an uncontested outcome.
        verified_bypoll = collection == 'in-rolls' and (
            state(top['state']), int(top.year), int(top.seat_no), norm(top.candidate), norm(top.party)
        ) in {
            ('arunachalpradesh',2023,1,'tseringlhamu','bjp'),
            ('sikkim',2024,7,'adityagolaytamang','skm'),
            ('sikkim',2024,11,'satishchandrarai','skm'),
        }
        unopposed = (len(eligible) == 1 and top.get('Position') == 1
            and top.get('N_Cand') == 1
            and ('uncontested' in str(top.candidate).lower() or verified_bypoll)
            and (pd.isna(top.votes) or top.votes == 0))
        if unopposed or correction:
            pass
        elif eligible.votes.isna().any() or (eligible.votes < 0).any():
            issue = 'contest has missing or negative candidate votes'
        elif (eligible.votes == top.votes).sum() != 1:
            issue = 'top-vote tie or duplicate candidate records'
        elif top.votes <= 0:
            issue = 'contest has no positive vote total'
        elif 'Position' in top and pd.notna(top.Position) and top.Position != 1:
            issue = 'source rank disagrees with highest candidate votes'
        row = {k: top[k] for k in keys}
        row.update(level=level, source_file=path.name, source_row=int(top.source_row),
            constituency=top.constituency, candidate=top.candidate, party=top.party,
            votes=None if issue else float(top.votes), result_issue=issue,
            result_status='verified_source_correction' if correction else 'unopposed' if unopposed else 'unresolved' if issue else 'highest_votes',
            result_note=correction,
            delim_id=top.get('delim_id', np.nan),
            undivided_ap=bool(state(top['state'])=='andhrapradesh' and (
                (bhavnani and top.year<=2014) or
                (collection=='tcpd' and level=='PC' and top.year<2019))))
        if issue:
            row['candidate'] = row['party'] = None
        output.append(row)
    return pd.DataFrame(output), {'source_rows':len(d), 'contests':len(output),
        'missing_votes':int(d.votes.isna().sum()), 'negative_votes':int((d.votes < 0).sum()),
        'source_declared_unopposed':sum(r['result_status']=='unopposed' for r in output),
        'contests_without_verified_winner':sum(bool(r['result_issue']) for r in output)}


def write_package(slug, rows, boundary, out, notes):
    folder = out / slug
    folder.mkdir(parents=True, exist_ok=True)
    matches, unmatched, unresolved, nonterritorial = [], [], [], []
    for r in rows.to_dict('records'):
        if is_nonterritorial(r):
            nonterritorial.append({**r, 'constituency_type': 'nonterritorial',
                'geometry_status': 'not_applicable_nonterritorial', 'boundary_id': None,
                'geography_source': SANGHA_SOURCE})
            continue
        b, reason = boundary.match(r)
        r['join_status'] = r.get('result_issue') or reason
        if b and not r.get('result_issue'):
            matches.append({**r, **b})
        else:
            if b:
                unresolved.append({**r, **b})
            unmatched.append(r)
    matched = gpd.GeoDataFrame(matches, crs=4326).sort_values(['boundary_id','year','source_file'])
    matched.insert(0, 'result_id', np.arange(1, len(matched)+1))
    matched.to_parquet(folder / 'winners.parquet', compression='zstd', row_group_size=512)
    unmatched_frame = pd.DataFrame(unmatched, columns=[*rows.columns, 'join_status'])
    unmatched_frame.to_csv(folder / 'unmatched.csv', index=False)
    nonterritorial_frame = pd.DataFrame(nonterritorial, columns=[*rows.columns,
        'constituency_type', 'geometry_status', 'boundary_id', 'geography_source'])
    nonterritorial_frame.to_csv(folder / 'nonterritorial-results.csv', index=False)
    # A single boundary layer and a registered spatial view avoid duplicating
    # large polygons for every historical election in the GeoPackage.
    unresolved_frame = gpd.GeoDataFrame(unresolved, columns=matched.columns.drop('result_id'), crs=4326)
    unresolved_frame.insert(0, 'unresolved_id', np.arange(1, len(unresolved_frame)+1))
    unresolved_frame.to_parquet(folder / 'unresolved-results.parquet', compression='zstd')
    used = boundary.frame[boundary.frame.boundary_id.isin(set(matched.boundary_id) | set(unresolved_frame.boundary_id))]
    gpkg = folder / 'election-results.gpkg'
    if gpkg.exists():
        gpkg.unlink()
    used.to_file(gpkg, layer='boundaries', driver='GPKG', index=False)
    if unresolved:
        unresolved_frame.to_file(gpkg, layer='unresolved_results', driver='GPKG', index=False)
        check = gpd.read_file(gpkg, layer='unresolved_results')
        assert len(check) == len(unresolved) and check.geometry.is_valid.all()
        assert check[['candidate','party','votes']].isna().all().all()
    attrs = pd.DataFrame(matched.drop(columns='geometry'))
    with sqlite3.connect(gpkg) as conn:
        attrs.to_sql('results', conn, index=False)
        conn.execute('CREATE UNIQUE INDEX result_id_index ON results(result_id)')
        conn.execute('CREATE INDEX result_boundary_index ON results(boundary_id)')
        conn.execute('CREATE UNIQUE INDEX boundary_key_index ON boundaries(boundary_id)')
        conn.execute('CREATE VIEW winners AS SELECT r.result_id AS fid, r.*, b.geom FROM results r JOIN boundaries b USING(boundary_id)')
        conn.execute("INSERT INTO gpkg_contents (table_name,data_type,identifier,description,srs_id,min_x,min_y,max_x,max_y) SELECT 'winners','features','winners','Election winners joined to compatible boundary editions',srs_id,min_x,min_y,max_x,max_y FROM gpkg_contents WHERE table_name='boundaries'")
        conn.execute("INSERT INTO gpkg_geometry_columns SELECT 'winners',column_name,geometry_type_name,srs_id,z,m FROM gpkg_geometry_columns WHERE table_name='boundaries'")
        conn.execute("INSERT INTO gpkg_contents (table_name,data_type,identifier,description) VALUES ('results','attributes','results','Winner attributes linked by boundary_id')")
        if nonterritorial:
            nonterritorial_frame.to_sql('nonterritorial_results', conn, index=False)
            conn.execute("INSERT INTO gpkg_contents (table_name,data_type,identifier,description) VALUES ('nonterritorial_results','attributes','nonterritorial_results','Non-territorial constituency results; geometry is not applicable')")
        if len(unmatched_frame):
            unmatched_frame.to_sql('unmatched', conn, index=False)
            conn.execute("INSERT INTO gpkg_contents (table_name,data_type,identifier,description) VALUES ('unmatched','attributes','unmatched','Unmapped contests with reasons')")
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    conn.close()
    # Verify both actual delivery formats through independent read paths.
    check = gpd.read_file(gpkg, layer='winners')
    assert len(check) == len(matched) and check.geometry.is_valid.all()
    assert check.result_id.is_unique and check.crs.to_epsg() == 4326
    check = gpd.read_parquet(folder / 'winners.parquet')
    assert len(check) == len(matched) and check.geometry.is_valid.all()
    assert not check.geometry.is_empty.any() and not check.geometry.isna().any()
    report = dict(collection=slug, total_contests=len(rows), mapped_winners=len(matched),
        territorial_contests=len(rows)-len(nonterritorial),
        nonterritorial_contests=len(nonterritorial),
        nonterritorial_winners=sum(not r.get('result_issue') for r in nonterritorial),
        territorial_contests_without_geometry=len(rows)-len(nonterritorial)-len(matched)-len(unresolved),
        unresolved_results_with_geometry=len(unresolved),
        contests_with_geometry=len(matched)+len(unresolved),
        contests_without_geometry=len(rows)-len(matched)-len(unresolved),
        unmatched_contests=len(unmatched), unique_boundaries=len(used), crs='EPSG:4326',
        invalid_output_geometries=0, boundary_inputs=boundary.input_hashes,
        source_geometry_repairs=boundary.repairs, source_audit=notes,
        mapped_by_source=matched.groupby('source_file').size().to_dict(),
        unmatched_reasons=unmatched_frame.join_status.value_counts().to_dict() if unmatched else {})
    (folder / 'audit.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, required=True, help='JSON mapping boundary edition IDs to local paths')
    p.add_argument('--source-dir', type=Path, default=ROOT/'.cache/electoral-results')
    p.add_argument('--output', type=Path, default=ROOT/'.cache/electoral-gis')
    p.add_argument('--collections', nargs='+', default=['in-rolls','eci','tcpd','bhavnani'])
    args = p.parse_args()
    b = Boundaries(json.loads(args.inputs.read_text(encoding='utf-8')))
    for slug in args.collections:
        print(f'Building {slug}', flush=True)
        notes, frames = {}, []
        if slug == 'eci':
            d = pd.read_csv(args.source_dir/slug/'eci-lok-sabha-2024-winners-542.csv')
            d['seat_no'], d['level'], d['result_issue'] = np.nan, 'PC', ''
            d['source_file'] = 'eci-lok-sabha-2024-winners-542.csv'
            d['source_row'] = np.arange(1, len(d)+1)
            frames.append(d)
        else:
            pattern = '*.dta' if slug == 'bhavnani' else '*.csv.gz'
            for path in sorted((args.source_dir/slug).glob(pattern)):
                frame, audit = winners(path, slug)
                frames.append(frame)
                notes[path.name] = audit
        report = write_package(slug, pd.concat(frames, ignore_index=True), b, args.output, notes)
        print({k:report[k] for k in ['collection','total_contests','mapped_winners','unmatched_contests']}, flush=True)


if __name__ == '__main__':
    main()
