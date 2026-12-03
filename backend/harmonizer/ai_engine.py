import re
import math
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import DBSCAN

# Comprehensive dictionary of CPSE engineering & MRO abbreviations
CPSE_ABBREVIATIONS = {
    # Fasteners & Hardware
    "HEX": "HEXAGONAL",
    "HD": "HEAD",
    "HED": "HEAD",
    "SCR": "SCREW",
    "SCRW": "SCREW",
    "BLT": "BOLT",
    "NUT": "NUT",
    "WSHR": "WASHER",
    "WSH": "WASHER",
    "STUD": "STUD",
    "THR": "THREADED",
    "THRD": "THREADED",
    
    # Metals & Materials
    "SS": "STAINLESS STEEL",
    "CS": "CARBON STEEL",
    "MS": "MILD STEEL",
    "CI": "CAST IRON",
    "DI": "DUCTILE IRON",
    "BRZ": "BRONZE",
    "BRS": "BRASS",
    "AL": "ALUMINIUM",
    "CU": "COPPER",
    "GALV": "GALVANIZED",
    "GI": "GALVANIZED IRON",
    "PTFE": "TEFLON PTFE",
    "NBR": "NITRILE RUBBER",
    "EPDM": "EPDM RUBBER",
    "SS316": "STAINLESS STEEL 316",
    "SS304": "STAINLESS STEEL 304",
    "SS316L": "STAINLESS STEEL 316L",
    "A105": "CARBON STEEL ASTM A105",
    "WCB": "CAST STEEL ASTM A216 WCB",
    
    # Rotating & Fluid Equipment
    "PMP": "PUMP",
    "CNTRFGL": "CENTRIFUGAL",
    "CENT": "CENTRIFUGAL",
    "SUB": "SUBMERSIBLE",
    "SUBMR": "SUBMERSIBLE",
    "MTR": "MOTOR",
    "MOT": "MOTOR",
    "CMPR": "COMPRESSOR",
    "GEN": "GENERATOR",
    "BRG": "BEARING",
    "IMP": "IMPELLER",
    "CPLG": "COUPLING",
    
    # Piping & Valves
    "VLV": "VALVE",
    "FLG": "FLANGE",
    "GSK": "GASKET",
    "GSKT": "GASKET",
    "ELB": "ELBOW",
    "RED": "REDUCER",
    "TEE": "TEE",
    "NIP": "NIPPLE",
    "BBL": "BALL",
    "GT": "GATE",
    "CHK": "CHECK",
    "GLB": "GLOBE",
    "BTY": "BUTTERFLY",
    
    # Dimensions & Units
    "DIA": "DIAMETER",
    "DIAM": "DIAMETER",
    "OD": "OUTSIDE DIAMETER",
    "ID": "INSIDE DIAMETER",
    "THK": "THICKNESS",
    "TK": "THICKNESS",
    "LG": "LENGTH",
    "L": "LENGTH",
    "NB": "NOMINAL BORE",
    "DN": "NOMINAL DIAMETER",
    "SCH": "SCHEDULE",
    "CL": "CLASS",
    "CLS": "CLASS",
    "PN": "PRESSURE NOMINAL",
    "MM": "MILLIMETER",
    "MTR": "METER",
    "KGS": "KILOGRAM",
    "KG": "KILOGRAM",
    "KW": "KILOWATT",
    "HP": "HORSEPOWER",
    "RPM": "RPM",
    "CUM": "CUBIC METER",
    "M3": "CUBIC METER",
    "BAR": "BAR",
    "PSI": "PSI",
}

class MaterialNormalizer:
    """Preprocesses raw material descriptions from ERP systems"""
    
    @classmethod
    def clean_and_normalize(cls, text: str) -> str:
        if not text:
            return ""
        
        # 1. Uppercase & strip
        cleaned = text.upper().strip()
        
        # 2. Standardize dimension multipliers (e.g. 12 X 50, 12*50 -> 12X50)
        cleaned = re.sub(r'(\d+)\s*[\*xX]\s*(\d+)', r'\1X\2', cleaned)
        
        # 3. Clean special punctuation but retain essential symbols (X, -, #, /, .)
        cleaned = re.sub(r'[,;:_()\[\]{}\"\']+', ' ', cleaned)
        
        # 4. Tokenize and replace abbreviations
        tokens = cleaned.split()
        normalized_tokens = []
        for token in tokens:
            # Check direct match
            if token in CPSE_ABBREVIATIONS:
                normalized_tokens.append(CPSE_ABBREVIATIONS[token])
            else:
                # Check stripped punctuation token
                sub_tok = re.sub(r'[^A-Z0-9]', '', token)
                if sub_tok in CPSE_ABBREVIATIONS:
                    normalized_tokens.append(CPSE_ABBREVIATIONS[sub_tok])
                else:
                    normalized_tokens.append(token)
                    
        return " ".join(normalized_tokens)


class AttributeExtractor:
    """Extracts physical engineering parameters using regex patterns"""
    
    PATTERNS = {
        'dimension': [
            r'\bM\d+(?:X\d+)?\b',                       # e.g. M12, M16X50
            r'\b\d+(?:\.\d+)?\s*(?:MM|CM|INCH|IN|")\b', # e.g. 50MM, 2 INCH, 1/2"
            r'\b\d+X\d+(?:X\d+)?\b',                     # e.g. 12X50, 100X50X6
            r'\b(?:NB|DN)\s*\d+\b',                      # e.g. NB 50, DN 100
        ],
        'pressure_rating': [
            r'\b(?:CLASS|CL)\s*\d+\b',                  # e.g. CLASS 150, CL 300
            r'\b\d+\s*#\b',                             # e.g. 150#, 300#
            r'\bPN\s*\d+\b',                            # e.g. PN16, PN40
            r'\b\d+\s*(?:PSI|BAR)\b',                   # e.g. 2000 PSI, 16 BAR
        ],
        'material_grade': [
            r'\bSS\s*316L?\b',                          # SS 316, SS 316L
            r'\bSS\s*304L?\b',                          # SS 304, SS 304L
            r'\bASTM\s*[A-Z]\d+(?:\s*GR(?:\.|\s*)[A-Z0-9]+)?\b', # ASTM A105, ASTM A216 WCB
            r'\b(?:WCB|A105|A182|A312|A351|A240)\b',
            r'\b(?:BRONZE|BRASS|CAST IRON|DUCTILE IRON|CARBON STEEL|MILD STEEL)\b',
        ],
        'standard_spec': [
            r'\b(?:DIN|ISO|ANSI|ASME|IS|BS|API)\s*[A-Z0-9\.\-]+', # e.g. DIN 933, API 610, ASME B16.5
        ],
        'capacity_power': [
            r'\b\d+(?:\.\d+)?\s*(?:KW|HP|MW)\b',        # 15 KW, 25 HP
            r'\b\d+(?:\.\d+)?\s*(?:M3/HR|CUM/HR|LPM|GPM)\b', # 50 M3/HR
            r'\b\d+\s*RPM\b',                           # 1450 RPM, 2900 RPM
            r'\b\d+\s*V(?:OLTS?)?\b',                   # 415V, 230V
        ]
    }

    @classmethod
    def extract_attributes(cls, text: str) -> Dict[str, Any]:
        extracted = {}
        for attr_name, pattern_list in cls.PATTERNS.items():
            matches = []
            for pat in pattern_list:
                found = re.findall(pat, text, re.IGNORECASE)
                if found:
                    for f in found:
                        val = f.strip().upper()
                        if val not in matches:
                            matches.append(val)
            if matches:
                extracted[attr_name] = matches if len(matches) > 1 else matches[0]
        return extracted


class HarmonizationEngine:
    """AI engine for matching raw CPSE items to Standard Harmonized Codes"""
    
    def __init__(self):
        # We use a word & char n-gram hybrid TF-IDF vectorizer for resilience against typos & abbreviations
        self.vectorizer = TfidfVectorizer(
            analyzer='word',
            ngram_range=(1, 3),
            min_df=1,
            sublinear_tf=True
        )
        self.standard_codes_cache = []
        self.standard_vectors = None
        self.is_fitted = False

    def fit_standards(self, standard_items: List[Any]):
        """Fits vectorizer on standard canonical items"""
        if not standard_items:
            self.is_fitted = False
            return
            
        self.standard_codes_cache = standard_items
        corpus = []
        for item in standard_items:
            # Combine standard name, noun, modifier, category name, specifications
            specs_text = " ".join([f"{k} {v}" for k, v in item.specifications.items()]) if hasattr(item, 'specifications') else ""
            cat_name = item.category.name if hasattr(item, 'category') and item.category else ""
            full_text = f"{item.standard_name} {item.noun} {item.modifier} {cat_name} {specs_text}"
            norm = MaterialNormalizer.clean_and_normalize(full_text)
            corpus.append(norm)

        self.standard_vectors = self.vectorizer.fit_transform(corpus)
        self.is_fitted = True

    def match_material(self, raw_description: str, local_uom: str = '', category_code: str = '') -> Dict[str, Any]:
        """
        Calculates similarity between raw description and standard catalog.
        Returns top match, confidence score, rationale explanation, and candidate alternatives.
        """
        if not self.is_fitted or not self.standard_codes_cache:
            return {
                'match': None,
                'confidence': 0.0,
                'explanation': 'Harmonization standard model not yet fitted with Master Codes.',
                'alternatives': []
            }

        # 1. Clean & normalize
        clean_desc = MaterialNormalizer.clean_and_normalize(raw_description)
        extracted = AttributeExtractor.extract_attributes(raw_description)
        
        # 2. Transform into TF-IDF vector
        input_vec = self.vectorizer.transform([clean_desc])
        
        # 3. Compute cosine similarities
        sim_scores = cosine_similarity(input_vec, self.standard_vectors)[0]
        
        # 4. Rank candidates
        ranked_indices = np.argsort(sim_scores)[::-1]
        
        candidates = []
        for idx in ranked_indices[:5]:
            std_obj = self.standard_codes_cache[idx]
            base_score = float(sim_scores[idx])
            
            # Attribute bonus: check if extracted physical properties align
            attribute_bonus = 0.0
            reasons = []
            
            # Check noun match
            if std_obj.noun.upper() in clean_desc.upper():
                attribute_bonus += 0.05
                reasons.append(f"Noun alignment: '{std_obj.noun}'")
                
            # Check modifier match
            if std_obj.modifier and std_obj.modifier.upper() in clean_desc.upper():
                attribute_bonus += 0.05
                reasons.append(f"Modifier alignment: '{std_obj.modifier}'")
                
            # Check material grade match
            if 'material_grade' in extracted:
                grade_str = str(extracted['material_grade']).upper()
                if grade_str in std_obj.standard_name.upper():
                    attribute_bonus += 0.05
                    reasons.append(f"Material Grade match: '{grade_str}'")

            final_score = min(1.0, round(base_score + attribute_bonus, 3))
            
            candidates.append({
                'standard_code': std_obj.standard_code,
                'standard_name': std_obj.standard_name,
                'category_name': std_obj.category.name if std_obj.category else '',
                'score': final_score,
                'reasons': reasons,
                'obj': std_obj
            })

        if not candidates:
            return {
                'match': None,
                'confidence': 0.0,
                'explanation': 'No standard matches found.',
                'alternatives': []
            }

        top = candidates[0]
        confidence = top['score']
        
        # Build explanation
        if confidence >= 0.80:
            status = "High-confidence automated recommendation"
        elif confidence >= 0.50:
            status = "Moderate-confidence match (verification recommended)"
        else:
            status = "Low-confidence match (manual taxonomy review required)"
            
        reason_summary = "; ".join(top['reasons']) if top['reasons'] else "Semantic token vector similarity"
        explanation = f"{status}. {reason_summary}. Cosine similarity: {confidence*100:.1f}%."

        alternatives = [
            {
                'standard_code': c['standard_code'],
                'standard_name': c['standard_name'],
                'score': c['score']
            }
            for c in candidates[1:4]
        ]

        return {
            'match': top['obj'],
            'confidence': confidence,
            'clean_description': clean_desc,
            'extracted_attributes': extracted,
            'explanation': explanation,
            'alternatives': alternatives
        }


class CrossCPSEClusterEngine:
    """Discovers unmapped duplicates and groups similar materials across CPSEs"""
    
    @classmethod
    def cluster_materials(cls, materials: List[Any], eps: float = 0.45, min_samples: int = 2) -> Dict[int, List[Any]]:
        if len(materials) < 2:
            return {}
            
        corpus = [MaterialNormalizer.clean_and_normalize(m.local_description) for m in materials]
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
        X = vectorizer.fit_transform(corpus)
        
        # Use DBSCAN based on cosine distance (1 - cosine similarity)
        cosine_dist = 1.0 - cosine_similarity(X)
        np.clip(cosine_dist, 0.0, 2.0, out=cosine_dist)
        
        db = DBSCAN(eps=eps, min_samples=min_samples, metric='precomputed')
        labels = db.fit_predict(cosine_dist)
        
        clusters = {}
        for idx, label in enumerate(labels):
            if label != -1:  # -1 is noise/unclustered
                if label not in clusters:
                    clusters[label] = []
                clusters[label].append(materials[idx])
                
        return clusters


class CrossCPSESavingsAnalyzer:
    """Computes price variance and aggregate bulk procurement savings across CPSEs"""
    
    @classmethod
    def analyze_material_savings(cls, harmonized_item: Any, cpse_items: List[Any]) -> Dict[str, Any]:
        if not cpse_items:
            return {
                'total_cpse_count': 0,
                'min_price': 0.0,
                'max_price': 0.0,
                'avg_price': 0.0,
                'price_spread_percent': 0.0,
                'total_annual_qty': 0,
                'total_spend': 0.0,
                'potential_savings': 0.0,
                'procurement_breakdown': []
            }
            
        prices = [float(item.unit_price) for item in cpse_items if item.unit_price > 0]
        if not prices:
            return {'total_cpse_count': len(cpse_items), 'potential_savings': 0.0}

        min_price = min(prices)
        max_price = max(prices)
        avg_price = sum(prices) / len(prices)
        
        # Benchmark reference price is either the minimum discovered CPSE price or the standard benchmark
        ref_price = float(harmonized_item.benchmark_unit_price) if float(harmonized_item.benchmark_unit_price) > 0 else min_price
        # If standard benchmark is higher than min_price, use min_price for maximum public savings arbitrage
        target_benchmark = min(ref_price, min_price) if min_price > 0 else ref_price

        price_spread = ((max_price - min_price) / min_price * 100) if min_price > 0 else 0.0
        
        total_qty = 0
        total_spend = 0.0
        potential_savings = 0.0
        breakdown = []
        
        for item in cpse_items:
            qty = int(item.annual_procurement_qty)
            u_price = float(item.unit_price)
            spend = float(item.annual_spend)
            savings_for_cpse = max(0.0, (u_price - target_benchmark) * qty)
            
            total_qty += qty
            total_spend += spend
            potential_savings += savings_for_cpse
            
            breakdown.append({
                'cpse_code': item.cpse.code,
                'cpse_name': item.cpse.name,
                'local_material_code': item.local_material_code,
                'unit_price': u_price,
                'annual_qty': qty,
                'annual_spend': spend,
                'variance_vs_benchmark': round(u_price - target_benchmark, 2),
                'savings_potential': round(savings_for_cpse, 2)
            })
            
        return {
            'standard_code': harmonized_item.standard_code,
            'standard_name': harmonized_item.standard_name,
            'target_benchmark_price': round(target_benchmark, 2),
            'min_price': round(min_price, 2),
            'max_price': round(max_price, 2),
            'avg_price': round(avg_price, 2),
            'price_spread_percent': round(price_spread, 1),
            'total_cpse_count': len(cpse_items),
            'total_annual_qty': total_qty,
            'total_spend': round(total_spend, 2),
            'potential_savings': round(potential_savings, 2),
            'savings_percentage': round((potential_savings / total_spend * 100), 1) if total_spend > 0 else 0.0,
            'procurement_breakdown': breakdown
        }

