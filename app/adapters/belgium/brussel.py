"""Reviewed public garages in the City of Brussels."""

from brussel import ODPBrussel, ODPBrusselError

from app.adapters.belgium.selection import check_names, garage_catalog, garage_record
from app.records import Collection, SourceError

# Portal record IDs change on refresh. Select by the reviewed French source
# names, but always deliver the original ID for core reconciliation.
GARAGES = {
    "Albertine Square",
    "Alhambra",
    "Botanique-Saint-Jean",
    "Centre",
    "City 2",
    "Dansaert",
    "De Brouckère",
    "Deux Portes",
    "Docks Bruxsel",
    "Ecuyer",
    "Grand Place",
    "Industrie",
    "Lepage",
    "Monnaie",
    "Pacheco",
    "Royal",
    "Rouppe - Fontainas",
    "Sablon-Poelaert",
    "Spectrum",
    "Toison d'Or",
    "Up-site",
    "Warwick Brussels",
}

# Count repeated names separately when checking the full publication.
EXCLUDED = (
    "CCN",
    "P+R HEYSEL",
    "Passage 44",
    "Porte de Hal - Parvis",
    "Rogier",
    "Vleurgat",
)


class Municipality:
    """Collect a catalog without treating capacity as availability."""

    async def collect(self) -> Collection:
        """Use the package's complete collection before selecting garages."""
        try:
            async with ODPBrussel() as client:
                rows = await client.all_garages()
        except (ODPBrusselError, KeyError, TypeError, ValueError) as error:
            msg = "Brussels source retrieval failed"
            raise SourceError(msg) from error

        check_names("Brussels", [row.name["fr"] for row in rows], GARAGES, EXCLUDED)
        return garage_catalog(
            [
                garage_record(row, row.name["fr"], row.name["nl"])
                for row in rows
                if row.name["fr"] in GARAGES
            ]
        )
