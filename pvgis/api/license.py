"""EUPL v1.2 licence metadata in JSON-LD form.

Source: Interoperable Europe Portal JSON-LD endpoint
"""

# Minimal, curated JSON-LD subset aligned with the official endpoint
# https://interoperable-europe.ec.europa.eu/licence/european-union-public-licence-version-12-eupl?_format=jsonld
EUPL_1_2_JSONLD: list[dict] = [
    {
        "@id": "http://data.europa.eu/w21/17a64c46-89ed-4404-bdcb-1c825c18d37b",
        "@type": ["http://purl.org/dc/terms/LicenseDocument"],
        "http://www.w3.org/2000/01/rdf-schema#label": [
            {
                "@value": "European Union Public Licence, Version 1.2 (EUPL)",
                "@language": "en",
            }
        ],
        "http://joinup.eu/licence/deprecated": [{"@value": False}],
        "http://purl.org/dc/terms/description": [
            {
                "@value": (
                    "\nOfficial Licence of the European Union (EC Decision, part of European law). "
                    "The licence is interoperable (no restrictions on linking in order to facilitate the integration of multiple components), "
                    "reciprocal (third parties distributing improvements or derivatives must publish and provide back the modified source code), "
                    'share alike and compatible: no global relicensing permitted, but the source code could be reused in other projects under "similar" copyleft or weakly (moderately) copyleft licenses GPL/AGPL, EPL, LGPL, MPL, OSL, CeCILL, LiLiQ. '
                    'EUPL covers SaaS / network distribution. EUPL covers "the Work" (software and ancillary data). '
                    'Original in 23 EU languages. Replaces EUPL-1.1 for works "Licensed under the EUPL" without specifying licence version, or adding "or later". '
                    "Applicable law and court: licensor seat in EU (or specific additional agreement), otherwise Belgium. "
                    "Support from the Interoperable Europe Portal community. Free legal support provided.\n"
                )
            }
        ],
        "http://www.w3.org/2002/07/owl#sameAs": [
            {"@id": "http://spdx.org/licenses/EUPL-1.2"}
        ],
    }
]


def get_eupl_license_jsonld() -> list[dict]:
    """Return the EUPL v1.2 JSON-LD metadata as a Python object.

    Returned value is suitable for JSON serialization and serving with
    media type application/ld+json.
    """
    return EUPL_1_2_JSONLD
