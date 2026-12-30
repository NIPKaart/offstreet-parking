"""Reviewed public garages in the City of Liège."""

from liege import Garage, ODPLiege, ODPLiegeError

from app.records import Collection, SourceError

# The city has reassigned gids. Review by source name and preserve the current gid.
GARAGES = {
    "Central Park",
    "Parking Aquarium",
    "Parking Carré-Jonfosse",
    "Parking Cathédrale",
    "Parking Charles Magnette",
    "Parking Cité administrative",
    "Parking Médiacité",
    "Parking Neujean",
    "Parking Saint-Georges",
    "Parking Saint-Lambert",
    "Parking Saint-Paul",
    "Parking de l'Anneau d'Or",
}


class Municipality:
    """Collect a catalog without treating capacity as availability."""

    async def collect(self) -> Collection:
        """Use the package's complete collection before selecting garages."""
        try:
            async with ODPLiege() as client:
                rows = await client.all_garages()
        except (ODPLiegeError, KeyError, TypeError, ValueError) as error:
            msg = "Liège source retrieval failed"
            raise SourceError(msg) from error

        records = [catalog_record(row) for row in rows if row.name in GARAGES]
        if not records or len({r["source_name"] for r in records}) != len(records):
            msg = "Empty or ambiguous Liège garage selection"
            raise SourceError(msg)
        records.sort(key=lambda record: record["external_id"])
        return Collection(records, len(records), 1, complete=True)


def catalog_record(row: Garage) -> dict:
    """Keep the municipal ID and original name."""
    return {
        "external_id": str(row.garage_id),
        "name": row.name,
        "source_name": row.name,
        "facility_type": "garage",
        # Match core's precision across portal reprojections and ID changes.
        "geometry": {
            "type": "Point",
            "coordinates": [round(row.longitude, 7), round(row.latitude, 7)],
        },
    }
