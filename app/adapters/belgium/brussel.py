"""Reviewed public garages in the City of Brussels."""

from brussel import Garage, ODPBrussel, ODPBrusselError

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

        records = [catalog_record(row) for row in rows if row.name["fr"] in GARAGES]
        if not records or len({r["source_name"] for r in records}) != len(records):
            msg = "Empty or ambiguous Brussels garage selection"
            raise SourceError(msg)
        records.sort(key=lambda record: record["external_id"])
        return Collection(records, len(records), 1, complete=True)


def catalog_record(row: Garage) -> dict:
    """Keep the original French name alongside the Dutch display name."""
    return {
        "external_id": row.garage_id,
        "name": row.name["nl"] or row.name["fr"],
        "source_name": row.name["fr"],
        "facility_type": "garage",
        # Match core's precision across portal reprojections and ID changes.
        "geometry": {
            "type": "Point",
            "coordinates": [round(row.longitude, 7), round(row.latitude, 7)],
        },
    }
