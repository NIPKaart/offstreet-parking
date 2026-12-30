"""Reviewed public garages in the City of Liège."""

from liege import Garage, ODPLiege, ODPLiegeError

from app.adapters.belgium.selection import check_names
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

# Count repeated names separately when checking the full publication.
EXCLUDED = (
    "P+R Bressoux",
    "P+R Sclessin",
    "Palais des Congrès",
    "Parking Cadran Bons-Enfants",
    "Parking Cadran Saint-Hubert",
    "Parking Guillemins P1",
    "Parking Guillemins P2",
    "Parking Guillemins P3",
    "Parking Kennedy",
    "Parking Opéra",
    "Parking Saint-Denis",
    "Parking Sauvenière",
    "Parking Sauvenière",
)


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

        rows = [row for row in rows if is_candidate(row)]
        check_names("Liège", [row.name for row in rows], GARAGES, EXCLUDED)
        records = [catalog_record(row) for row in rows if row.name in GARAGES]
        records.sort(key=lambda record: record["external_id"])
        return Collection(records, len(records), 1, complete=True)


def is_candidate(row: Garage) -> bool:
    """Skip pass or booking offers unless a reviewed garage changed access."""
    schedule = (row.schedule or "").strip().casefold()
    if not schedule.startswith(("sur abonnement", "sur réservation")):
        return True
    if row.name in GARAGES:
        msg = f"Review restricted access for Liège garage {row.garage_id}"
        raise SourceError(msg)
    return False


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
