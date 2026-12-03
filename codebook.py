"""Edit these simple lists to change what the website counts.
A match means a term was mentioned, NOT that a partnership or endorsement exists.
"""
THEMES = {
    'IPR': ['patent', 'patents', 'intellectual property', 'license', 'licensing',
            'copyright', 'trade secret', 'open-source', 'open source'],
    'Institutions': ['NIST', 'ISO', 'IEEE', 'IEC', 'IETF', 'ETSI',
                     'WIPO', 'WTO', 'TRIPS', 'NATO', 'United Nations'],
    'Cooperation': ['partnership', 'partnered', 'collaboration', 'collaborate',
                    'cooperation', 'joint research', 'memorandum of understanding', 'consortium'],
    'Governance & Security': ['national security', 'export control', 'dual-use',
                              'regulation', 'legislation', 'public policy',
                              'deemed export', 'digital sovereignty'],
}

# Canonical name : names/abbreviations to find in original TXT text.
COUNTRIES = {
    'United States': ['United States', 'U.S.', 'USA', 'U.S.A.'],
    'United Kingdom': ['United Kingdom', 'U.K.', 'UK'],
    'Japan': ['Japan'], 'Canada': ['Canada'], 'Italy': ['Italy'],
    'Germany': ['Germany'], 'France': ['France'], 'China': ['China'],
    'Australia': ['Australia'], 'Norway': ['Norway'],
    'Switzerland': ['Switzerland'], 'Slovakia': ['Slovakia'],
    'South Korea': ['South Korea', 'Republic of Korea'],
    'Romania': ['Romania'], 'Taiwan': ['Taiwan'],
    'Netherlands': ['Netherlands'], 'Austria': ['Austria'],
    'Singapore': ['Singapore'], 'Sweden': ['Sweden'], 'Russia': ['Russia'],
}
INSTITUTIONS = {
    'NIST': ['NIST', 'National Institute of Standards and Technology'],
    'ISO': ['ISO', 'International Organization for Standardization'],
    'IEEE': ['IEEE', 'Institute of Electrical and Electronics Engineers'],
    'IEC': ['IEC', 'International Electrotechnical Commission'],
    'IETF': ['IETF', 'Internet Engineering Task Force'],
    'ETSI': ['ETSI', 'European Telecommunications Standards Institute'],
    'WIPO': ['WIPO', 'World Intellectual Property Organization'],
    'WTO': ['WTO', 'World Trade Organization'],
    'TRIPS': ['TRIPS', 'Agreement on Trade-Related Aspects of Intellectual Property Rights'],
    'BIS': ['BIS', 'Bureau of Industry and Security'],
    'UN': ['United Nations'], 'NATO': ['NATO'],
    'EuroQCI': ['EuroQCI', 'European Quantum Communication Infrastructure'],
}
# Optional: add company/organization names as you encounter them.
ORGANIZATIONS = {
    'IBM': ['IBM'], 'IonQ': ['IonQ'], 'D-Wave': ['D-Wave'],
    'Google': ['Google'], 'Amazon': ['Amazon', 'AWS'],
    'NVIDIA': ['NVIDIA'], 'Pasqal': ['Pasqal'],
    'Q-CTRL': ['Q-CTRL', 'QCTRL'], 'CMC Microsystems': ['CMC Microsystems'],
}
