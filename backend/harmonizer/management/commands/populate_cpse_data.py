from django.core.management.base import BaseCommand
from harmonizer.models import (
    CPSE, MaterialCategory, HarmonizedStandardCode,
    CPSEMaterialMaster, HarmonizationAuditLog
)
from harmonizer.ai_engine import HarmonizationEngine, MaterialNormalizer, AttributeExtractor

class Command(BaseCommand):
    help = "Populates realistic Indian CPSE material masters and standard taxonomy"

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Initializing CPSE Material Data Seeder..."))

        # 1. CPSEs
        cpses_data = [
            {
                "code": "ONGC",
                "name": "Oil and Natural Gas Corporation Limited",
                "sector": "Upstream Oil & Gas",
                "headquarters": "Dehradun / New Delhi",
                "contact_email": "materials@ongc.co.in"
            },
            {
                "code": "IOCL",
                "name": "Indian Oil Corporation Limited",
                "sector": "Downstream Refining & Petrochemicals",
                "headquarters": "New Delhi",
                "contact_email": "procurement@indianoil.in"
            },
            {
                "code": "NTPC",
                "name": "NTPC Limited",
                "sector": "Thermal & Renewable Power",
                "headquarters": "New Delhi",
                "contact_email": "materials@ntpc.co.in"
            },
            {
                "code": "BHEL",
                "name": "Bharat Heavy Electricals Limited",
                "sector": "Heavy Electrical & Capital Goods",
                "headquarters": "New Delhi",
                "contact_email": "supplychain@bhel.in"
            },
            {
                "code": "SAIL",
                "name": "Steel Authority of India Limited",
                "sector": "Iron & Steel Production",
                "headquarters": "New Delhi",
                "contact_email": "purchase@sail.in"
            },
            {
                "code": "GAIL",
                "name": "GAIL (India) Limited",
                "sector": "Natural Gas Transmission",
                "headquarters": "New Delhi",
                "contact_email": "contracts@gail.co.in"
            },
            {
                "code": "BPCL",
                "name": "Bharat Petroleum Corporation Limited",
                "sector": "Refining & Petroleum Marketing",
                "headquarters": "Mumbai",
                "contact_email": "procurement@bharatpetroleum.in"
            }
        ]

        cpse_objs = {}
        for c in cpses_data:
            obj, _ = CPSE.objects.update_or_create(code=c["code"], defaults=c)
            cpse_objs[c["code"]] = obj
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(cpse_objs)} CPSEs."))

        # 2. Material Categories
        categories_data = [
            {
                "code": "CAT-FAS",
                "name": "Fasteners, Bolts & Hardware",
                "description": "Industrial fasteners, studs, nuts, washers, machine screws",
                "unspsc_segment": "31160000",
                "standard_attributes": ["dimension", "material_grade", "standard_spec", "coating"]
            },
            {
                "code": "CAT-PMP",
                "name": "Pumps & Rotating Machinery",
                "description": "Centrifugal, positive displacement, submersible and slurry pumps",
                "unspsc_segment": "40150000",
                "standard_attributes": ["capacity_power", "material_grade", "head", "rpm", "rating"]
            },
            {
                "code": "CAT-VLV",
                "name": "Valves & Flow Regulators",
                "description": "Gate, globe, ball, check, butterfly and control valves",
                "unspsc_segment": "40140000",
                "standard_attributes": ["dimension", "pressure_rating", "material_grade", "end_connection"]
            },
            {
                "code": "CAT-GSK",
                "name": "Gaskets & Static Seals",
                "description": "Spiral wound, ring joint, CAF and PTFE flange gaskets",
                "unspsc_segment": "31400000",
                "standard_attributes": ["dimension", "pressure_rating", "material_grade", "filler"]
            },
            {
                "code": "CAT-BRG",
                "name": "Bearings & Transmission",
                "description": "Deep groove ball bearings, roller bearings, pillow blocks",
                "unspsc_segment": "31170000",
                "standard_attributes": ["dimension", "clearance", "seals", "brand_equivalent"]
            },
            {
                "code": "CAT-PIP",
                "name": "Piping & Flanges",
                "description": "Pipes, weld neck flanges, blind flanges, elbows, reducers",
                "unspsc_segment": "40170000",
                "standard_attributes": ["dimension", "pressure_rating", "material_grade", "schedule"]
            },
            {
                "code": "CAT-ELC",
                "name": "Cables & Electrical Hardware",
                "description": "LT/HT power cables, control cables, conduits, lugs",
                "unspsc_segment": "26120000",
                "standard_attributes": ["voltage", "cores", "cross_section", "insulation"]
            }
        ]

        cat_objs = {}
        for cat in categories_data:
            obj, _ = MaterialCategory.objects.update_or_create(code=cat["code"], defaults=cat)
            cat_objs[cat["code"]] = obj
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(cat_objs)} Material Categories."))

        # 3. Master Harmonized Standard Codes (Canonical Taxonomy)
        standards_data = [
            {
                "standard_code": "MHC-FST-1001",
                "unspsc_code": "31161601",
                "standard_name": "BOLT, HEXAGONAL: M12 X 50MM, STAINLESS STEEL 316, DIN 933 FULL THREAD",
                "noun": "BOLT",
                "modifier": "HEXAGONAL",
                "category": cat_objs["CAT-FAS"],
                "standard_uom": "PCS",
                "specifications": {
                    "nominal_diameter": "M12",
                    "length": "50mm",
                    "material_grade": "SS 316",
                    "standard": "DIN 933",
                    "threading": "Full Thread"
                },
                "benchmark_unit_price": 85.00
            },
            {
                "standard_code": "MHC-FST-1002",
                "unspsc_code": "31161614",
                "standard_name": "STUD BOLT, FULLY THREADED: 5/8 INCH X 100MM, ASTM A193 B7 WITH 2 NUTS ASTM A194 2H",
                "noun": "STUD",
                "modifier": "THREADED",
                "category": cat_objs["CAT-FAS"],
                "standard_uom": "SET",
                "specifications": {
                    "diameter": "5/8 Inch",
                    "length": "100mm",
                    "stud_material": "ASTM A193 Gr B7",
                    "nut_material": "ASTM A194 Gr 2H"
                },
                "benchmark_unit_price": 140.00
            },
            {
                "standard_code": "MHC-PMP-2001",
                "unspsc_code": "40151503",
                "standard_name": "PUMP, CENTRIFUGAL: 50 M3/HR, 15 KW, 1450 RPM, CI CASING, SS316 IMPELLER, 3 PHASE 415V",
                "noun": "PUMP",
                "modifier": "CENTRIFUGAL",
                "category": cat_objs["CAT-PMP"],
                "standard_uom": "SET",
                "specifications": {
                    "capacity": "50 m3/hr",
                    "power": "15 kW",
                    "speed": "1450 RPM",
                    "casing_material": "Cast Iron FG260",
                    "impeller_material": "SS 316",
                    "voltage": "415V 3-Phase"
                },
                "benchmark_unit_price": 135000.00
            },
            {
                "standard_code": "MHC-PMP-2002",
                "unspsc_code": "40151513",
                "standard_name": "PUMP, SUBMERSIBLE: 25 M3/HR, 7.5 KW, 415V, MULTI-STAGE, 50HZ",
                "noun": "PUMP",
                "modifier": "SUBMERSIBLE",
                "category": cat_objs["CAT-PMP"],
                "standard_uom": "SET",
                "specifications": {
                    "capacity": "25 m3/hr",
                    "power": "7.5 kW",
                    "voltage": "415V",
                    "stages": "Multi-stage",
                    "frequency": "50 Hz"
                },
                "benchmark_unit_price": 78000.00
            },
            {
                "standard_code": "MHC-VLV-3001",
                "unspsc_code": "40141607",
                "standard_name": "VALVE, BALL: 2 INCH, CLASS 150, FLANGED, ASTM A216 WCB BODY, SS316 BALL, PTFE SEAT, LEVER OPERATED",
                "noun": "VALVE",
                "modifier": "BALL",
                "category": cat_objs["CAT-VLV"],
                "standard_uom": "EA",
                "specifications": {
                    "nominal_size": "2 Inch (DN 50)",
                    "pressure_class": "Class 150",
                    "body_material": "ASTM A216 WCB",
                    "trim": "SS 316",
                    "seat": "PTFE",
                    "ends": "Flanged RF"
                },
                "benchmark_unit_price": 7800.00
            },
            {
                "standard_code": "MHC-VLV-3002",
                "unspsc_code": "40141611",
                "standard_name": "VALVE, GATE: 4 INCH, CLASS 300, FLANGED, CAST STEEL ASTM A216 WCB, OS&Y RISING STEM",
                "noun": "VALVE",
                "modifier": "GATE",
                "category": cat_objs["CAT-VLV"],
                "standard_uom": "EA",
                "specifications": {
                    "nominal_size": "4 Inch (DN 100)",
                    "pressure_class": "Class 300",
                    "body_material": "ASTM A216 WCB",
                    "type": "OS&Y Rising Stem",
                    "ends": "Flanged RF ASME B16.5"
                },
                "benchmark_unit_price": 16500.00
            },
            {
                "standard_code": "MHC-GSK-4001",
                "unspsc_code": "31401601",
                "standard_name": "GASKET, SPIRAL WOUND: 4 INCH, CLASS 300, SS316 WINDING WITH GRAPHITE FILLER, CS OUTER RING, ASME B16.20",
                "noun": "GASKET",
                "modifier": "SPIRAL WOUND",
                "category": cat_objs["CAT-GSK"],
                "standard_uom": "NOS",
                "specifications": {
                    "size": "4 Inch",
                    "rating": "Class 300",
                    "winding": "SS 316",
                    "filler": "Flexible Graphite",
                    "centering_ring": "Carbon Steel",
                    "standard": "ASME B16.20"
                },
                "benchmark_unit_price": 420.00
            },
            {
                "standard_code": "MHC-BRG-5001",
                "unspsc_code": "31171504",
                "standard_name": "BEARING, DEEP GROOVE BALL: 6205 2RS, 25X52X15MM, RUBBER SEALS BOTH SIDES",
                "noun": "BEARING",
                "modifier": "DEEP GROOVE",
                "category": cat_objs["CAT-BRG"],
                "standard_uom": "NOS",
                "specifications": {
                    "bearing_number": "6205 2RS",
                    "bore_diameter": "25mm",
                    "outer_diameter": "52mm",
                    "width": "15mm",
                    "sealing": "2RS (Rubber contact seal both sides)"
                },
                "benchmark_unit_price": 290.00
            },
            {
                "standard_code": "MHC-PIP-6001",
                "unspsc_code": "40172605",
                "standard_name": "FLANGE, WELD NECK: 3 INCH, CLASS 150, ASTM A105, RAISED FACE, SCHEDULE 40, ASME B16.5",
                "noun": "FLANGE",
                "modifier": "WELD NECK",
                "category": cat_objs["CAT-PIP"],
                "standard_uom": "NOS",
                "specifications": {
                    "size": "3 Inch",
                    "rating": "Class 150",
                    "material": "ASTM A105 Carbon Steel",
                    "face": "Raised Face (RF)",
                    "schedule": "SCH 40",
                    "standard": "ASME B16.5"
                },
                "benchmark_unit_price": 1650.00
            },
            {
                "standard_code": "MHC-ELC-7001",
                "unspsc_code": "26121601",
                "standard_name": "CABLE, POWER: 3.5 CORE X 50 SQMM, 1.1 KV GRADE, XLPE INSULATED, ARMOURED, ALUMINIUM CONDUCTOR, IS 7098",
                "noun": "CABLE",
                "modifier": "POWER",
                "category": cat_objs["CAT-ELC"],
                "standard_uom": "MTR",
                "specifications": {
                    "cores": "3.5 Core",
                    "size": "50 sq mm",
                    "voltage": "1.1 kV",
                    "insulation": "XLPE",
                    "conductor": "Aluminium",
                    "armouring": "Galvanized Steel Strip",
                    "standard": "IS 7098 Part 1"
                },
                "benchmark_unit_price": 410.00
            }
        ]

        std_objs = {}
        for s in standards_data:
            obj, _ = HarmonizedStandardCode.objects.update_or_create(standard_code=s["standard_code"], defaults=s)
            std_objs[s["standard_code"]] = obj
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(std_objs)} Standard Master Codes."))

        # Fit AI Engine with Master Standards
        engine = HarmonizationEngine()
        engine.fit_standards(list(std_objs.values()))

        # 4. CPSE Material Records (Demonstrating Multi-CPSE Divergent Codes & Prices)
        materials_data = [
            # --- Fastener: Bolt Hex M12x50 SS316 ---
            {
                "cpse": cpse_objs["ONGC"],
                "local_material_code": "ONG-SAP-09121",
                "local_description": "HEX HD BLT SS316 M12X50 DIN 933",
                "unit_price": 95.00,
                "annual_procurement_qty": 4000,
                "local_uom": "PCS",
                "category": cat_objs["CAT-FAS"],
            },
            {
                "cpse": cpse_objs["IOCL"],
                "local_material_code": "IOC-MRO-44210",
                "local_description": "BOLT HEXAGONAL S.S. 316 M12*50 FULL THREAD",
                "unit_price": 120.00,
                "annual_procurement_qty": 6500,
                "local_uom": "NOS",
                "category": cat_objs["CAT-FAS"],
            },
            {
                "cpse": cpse_objs["BHEL"],
                "local_material_code": "BHL-FAS-88129",
                "local_description": "SCR HEX HD M12X50 GR 316 DIN933",
                "unit_price": 85.00,
                "annual_procurement_qty": 8000,
                "local_uom": "NOS",
                "category": cat_objs["CAT-FAS"],
            },
            {
                "cpse": cpse_objs["NTPC"],
                "local_material_code": "NTPC-ST-51201",
                "local_description": "SS 316 HEXAGON HEAD BOLT M12 X 50 MM",
                "unit_price": 110.00,
                "annual_procurement_qty": 3500,
                "local_uom": "PCS",
                "category": cat_objs["CAT-FAS"],
            },

            # --- Stud: 5/8" x 100mm A193 B7 ---
            {
                "cpse": cpse_objs["ONGC"],
                "local_material_code": "ONG-FAS-12093",
                "local_description": "STUD BOLT ASTM A193 B7 5/8 INCH X 100MM WITH 2 NUTS A194 2H",
                "unit_price": 145.00,
                "annual_procurement_qty": 2000,
                "local_uom": "SET",
                "category": cat_objs["CAT-FAS"],
            },
            {
                "cpse": cpse_objs["IOCL"],
                "local_material_code": "IOC-PIPE-80122",
                "local_description": "FULL THREAD STUD 5/8\" X 100 MM B7/2H",
                "unit_price": 168.00,
                "annual_procurement_qty": 3500,
                "local_uom": "SET",
                "category": cat_objs["CAT-FAS"],
            },
            {
                "cpse": cpse_objs["GAIL"],
                "local_material_code": "GAIL-FAS-33012",
                "local_description": "STUD 5/8 INCH 100MM ASTM A193-B7 2H NUTS",
                "unit_price": 140.00,
                "annual_procurement_qty": 1800,
                "local_uom": "SET",
                "category": cat_objs["CAT-FAS"],
            },

            # --- Pump: Centrifugal 50 m3/hr ---
            {
                "cpse": cpse_objs["ONGC"],
                "local_material_code": "ONG-ROT-33219",
                "local_description": "PMP CNTRFGL 50 CUM/HR 15 KW 3PH 415V CI/SS",
                "unit_price": 155000.00,
                "annual_procurement_qty": 14,
                "local_uom": "SET",
                "category": cat_objs["CAT-PMP"],
            },
            {
                "cpse": cpse_objs["IOCL"],
                "local_material_code": "IOC-FLUID-91120",
                "local_description": "CENTRIFUGAL WATER PUMP Q=50M3/HR P=15KW MOTOR DRIVEN 1450 RPM",
                "unit_price": 175000.00,
                "annual_procurement_qty": 22,
                "local_uom": "SET",
                "category": cat_objs["CAT-PMP"],
            },
            {
                "cpse": cpse_objs["GAIL"],
                "local_material_code": "GAIL-MRO-10291",
                "local_description": "PUMP CENTRIFUGAL 50M3/H 15KW CI/SS316 1450RPM",
                "unit_price": 135000.00,
                "annual_procurement_qty": 10,
                "local_uom": "SET",
                "category": cat_objs["CAT-PMP"],
            },
            {
                "cpse": cpse_objs["SAIL"],
                "local_material_code": "SAIL-BSP-40112",
                "local_description": "CENT PUMP 50 M3/HR 15KW MOTOR CI CASING SS IMP",
                "unit_price": 162000.00,
                "annual_procurement_qty": 16,
                "local_uom": "SET",
                "category": cat_objs["CAT-PMP"],
            },

            # --- Valve: Ball 2" 150# Flanged WCB/PTFE ---
            {
                "cpse": cpse_objs["ONGC"],
                "local_material_code": "ONG-VLV-44910",
                "local_description": "BALL VLV 2 INCH 150# FLG WCB PTFE LEVER OP",
                "unit_price": 9200.00,
                "annual_procurement_qty": 180,
                "local_uom": "NOS",
                "category": cat_objs["CAT-VLV"],
            },
            {
                "cpse": cpse_objs["IOCL"],
                "local_material_code": "IOC-VLV-22819",
                "local_description": "VALVE BALL FLGD CL150 2IN A216-WCB / SS316 PTFE SEAT",
                "unit_price": 10800.00,
                "annual_procurement_qty": 250,
                "local_uom": "EA",
                "category": cat_objs["CAT-VLV"],
            },
            {
                "cpse": cpse_objs["SAIL"],
                "local_material_code": "SAIL-RSP-77120",
                "local_description": "2\" NB BALL VALVE 150 LBS FLANGED END WCB BODY LEVER",
                "unit_price": 7800.00,
                "annual_procurement_qty": 140,
                "local_uom": "NOS",
                "category": cat_objs["CAT-VLV"],
            },
            {
                "cpse": cpse_objs["BPCL"],
                "local_material_code": "BPCL-REF-50212",
                "local_description": "BALL VALVE 2 INCH CLASS 150 FLG WCB PTFE",
                "unit_price": 9900.00,
                "annual_procurement_qty": 120,
                "local_uom": "NOS",
                "category": cat_objs["CAT-VLV"],
            },

            # --- Gasket: Spiral Wound 4" 300# SS316 Graphite ---
            {
                "cpse": cpse_objs["ONGC"],
                "local_material_code": "ONG-GSK-66102",
                "local_description": "SPIRAL WOUND GSKT 4 INCH 300# SS316 GRAPHITE",
                "unit_price": 490.00,
                "annual_procurement_qty": 800,
                "local_uom": "NOS",
                "category": cat_objs["CAT-GSK"],
            },
            {
                "cpse": cpse_objs["IOCL"],
                "local_material_code": "IOC-GSK-33120",
                "local_description": "GASKET SPWD 4\" CL 300 SS 316 / GRAPHITE ASME B16.20",
                "unit_price": 540.00,
                "annual_procurement_qty": 1200,
                "local_uom": "NOS",
                "category": cat_objs["CAT-GSK"],
            },
            {
                "cpse": cpse_objs["BPCL"],
                "local_material_code": "BPCL-MRO-19012",
                "local_description": "GASKET SPIRAL WOUND 4 INCH 300# SS316 WITH GRAPHITE FILLER",
                "unit_price": 420.00,
                "annual_procurement_qty": 750,
                "local_uom": "NOS",
                "category": cat_objs["CAT-GSK"],
            },

            # --- Bearing: 6205 2RS ---
            {
                "cpse": cpse_objs["BHEL"],
                "local_material_code": "BHL-ROT-55019",
                "local_description": "DEEP GROOVE BALL BEARING 6205 2RS SKF",
                "unit_price": 290.00,
                "annual_procurement_qty": 2500,
                "local_uom": "NOS",
                "category": cat_objs["CAT-BRG"],
            },
            {
                "cpse": cpse_objs["NTPC"],
                "local_material_code": "NTPC-GEN-41092",
                "local_description": "BALL BRG 6205-2RS 25X52X15MM",
                "unit_price": 340.00,
                "annual_procurement_qty": 1800,
                "local_uom": "NOS",
                "category": cat_objs["CAT-BRG"],
            },
            {
                "cpse": cpse_objs["SAIL"],
                "local_material_code": "SAIL-BSP-22910",
                "local_description": "BEARING 6205 2RS DEEP GROOVE BALL 25 MM",
                "unit_price": 315.00,
                "annual_procurement_qty": 1500,
                "local_uom": "NOS",
                "category": cat_objs["CAT-BRG"],
            },

            # --- Flange: 3" 150# WNRF A105 ---
            {
                "cpse": cpse_objs["ONGC"],
                "local_material_code": "ONG-PIP-99120",
                "local_description": "FLG WN 3 INCH 150# A105 RF SCH40",
                "unit_price": 1850.00,
                "annual_procurement_qty": 300,
                "local_uom": "NOS",
                "category": cat_objs["CAT-PIP"],
            },
            {
                "cpse": cpse_objs["IOCL"],
                "local_material_code": "IOC-PIP-11029",
                "local_description": "WELD NECK FLANGE 3\" 150 LBS RF ASTM A105 SCH 40",
                "unit_price": 1980.00,
                "annual_procurement_qty": 450,
                "local_uom": "NOS",
                "category": cat_objs["CAT-PIP"],
            },
            {
                "cpse": cpse_objs["GAIL"],
                "local_material_code": "GAIL-PIP-77810",
                "local_description": "FLANGE WELD NECK 3 INCH CLASS 150 A105 ASME B16.5",
                "unit_price": 1650.00,
                "annual_procurement_qty": 280,
                "local_uom": "NOS",
                "category": cat_objs["CAT-PIP"],
            },

            # --- Electrical Cable: 3.5C x 50 sqmm XLPE Al ---
            {
                "cpse": cpse_objs["NTPC"],
                "local_material_code": "NTPC-ELC-88192",
                "local_description": "LT POWER CABLE 3.5C X 50 SQMM XLPE AL ARMOURED 1.1KV",
                "unit_price": 440.00,
                "annual_procurement_qty": 15000,
                "local_uom": "MTR",
                "category": cat_objs["CAT-ELC"],
            },
            {
                "cpse": cpse_objs["BHEL"],
                "local_material_code": "BHL-ELC-33109",
                "local_description": "CABLE 3.5 CORE 50 SQ.MM XLPE ARMOURED ALUMINIUM 1100V",
                "unit_price": 410.00,
                "annual_procurement_qty": 20000,
                "local_uom": "MTR",
                "category": cat_objs["CAT-ELC"],
            },
            {
                "cpse": cpse_objs["SAIL"],
                "local_material_code": "SAIL-ELC-90218",
                "local_description": "POWER CABLE 3.5 X 50 SQ MM AL XLPE ARM 1.1 KV IS 7098",
                "unit_price": 475.00,
                "annual_procurement_qty": 12000,
                "local_uom": "MTR",
                "category": cat_objs["CAT-ELC"],
            },

            # --- Unmapped / Pending Items (Ready for Demonstration of AI Matching and Clustering!) ---
            {
                "cpse": cpse_objs["IOCL"],
                "local_material_code": "IOC-UNM-1011",
                "local_description": "MECHANICAL SEAL CARTRIDGE 45MM SILICON CARBIDE NBR FOR PUMP",
                "unit_price": 28500.00,
                "annual_procurement_qty": 40,
                "local_uom": "SET",
                "category": cat_objs["CAT-PMP"],
            },
            {
                "cpse": cpse_objs["ONGC"],
                "local_material_code": "ONG-UNM-2022",
                "local_description": "MECH SEAL CARTRIDGE TYPE 45 MM SIC/SIC NBR PUMP SEAL",
                "unit_price": 31000.00,
                "annual_procurement_qty": 35,
                "local_uom": "SET",
                "category": cat_objs["CAT-PMP"],
            },
            {
                "cpse": cpse_objs["BPCL"],
                "local_material_code": "BPCL-UNM-3033",
                "local_description": "CARTRIDGE MECHANICAL SEAL DIA 45MM SIC/SIC O-RING NBR",
                "unit_price": 27000.00,
                "annual_procurement_qty": 25,
                "local_uom": "SET",
                "category": cat_objs["CAT-PMP"],
            },
            {
                "cpse": cpse_objs["NTPC"],
                "local_material_code": "NTPC-UNM-4044",
                "local_description": "BUTTERFLY VLV 6 INCH 150# WAFER TYPE CI DISC EPDM LINER",
                "unit_price": 14200.00,
                "annual_procurement_qty": 50,
                "local_uom": "NOS",
                "category": cat_objs["CAT-VLV"],
            },
            {
                "cpse": cpse_objs["SAIL"],
                "local_material_code": "SAIL-UNM-5055",
                "local_description": "BTY VALVE WAFER 6\" CL150 CAST IRON BODY EPDM SEAT",
                "unit_price": 12800.00,
                "annual_procurement_qty": 60,
                "local_uom": "NOS",
                "category": cat_objs["CAT-VLV"],
            },
            {
                "cpse": cpse_objs["IOCL"],
                "local_material_code": "IOC-UNM-6066",
                "local_description": "WAFER BUTTERFLY VALVE 6 INCH 150 LBS CI WITH EPDM SLEEVE",
                "unit_price": 15500.00,
                "annual_procurement_qty": 45,
                "local_uom": "NOS",
                "category": cat_objs["CAT-VLV"],
            }
        ]

        created_mats = 0
        for m in materials_data:
            obj, created = CPSEMaterialMaster.objects.update_or_create(
                cpse=m["cpse"],
                local_material_code=m["local_material_code"],
                defaults={
                    "local_description": m["local_description"],
                    "unit_price": m["unit_price"],
                    "annual_procurement_qty": m["annual_procurement_qty"],
                    "local_uom": m["local_uom"],
                    "category": m.get("category"),
                    "harmonization_status": "PENDING"
                }
            )
            created_mats += 1

        self.stdout.write(self.style.SUCCESS(f"Loaded {created_mats} CPSE Material records."))

        # Now run initial AI harmonization pass on the standard-eligible items
        self.stdout.write(self.style.NOTICE("Running AI Harmonization on seeded catalog..."))
        all_materials = CPSEMaterialMaster.objects.all()
        for mat in all_materials:
            res = engine.match_material(mat.local_description)
            matched = res.get('match')
            conf = res.get('confidence', 0.0)

            mat.clean_description = res.get('clean_description', '')
            mat.extracted_attributes = res.get('extracted_attributes', {})
            mat.confidence_score = conf
            mat.ai_explanation = res.get('explanation', '')
            mat.alternative_matches = res.get('alternatives', [])

            if matched and conf >= 0.70:
                mat.harmonized_code = matched
                if conf >= 0.85:
                    mat.harmonization_status = 'APPROVED'
                    action_type = 'AUTO_APPROVED'
                else:
                    mat.harmonization_status = 'AI_RECOMMENDED'
                    action_type = 'AI_RECOMMENDED'
            else:
                mat.harmonization_status = 'PENDING'
                action_type = 'NO_MATCH'

            mat.save()

            HarmonizationAuditLog.objects.create(
                material=mat,
                action=action_type,
                from_code='PENDING',
                to_code=matched.standard_code if matched else 'NONE',
                confidence=conf,
                performed_by='AI Engine',
                comment='Initial dataset harmonization pass'
            )

        self.stdout.write(self.style.SUCCESS("CPSE Material Harmonization seeding completed successfully!"))

