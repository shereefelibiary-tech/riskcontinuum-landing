"""Fictional patients the site shows that are not yet among the app's demo cases (owner's list, 2026-12-27).

Same Record the app's demo cases use; refresh-samples.py runs each through the engine. Import after the app is on sys.path.
"""
from tools.showcase.record import Med, Record

B = dict(headline="", collections=("hidden-risk",), tags=(), stories={})
SITE_RECORDS = {r.id: r for r in [
    Record(id="teresa-vance",name="Teresa Vance",sex="female",born="1969-04-11",height_in=65,problems=(("2019-05-02","Seasonal allergic rhinitis"),),
 visits="2022-05-10 bp=124/76 wt=152 lip=131/56/118 a1c=5.5 cr=0.74\n2026-10-20 bp=126/78 wt=155 lip=134/54/126 a1c=5.6 cr=0.76 uacr=8",
 events=(("2026-02-18","imaging","CT chest without contrast 02/18/2026: No pneumonia or nodule. Mild coronary artery calcification is present."),("2025-09-10","screen","Mammogram 09/10/2025: BI-RADS 1 negative."),("2021-06-15","screen","Colonoscopy 06/15/2021: normal, no polyps. Repeat in 10 years.")),**B),
    Record(id="nora-bellamy",name="Nora Bellamy",sex="female",born="1978-06-30",height_in=66,problems=(("2018-04-10","Hyperlipidemia"),),
 visits="2016-04-12 bp=116/72 wt=146 lip=138/54/104 a1c=5.2 cr=0.70\n2018-04-10 bp=118/74 wt=148 lip=142/53/108 a1c=5.3 cr=0.72\n2021-05-18 bp=118/74 wt=151 lip=145/52/112 a1c=5.3 cr=0.71\n2024-05-14 bp=120/76 wt=152 lip=144/53/110 a1c=5.4 cr=0.73 uacr=6\n2026-09-22 bp=120/76 wt=153 lip=146/52/114 a1c=5.4 cr=0.74 uacr=6",
 family="",notes=(("2016-04-12","Father had a heart attack at 47."),),
 events=(("2025-10-02","screen","Mammogram 10/02/2025: BI-RADS 1 negative."),("2024-07-01","screen","Cologuard 07/01/2024: NEGATIVE")),**B),
    Record(id="marisol-quintero",name="Marisol Quintero",sex="female",born="1974-03-08",height_in=64,problems=(("2021-01-12","Mixed hyperlipidemia"),),
 visits="2022-01-11 bp=124/78 wt=158 lip=134/51/138 a1c=5.5 cr=0.72\n2025-02-04 bp=126/78 wt=160 lip=137/50/142 a1c=5.6 cr=0.74 uacr=8\n2026-10-06 bp=128/80 wt=161 lip=136/50/144 a1c=5.6 cr=0.75 uacr=9 lpa=188",
 events=(("2025-07-15","screen","Mammogram 07/15/2025: BI-RADS 1 negative."),("2023-01-10","screen","Colonoscopy 01/10/2023: normal, no polyps. Repeat in 10 years.")),**B),
    Record(id="renee-colbert",name="Renee Colbert",sex="female",born="1975-02-20",height_in=64,problems=(("","Overweight"),),
 visits="2022-09-13 bp=122/76 wt=168 lip=122/50/142 a1c=5.8 cr=0.72\n2024-10-08 bp=124/78 wt=174 lip=125/48/156 a1c=6.2 cr=0.74\n2026-11-03 bp=126/78 wt=179",
 events=(("2025-08-12","screen","Mammogram 08/12/2025: BI-RADS 1 negative."),("2022-03-01","screen","Colonoscopy 03/01/2022: normal, no polyps. Repeat in 10 years.")),**B),
    Record(id="omar-haddix",name="Omar Haddix",sex="male",born="1977-09-03",height_in=70,problems=(("2019-03-12","Essential hypertension"),),
 meds=(Med("2019-03-12",None,"amlodipine (NORVASC)","5 mg, Oral, DAILY","BP 146/92"),),
 visits="2019-03-12 bp=146/92 wt=196 lip=118/46/132 a1c=5.4 cr=0.98\n2022-06-07 bp=134/84 wt=199 cr=1.01\n2024-08-20 bp=136/84 wt=201 lip=121/45/138 a1c=5.5 cr=1.02 k=4.3\n2026-09-15 bp=134/84 wt=202 lip=119/46/134 a1c=5.5 cr=1.03 k=4.4",
 events=(("2024-03-05","screen","Cologuard 03/05/2024: NEGATIVE"),),**B),
    Record(id="dale-hutchins",name="Dale Hutchins",sex="male",born="1964-01-15",height_in=71,problems=(("","Essential hypertension"),("2018-01-01","Hyperlipidemia")),
 meds=(Med("2016-01-01",None,"losartan (COZAAR)","50 mg, Oral, DAILY"),Med("2018-01-01",None,"atorvastatin (LIPITOR)","20 mg, Oral, DAILY")),
 visits="2024-06-11 bp=128/78 wt=188 lip=84/45/128 a1c=5.5 cr=0.95 uacr=9\n2026-08-18 bp=126/76 wt=190 lip=82/46/124 a1c=5.5 cr=0.97 uacr=10 k=4.4",
 smoking=(("","former:2017:32:1.0"),),events=(("2023-05-09","screen","Colonoscopy 05/09/2023: normal, no polyps. Repeat in 10 years."),),**B),
    # Osteopenia in 2019, untreated, no repeat scan
    Record(id="elaine-porter",name="Elaine Porter",sex="female",born="1959-08-22",height_in=64,problems=(("2019-06-11","Osteopenia"),),
 visits="2024-06-04 bp=122/74 wt=142 lip=104/62/92 a1c=5.4 cr=0.74 uacr=7\n2026-09-29 bp=124/76 wt=144 lip=106/61/96 a1c=5.5 cr=0.76 uacr=7",
 events=(("2019-06-11","dexa","DEXA BONE DENSITY AXIAL SKELETON 06/11/2019\nFINDINGS:\nLumbar Spine (L1-L4): 1.010 g/cm2  /  T-score -1.4\nLeft Femoral Neck: 0.745 g/cm2  /  T-score -1.8\nLeft Femur Total: 0.830 g/cm2  /  T-score -1.3\nImpression\nLow bone mass (osteopenia).\nFRAX:\n10 year probability of major osteoporotic fracture: 11.0%\n10 year probability of hip fracture: 1.9%"),("2025-10-07","screen","Mammogram 10/07/2025: BI-RADS 1 negative."),("2021-05-11","screen","Colonoscopy 05/11/2021: normal, no polyps. Repeat in 10 years.")),**B),
    Record(id="paula-reyes",name="Paula Reyes",sex="female",born="1972-05-16",height_in=65,problems=(("2025-11-04","Nephrolithiasis"),),
 visits="2024-11-12 bp=118/74 wt=148 lip=108/58/96 a1c=5.4 cr=0.74 uacr=7\n2026-12-08 bp=120/76 wt=150 lip=110/57/98 a1c=5.4 cr=0.76 uacr=8 k=4.3",
 events=(("2025-11-04","imaging","CT ABDOMEN AND PELVIS WITHOUT CONTRAST 11/04/2025\nIMPRESSION:\n1. 4 mm right ureteral stone.\n2. Incidental 1.8 cm left adrenal nodule, indeterminate. Follow-up adrenal protocol CT is recommended in 12 months."),
  ("2026-03-10","screen","Mammogram 03/10/2026: BI-RADS 1 negative."),("2022-06-14","screen","Colonoscopy 06/14/2022: normal, no polyps. Repeat in 10 years.")),**B),
]}
