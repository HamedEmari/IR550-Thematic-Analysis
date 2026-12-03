"""IR550 version 1: human-reviewable rule-based codebook.

The four themes use deliberately conservative expressions. Named-entity aliases
are generated separately from the Gemini candidate table by build_rules.py.
"""
CODEBOOK_VERSION = '1.0'

# All patterns are regular expressions. Multiple themes per passage are allowed.
# A match indicates textual evidence, not endorsement or documented behavior.
THEMES = {
    'IPR': {
        'Patents': [r'\bpatent(?:s|ed|ing|able)?\b', r'\bpatent portfolio(?:s)?\b'],
        'Licensing': [r'\blicen[sc](?:e|es|ed|ing)\b', r'\blicensing (?:agreement|terms|model)\b'],
        'Copyright': [r'\bcopyright(?:s|ed)?\b'],
        'Trade secrets': [r'\btrade[ -]secrets?\b', r'\bconfidential know[- ]how\b'],
        'IP ownership': [r'\bintellectual property\b', r'\bIP (?:rights|portfolio|strategy|protection|ownership)\b', r'\bproprietary (?:technology|software|architecture|design|hardware|system|algorithm)\b'],
        'Open source': [r'\bopen[ -]sourc(?:e|ed|ing)\b', r'\bopen innovation\b', r'\bApache (?:License )?2(?:\.0)?\b'],
    },
    'International Institutions': {
        # Entity-specific names are added from the generated institutions JSON.
        # These patterns capture explicit institution-related practices even if
        # the named organization is not in the dictionary.
        'Institutional engagement': [r'\bstandards? (?:body|bodies|organization|organisation|committee|consortium)\b', r'\bstandard(?:s|ization|isation)[ -]setting\b', r'\bmultilateral (?:institution|organization|organisation|agreement)\b'],
    },
    'COOP': {
        'Partnerships': [r'\bpartner(?:s|ship|ships|ed|ing)?\b', r'\bcollaborat(?:e|es|ed|ion|ions|ing|ive)\b', r'\bcooperat(?:e|es|ed|ion|ions|ing|ive)\b'],
        'Joint research': [r'\bjoint (?:research|development|project|initiative|venture)\b', r'\bresearch (?:alliance|partnership|collaboration)\b'],
        'Formal cooperation': [r'\bmemorand(?:um|a) of understanding\b', r'\bMOU\b', r'\bconsorti(?:um|a)\b', r'\bworking group(?:s)?\b'],
        'Technology sharing': [r'\btechnology (?:transfer|sharing)\b', r'\bknowledge (?:exchange|sharing)\b'],
    },
    'GOV & SEC': {
        'Regulation and policy': [r'\bregulat(?:ion|ions|ory|e|ed|ing)\b', r'\blegislat(?:ion|ive|ure)\b', r'\bpublic policy\b', r'\bpolicymakers?\b'],
        'Export controls': [r'\bexport (?:control|controls|restriction|restrictions|license|licensing)\b', r'\bdeemed exports?\b', r'\blicense exception TSR\b', r'\bECCNs?\b'],
        'National security': [r'\bnational security\b', r'\bnational defen[sc]e\b', r'\bdefen[sc]e (?:department|agency|applications?|contract|sector|industry)\b'],
        'Dual use': [r'\bdual[ -]use\b', r'\bsensitive technolog(?:y|ies)\b'],
        'Sovereignty': [r'\bdigital sovereignty\b', r'\btechnological sovereignty\b', r'\bstrategic autonomy\b'],
        'Government oversight': [r'\bgovernment(?:al)? oversight\b', r'\bregulatory compliance\b', r'\bBureau of Industry and Security\b'],
    },
}

# Small set of curated name variants; new names from Gemini are kept separately
# for review. Do not auto-merge 'Korea' into South Korea or 'Cambridge' into a university.
COUNTRY_ALIASES = {
    'United States': ['United States', 'U.S.', 'U.S.A.', 'USA'],
    'United Kingdom': ['United Kingdom', 'U.K.', 'UK'],
    'South Korea': ['South Korea', 'Republic of Korea'],
}
INSTITUTION_ALIASES = {
    'NIST': ['NIST', 'National Institute of Standards and Technology', 'National Institute Standards & Technology', 'U.S. National Institute of Standards and Technology', 'US National Institute of Standards and Technology'],
    'IETF': ['IETF', 'Internet Engineering Task Force'],
    'NCCoE': ['NCCoE', 'National Cybersecurity Center of Excellence'],
    'WEF': ['WEF', 'World Economic Forum'],
    'United Nations': ['United Nations', 'UN'],
    'European Union': ['European Union', 'EU'],
    'EuroQCI': ['EuroQCI', 'European Quantum Communication Infrastructure'],
    'UN SDGs': ['UN SDGs', 'United Nations Sustainable Development Goals', 'SDGs'],
}
PARTNER_ALIASES = {
    'D-Wave': ['D-Wave', 'D-Wave Quantum Inc.', 'D-Wave Inc.'],
    'AWS': ['AWS', 'Amazon Web Services'],
    'Davidson Technologies': ['Davidson Technologies', 'Davidson Technologies, Inc.'],
    'CMC Microsystems': ['CMC Microsystems', 'Canadian Microelectronics Corporation'],
    'ID Quantique': ['ID Quantique', 'IDQ'],
    'NVIDIA': ['NVIDIA'],
}

# Generic or ambiguous mentions are not automatically promoted to organizations.
EXCLUDED_PARTNER_TERMS = {
    'universities', 'academic partners', 'academic and industry partners',
    'partners', 'research community', 'broader research community',
    'additional public and private stakeholders', 'cambridge', 'jt', 'nrc',
    'sqt', 'sqk', 'dav idson',
}
