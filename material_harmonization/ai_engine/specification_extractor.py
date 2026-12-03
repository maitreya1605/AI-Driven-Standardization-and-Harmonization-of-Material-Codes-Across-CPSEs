import re
from typing import Any, Dict, List, Tuple

CRITICAL_SPEC_KEYS = [
    'material_type',
    'grade',
    'dimension',
    'diameter',
    'length',
    'width',
    'thickness',
    'voltage',
    'power_rating',
    'pressure_rating',
    'standard_identifier',
]

KNOWN_MANUFACTURERS = [
    'SKF', 'FAG', 'TIMKEN', 'NSK', 'KIRLOSKAR', 'KSB', 'SIEMENS', 'ABB',
    'L&T', 'BHEL', 'AUDCO', 'FISHER', 'EMERSON', 'HAVELLS', 'POLYCAB',
]


def extract_specifications(text: str) -> Dict[str, Any]:
    """
    Extracts structured technical attributes from a material description.
    Never invents missing attributes.
    """
    if not text:
        return {}

    upper = text.upper()
    specs: Dict[str, Any] = {}

    # 1. Material type
    if re.search(r'\b(?:STAINLESS\s+STEEL|S\.?S\.?|SS\s*\d{3})\b', upper):
        specs['material_type'] = 'STAINLESS STEEL'
    elif re.search(r'\b(?:CARBON\s+STEEL|CS|A105|WCB)\b', upper):
        specs['material_type'] = 'CARBON STEEL'
    elif re.search(r'\b(?:MILD\s+STEEL|MS)\b', upper):
        specs['material_type'] = 'MILD STEEL'
    elif re.search(r'\b(?:CAST\s+IRON|CI)\b', upper):
        specs['material_type'] = 'CAST IRON'
    elif re.search(r'\b(?:DUCTILE\s+IRON|DI)\b', upper):
        specs['material_type'] = 'DUCTILE IRON'
    elif re.search(r'\b(?:ALUMINIUM|ALUMINUM)\b', upper):
        specs['material_type'] = 'ALUMINIUM'
    elif re.search(r'\b(?:COPPER|CU)\b', upper):
        specs['material_type'] = 'COPPER'
    elif re.search(r'\b(?:BRASS|BRS)\b', upper):
        specs['material_type'] = 'BRASS'
    elif re.search(r'\b(?:PTFE|TEFLON)\b', upper):
        specs['material_type'] = 'PTFE'

    # 2. Grade (e.g., 304, 316, 316L, A193 B7, A105, WCB, Gr 8.8)
    grade_match = re.search(
        r'\b(?:SS\s*|GRADE\s*|GR\.?\s*)?(304L?|316L?|310|321|A193\s*B\d+|A194\s*2H|A105|A216\s*WCB|WCB|8\.8|10\.9|12\.9)\b',
        upper,
    )
    if grade_match:
        specs['grade'] = re.sub(r'\s+', ' ', grade_match.group(1)).strip()

    # 3. Dimension / Diameter / Length
    dim_match = re.search(r'\bM(\d+(?:\.\d+)?)\s*[xX\*]\s*(\d+(?:\.\d+)?)\b', upper)
    if dim_match:
        d_val, l_val = dim_match.group(1), dim_match.group(2)
        specs['diameter'] = f"M{d_val}"
        specs['length'] = f"{l_val}mm"
        specs['dimension'] = f"M{d_val}x{l_val}"
    else:
        num_pair = re.search(
            r'\b(\d+(?:\.\d+)?)\s*(?:MM)?\s*[xX\*]\s*(\d+(?:\.\d+)?)\s*(?:MM)?\b',
            upper,
        )
        if num_pair:
            d_val, l_val = num_pair.group(1), num_pair.group(2)
            specs['diameter'] = f"{d_val}mm"
            specs['length'] = f"{l_val}mm"
            specs['dimension'] = f"{d_val}x{l_val}mm"
        else:
            m_only = re.search(r'\bM(\d+(?:\.\d+)?)\b', upper)
            if m_only:
                specs['diameter'] = f"M{m_only.group(1)}"
            else:
                inch_or_nb = re.search(r'\b(\d+(?:\/\d+)?(?:\.\d+)?)\s*(?:INCH|IN|"|NB|DN)\b', upper)
                if inch_or_nb:
                    specs['diameter'] = inch_or_nb.group(0).strip()

    # Thickness / Width
    thk_match = re.search(r'\b(\d+(?:\.\d+)?)\s*MM\s*THK\b', upper)
    if thk_match:
        specs['thickness'] = f"{thk_match.group(1)}mm"

    width_match = re.search(r'\bWIDTH\s*(\d+(?:\.\d+)?)\s*MM\b', upper)
    if width_match:
        specs['width'] = f"{width_match.group(1)}mm"

    # 4. Voltage
    volt_match = re.search(r'\b(\d+(?:\.\d+)?)\s*(KV|V|VOLTS?)\b', upper)
    if volt_match:
        unit = 'kV' if volt_match.group(2) == 'KV' else 'V'
        specs['voltage'] = f"{volt_match.group(1)}{unit}"

    # 5. Power rating
    pwr_match = re.search(r'\b(\d+(?:\.\d+)?)\s*(KW|HP|MW)\b', upper)
    if pwr_match:
        specs['power_rating'] = f"{pwr_match.group(1)} {pwr_match.group(2)}"

    # 6. Pressure rating
    prs_match = re.search(r'\b(?:CLASS|CL)\s*(\d+)\b|\b(\d+)\s*#\b|\bPN\s*(\d+)\b', upper)
    if prs_match:
        if prs_match.group(1):
            specs['pressure_rating'] = f"CLASS {prs_match.group(1)}"
        elif prs_match.group(2):
            specs['pressure_rating'] = f"CLASS {prs_match.group(2)}"
        elif prs_match.group(3):
            specs['pressure_rating'] = f"PN{prs_match.group(3)}"

    # 7. Standard identifier
    std_match = re.search(r'\b(DIN|ISO|ANSI|ASME|ASTM|IS|BS|API)\s*([A-Z0-9\.\-]+)\b', upper)
    if std_match:
        specs['standard_identifier'] = f"{std_match.group(1)} {std_match.group(2)}"

    # 8. Manufacturer
    for mfr in KNOWN_MANUFACTURERS:
        if re.search(rf'\b{re.escape(mfr)}\b', upper):
            specs['manufacturer'] = mfr
            break

    # 9. Model / Bearing number (e.g., 6205 2RS, 6308 ZZ)
    model_match = re.search(r'\b(\d{4}\s*(?:2RS|ZZ|Z)?)\b', upper)
    if model_match and 'BEARING' in upper or 'BRG' in upper:
        specs['model_number'] = re.sub(r'\s+', ' ', model_match.group(1)).strip()

    return specs


def _normalize_spec_val(key: str, val: Any) -> str:
    s = str(val).upper().strip()
    if key in ('diameter', 'dimension'):
        # Normalize '10MM' and 'M10' comparison carefully: keep 'M' vs numeric distinct,
        # but normalize '10X50MM' and 'M10X50' if needed
        s = s.replace(' ', '').replace('MM', '')
    else:
        s = re.sub(r'\s+', ' ', s)
    return s


def compare_specifications(spec_a: Dict[str, Any], spec_b: Dict[str, Any]) -> Tuple[float, List[str]]:
    """
    Compares two technical specification dictionaries.
    Returns (similarity_score in [0, 1], mismatch_reasons).
    Explicitly flags conflicting grades, sizes, voltages, or pressure ratings.
    """
    if not spec_a and not spec_b:
        return 0.5, []
    if not spec_a or not spec_b:
        return 0.3, ['One material is missing extracted technical specifications']

    mismatch_reasons: List[str] = []
    shared_keys = set(spec_a.keys()) & set(spec_b.keys())
    union_keys = set(spec_a.keys()) | set(spec_b.keys())

    if not shared_keys:
        return 0.25, []

    matches = 0
    for key in shared_keys:
        va = _normalize_spec_val(key, spec_a[key])
        vb = _normalize_spec_val(key, spec_b[key])

        # Special handling for M10 vs 10mm in diameter/dimension
        if key == 'diameter' and (va.lstrip('M') == vb.lstrip('M')):
            matches += 1
            continue
        if key == 'dimension' and (va.lstrip('M') == vb.lstrip('M')):
            matches += 1
            continue

        if va == vb:
            matches += 1
        elif key in CRITICAL_SPEC_KEYS:
            mismatch_reasons.append(f"Conflicting {key}: '{spec_a[key]}' vs '{spec_b[key]}'")

    base_jaccard = matches / max(len(union_keys), 1)
    # Apply strict penalty for any critical specification conflict
    if mismatch_reasons:
        penalty = min(0.85, 0.45 * len(mismatch_reasons))
        score = max(0.0, round(base_jaccard * (1.0 - penalty), 4))
    else:
        score = round(min(1.0, base_jaccard + 0.25 * (matches / len(shared_keys))), 4)

    return score, mismatch_reasons

