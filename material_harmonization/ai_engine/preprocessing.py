import re
from typing import Dict

ABBREVIATION_MAP: Dict[str, str] = {
    'ss': 'stainless steel',
    'cs': 'carbon steel',
    'ms': 'mild steel',
    'ci': 'cast iron',
    'di': 'ductile iron',
    'gi': 'galvanized iron',
    'al': 'aluminium',
    'cu': 'copper',
    'brz': 'bronze',
    'brs': 'brass',
    'hex': 'hexagonal',
    'hd': 'head',
    'blt': 'bolt',
    'scr': 'screw',
    'scrw': 'screw',
    'wshr': 'washer',
    'vlv': 'valve',
    'pmp': 'pump',
    'cntrfgl': 'centrifugal',
    'cent': 'centrifugal',
    'submr': 'submersible',
    'flg': 'flange',
    'flgd': 'flanged',
    'gskt': 'gasket',
    'gsk': 'gasket',
    'brg': 'bearing',
    'mtr': 'motor',
    'cmpr': 'compressor',
    'dia': 'diameter',
    'diam': 'diameter',
    'thk': 'thickness',
    'lg': 'length',
    'sch': 'schedule',
    'cl': 'class',
    'cls': 'class',
    'nb': 'nominal bore',
    'dn': 'nominal diameter',
    'nos': 'ea',
    'pcs': 'ea',
}

SPELLING_VARIATIONS: Dict[str, str] = {
    'aluminum': 'aluminium',
    'stainles': 'stainless',
    'hexogonal': 'hexagonal',
    'centrifugel': 'centrifugal',
    'flang': 'flange',
    'gaskit': 'gasket',
    'millimeter': 'mm',
    'millimeters': 'mm',
    'millimetre': 'mm',
    'millimetres': 'mm',
    'meter': 'm',
    'meters': 'm',
    'metre': 'm',
    'metres': 'm',
    'kilowatt': 'kw',
    'kilowatts': 'kw',
    'kilogram': 'kg',
    'kilograms': 'kg',
    'volt': 'v',
    'volts': 'v',
}


def normalize_uom(uom: str) -> str:
    if not uom:
        return 'EA'
    u = uom.strip().upper()
    mapping = {
        'NOS': 'EA',
        'NO': 'EA',
        'PCS': 'EA',
        'PC': 'EA',
        'UNIT': 'EA',
        'UNITS': 'EA',
        'MTR': 'M',
        'MTRS': 'M',
        'METER': 'M',
        'METERS': 'M',
        'KGS': 'KG',
        'SETS': 'SET',
    }
    return mapping.get(u, u)


def preprocess_description(text: str) -> str:
    """
    Normalizes raw CPSE material descriptions:
    - Converts to lowercase
    - Normalizes dimensions (e.g. '10 mm x 50 mm' -> '10mm x 50mm', 'm10 x 50' -> 'm10x50')
    - Handles spelling variations & expands abbreviations
    - Preserves meaningful technical values (grades, dimensions, standards)
    """
    if not text:
        return ''

    s = text.lower().strip()

    # Standardize 's.s.' or 's.s' -> 'ss'
    s = re.sub(r'\bs\.s\.?\b', 'ss', s)
    # Separate attached stainless steel grade like ss304 -> ss 304, ss316l -> ss 316l
    s = re.sub(r'\bss(\d{3}[a-z]?)\b', r'ss \1', s)

    # Normalize metric thread + length patterns: m10 x 50 -> m10x50, m10 * 50 -> m10x50
    s = re.sub(r'\b(m\d+(?:\.\d+)?)\s*[x\*]\s*(\d+(?:\.\d+)?)\s*(?:mm)?\b', r'\1x\2', s)

    # Normalize generic numeric dimension pairs: 10 mm x 50 mm -> 10x50 mm
    s = re.sub(r'\b(\d+(?:\.\d+)?)\s*(?:mm)?\s*[x\*]\s*(\d+(?:\.\d+)?)\s*(?:mm)?\b', r'\1x\2', s)

    # Remove unnecessary special characters while preserving alphanumeric, '/', '.', '-', '#'
    s = re.sub(r'[,;:_()\[\]{}"\']+', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()

    tokens = s.split()
    out_tokens = []
    for tok in tokens:
        if tok in SPELLING_VARIATIONS:
            tok = SPELLING_VARIATIONS[tok]
        if tok in ABBREVIATION_MAP:
            out_tokens.append(ABBREVIATION_MAP[tok])
        else:
            out_tokens.append(tok)

    normalized = ' '.join(out_tokens)
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    return normalized

