"""
A match means a term was mentioned, NOT that a partnership or endorsement exists.
"""
THEMES = {
    'IPR': ['patent', 'patents', 'Patents', 'intellectual property', 'license', 'licensing',
            'copyright', 'trade secret', 'trade-secret', 'open-source', 'open source', 'IP', 'proprietary', 'licensed', 'patenting'],
    'Institutions': ['NIST', 'ISO', 'IEEE', 'IEC', 'IETF', 'ETSI',
                     'WIPO', 'WTO', 'G7' ,'WEF' ,'TRIPS', 'NATO', 'United Nations'],
    'Cooperation': ['partnership', 'partnered', 'collaboration', 'collaborate',
                    'cooperation', 'joint research', 'memorandum of understanding', 'consortium'],
    'Governance & Security': ['national security', 'export control', 'dual-use',
                              'regulation', 'legislation', 'public policy',
                              'deemed export', 'digital sovereignty'],
}

# names/abbreviations
COUNTRIES = {
    'United States': ['United States', 'U.S.', 'USA', 'U.S.A.'],
    'United Kingdom': ['United Kingdom', 'U.K.', 'UK'],
    'Japan': ['Japan'], 'Canada': ['Canada'],
    'Germany': ['Germany'], 
    'France': ['France'], 
    'China': ['China'],
    'Australia': ['Australia'],
    'Switzerland': ['Switzerland'],
    'South Korea': ['South Korea', 'Republic of Korea'],
    'Austria': ['Austria'],
    'Russia': ['Russia'],
}
INSTITUTIONS = {
    'NIST': ['NIST', 'National Institute of Standards and Technology', 'National Institute Standards & Technology' , 'U.S. National Institute of Standards and Technology', 'US National Institute of Standards and Technology'],
    'ISO': ['ISO', 'International Organization for Standardization'],
    'IEEE': ['IEEE', 'Institute of Electrical and Electronics Engineers'],
    'WIPO': ['WIPO', 'World Intellectual Property Organization'],
    'WTO': ['WTO', 'World Trade Organization'],
    'WEF': ['WEF', 'World Economic Forum'],
    'TRIPS': ['TRIPS', 'Agreement on Trade-Related Aspects of Intellectual Property Rights'],
    'BIS': ['BIS', 'Bureau of Industry and Security'],
    'UN': ['United Nations', 'United Nations Sustainable Development Goals'],
    'NATO': ['NATO'], 'G7': ['G7'],
}

ORGANIZATIONS = {
    'IBM': ['IBM'], 'IonQ': ['IonQ'], 'D-Wave': ['D-Wave'],
    'Google': ['Google'], 'Amazon': ['Amazon', 'AWS'],
    'NVIDIA': ['NVIDIA'], 'Pasqal': ['Pasqal'],
    'Q-CTRL': ['Q-CTRL', 'QCTRL'], 'Microsoft': ['Microsoft'],
    'Rigetti': ['Rigetti'], 'Quantinuum': ['Quantinuum'],
}
